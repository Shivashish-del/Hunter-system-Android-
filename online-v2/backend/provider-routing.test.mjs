import test from "node:test";
import assert from "node:assert/strict";
import { completeWithFallback } from "./provider-routing.mjs";

const providers = [
  { name: "gemini", base: "https://gemini.example/v1", secret: "gemini-secret", model: "gemini-test" },
  { name: "groq", base: "https://groq.example/v1", secret: "groq-secret", model: "groq-test" }
];
const parseReply = value => {
  if (typeof value !== "string" || !value.trim()) throw new Error("invalid model response");
  return value.trim();
};
const ok = answer => ({ ok: true, json: async () => ({ choices: [{ message: { content: answer } }] }) });
const fail = status => ({ ok: false, status });

test("uses Gemini first and does not call Groq on success", async () => {
  const calls = [];
  const result = await completeWithFallback({
    providers,
    messages: [{ role: "user", content: "hello" }],
    systemPrompt: "policy",
    parseReply,
    fetchImpl: async url => { calls.push(url); return ok("primary answer"); }
  });
  assert.equal(result.provider, "gemini");
  assert.equal(result.answer, "primary answer");
  assert.deepEqual(calls, ["https://gemini.example/v1/chat/completions"]);
});

test("falls back to Groq after a transient Gemini rate limit", async () => {
  const calls = [];
  const result = await completeWithFallback({
    providers,
    messages: [{ role: "user", content: "hello" }],
    systemPrompt: "policy",
    parseReply,
    fetchImpl: async url => {
      calls.push(url);
      return calls.length === 1 ? fail(429) : ok("fallback answer");
    }
  });
  assert.equal(result.provider, "groq");
  assert.equal(result.answer, "fallback answer");
  assert.equal(calls.length, 2);
});

test("does not hide invalid Gemini credentials behind fallback", async () => {
  let calls = 0;
  await assert.rejects(() => completeWithFallback({
    providers,
    messages: [{ role: "user", content: "hello" }],
    systemPrompt: "policy",
    parseReply,
    fetchImpl: async () => { calls++; return fail(401); }
  }), /provider request failed/);
  assert.equal(calls, 1);
});

test("falls back after a network failure", async () => {
  let calls = 0;
  const result = await completeWithFallback({
    providers,
    messages: [{ role: "user", content: "hello" }],
    systemPrompt: "policy",
    parseReply,
    fetchImpl: async () => {
      calls++;
      if (calls === 1) throw new Error("network unavailable");
      return ok("fallback answer");
    }
  });
  assert.equal(result.provider, "groq");
  assert.equal(calls, 2);
});

test("does not hide malformed successful responses behind fallback", async () => {
  let calls = 0;
  await assert.rejects(() => completeWithFallback({
    providers,
    messages: [{ role: "user", content: "hello" }],
    systemPrompt: "policy",
    parseReply,
    fetchImpl: async () => {
      calls++;
      return { ok: true, json: async () => ({ choices: [] }) };
    }
  }), /invalid model response/);
  assert.equal(calls, 1);
});

test("returns unavailable when every provider has a transient failure", async () => {
  let calls = 0;
  await assert.rejects(() => completeWithFallback({
    providers,
    messages: [{ role: "user", content: "hello" }],
    systemPrompt: "policy",
    parseReply,
    fetchImpl: async () => { calls++; return fail(503); }
  }), /provider request failed/);
  assert.equal(calls, 2);
});
