import http from "node:http";
import { initializeApp, applicationDefault } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { system, moderationDecision, validateHistory, parseReply } from "./policy.mjs";

const legacyKey = process.env.HUNTER_AI_API_KEY;
const geminiKey = process.env.HUNTER_GEMINI_API_KEY;
const groqKey = process.env.HUNTER_GROQ_API_KEY;
const projectId = process.env.FIREBASE_PROJECT_ID;
function apiRoot(value, fallback, name) {
  const parsed = new URL(value || fallback);
  if (parsed.protocol !== "https:" && !(parsed.protocol === "http:" && ["localhost", "127.0.0.1"].includes(parsed.hostname))) {
    throw Error(name + " must use HTTPS");
  }
  if (parsed.username || parsed.password || parsed.search || parsed.hash) throw Error(name + " must be a clean API root URL");
  return parsed.toString().replace(/\/+$/, "");
}
const legacyBase = apiRoot(process.env.HUNTER_AI_API_BASE_URL, "https://api.openai.com/v1", "HUNTER_AI_API_BASE_URL");
const moderationKey = process.env.HUNTER_MODERATION_API_KEY || legacyKey;
const moderationBase = apiRoot(process.env.HUNTER_MODERATION_API_BASE_URL, legacyBase, "HUNTER_MODERATION_API_BASE_URL");
if (!projectId) throw Error("FIREBASE_PROJECT_ID is required");
if (!moderationKey) throw Error("HUNTER_MODERATION_API_KEY (or legacy HUNTER_AI_API_KEY) is required");
const providers = [
  ...(geminiKey && process.env.HUNTER_GEMINI_MODEL ? [{
    name: "gemini",
    base: apiRoot(process.env.HUNTER_GEMINI_API_BASE_URL, "https://generativelanguage.googleapis.com/v1beta/openai", "HUNTER_GEMINI_API_BASE_URL"),
    secret: geminiKey,
    model: process.env.HUNTER_GEMINI_MODEL
  }] : []),
  ...(groqKey && process.env.HUNTER_GROQ_MODEL ? [{
    name: "groq",
    base: apiRoot(process.env.HUNTER_GROQ_API_BASE_URL, "https://api.groq.com/openai/v1", "HUNTER_GROQ_API_BASE_URL"),
    secret: groqKey,
    model: process.env.HUNTER_GROQ_MODEL
  }] : []),
  ...(legacyKey && process.env.HUNTER_MODEL ? [{
    name: "legacy",
    base: legacyBase,
    secret: legacyKey,
    model: process.env.HUNTER_MODEL
  }] : [])
];
if (!providers.length) throw Error("Configure HUNTER_GEMINI_MODEL and HUNTER_GEMINI_API_KEY, plus optional Groq fallback secrets");
initializeApp({ credential: applicationDefault(), projectId });
const dailyCap = Math.max(1, Math.min(10000, Number(process.env.DAILY_REQUEST_CAP) || 250));
const perUserCap = Math.max(1, Math.min(500, Number(process.env.USER_DAILY_CAP) || 30));
let day = "", used = 0, perUser = new Map(), concurrent = 0;
function reserve(uid) {
  const today = new Date().toISOString().slice(0, 10);
  if (day !== today) { day = today; used = 0; perUser = new Map(); }
  const n = perUser.get(uid) || 0;
  if (used >= dailyCap || n >= perUserCap || concurrent >= 4) return false;
  used++; perUser.set(uid, n + 1); concurrent++; return true;
}
async function api(path, body, { base = moderationBase, secret = moderationKey } = {}) {
  const r = await fetch(base + "/" + path, {
    method: "POST",
    headers: { Authorization: "Bearer " + secret, "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(18000)
  });
  if (!r.ok) throw Error("Upstream failed");
  return await r.json();
}
async function chatCompletion(messages) {
  let lastError;
  for (const provider of providers) {
    try {
      const response = await fetch(provider.base + "/chat/completions", {
        method: "POST",
        headers: { Authorization: "Bearer " + provider.secret, "Content-Type": "application/json" },
        body: JSON.stringify({
          model: provider.model,
          messages: [{ role: "system", content: system }, ...messages],
          response_format: { type: "json_object" },
          max_tokens: 700
        }),
        signal: AbortSignal.timeout(18000)
      });
      if (!response.ok) {
        const error = new Error("AI provider rejected request");
        error.status = response.status;
        // Only fail over for transient capacity/service errors, never auth or invalid requests.
        if (![408, 429, 500, 502, 503, 504].includes(response.status)) throw error;
        lastError = error;
        continue;
      }
      const data = await response.json();
      const answer = parseReply(data.choices?.[0]?.message?.content);
      return { answer, provider: provider.name };
    } catch (error) {
      if (error.status && ![408, 429, 500, 502, 503, 504].includes(error.status)) throw error;
      lastError = error;
    }
  }
  throw lastError || new Error("No AI provider available");
}
async function moderate(messages) {
  const result = await api("moderations", {
    model: process.env.HUNTER_MODERATION_MODEL || "omni-moderation-latest",
    input: messages
  }, { base: moderationBase, secret: moderationKey });
  if (!Array.isArray(result.results) || result.results.length !== messages.length) throw Error("Moderation unavailable");
  for (const item of result.results) { const decision = moderationDecision(item); if (decision) return decision; }
  return null;
}
function send(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" });
  res.end(JSON.stringify(body));
}
async function read(req) {
  let size = 0, chunks = [];
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 65536) throw Error("Body too large");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}
const server = http.createServer(async (req, res) => {
  if (req.method === "GET" && req.url === "/health") return send(res, 200, { ok: true });
  if (req.method !== "POST" || req.url !== "/v1/chat") return send(res, 404, { error: "not_found" });
  const token = /^Bearer ([^\s]+)$/.exec(req.headers.authorization || "")?.[1];
  if (!token || token.length > 4096) return send(res, 401, { error: "auth_required" });
  let uid;
  try { uid = (await getAuth().verifyIdToken(token)).uid; } catch { return send(res, 401, { error: "auth_failed" }); }
  let messages;
  try { messages = validateHistory((await read(req)).messages); } catch { return send(res, 400, { error: "invalid_request" }); }
  if (!reserve(uid)) return send(res, 429, { error: "limit" });
  try {
    const inputBlock = await moderate(messages.map(m => m.content));
    if (inputBlock) return send(res, 200, { answer: inputBlock });
    const { answer } = await chatCompletion(messages);
    const outputBlock = await moderate([answer]);
    return send(res, 200, { answer: outputBlock || answer });
  } catch {
    return send(res, 503, { error: "ai_unavailable" });
  } finally {
    concurrent--;
  }
});
server.requestTimeout = 60000;
server.headersTimeout = 10000;
server.listen(Number(process.env.PORT) || 8080, "0.0.0.0");
