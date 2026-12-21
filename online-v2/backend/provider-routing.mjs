const RETRYABLE = new Set([408, 429, 500, 502, 503, 504]);

/**
 * Try configured providers in priority order. Only network failures/timeouts
 * and explicitly retryable HTTP statuses advance to the next provider.
 * Invalid credentials, malformed JSON, and invalid model output fail fast.
 */
export async function completeWithFallback({ providers, messages, systemPrompt, parseReply, fetchImpl = fetch }) {
  let lastError;
  for (const provider of providers) {
    let response;
    try {
      response = await fetchImpl(provider.base + "/chat/completions", {
        method: "POST",
        headers: {
          Authorization: "Bearer " + provider.secret,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          model: provider.model,
          messages: [{ role: "system", content: systemPrompt }, ...messages],
          response_format: { type: "json_object" },
          max_tokens: 700
        }),
        signal: AbortSignal.timeout(18000)
      });
    } catch (error) {
      lastError = error;
      continue;
    }

    if (!response.ok) {
      const error = new Error("AI provider request failed");
      error.status = response.status;
      if (!RETRYABLE.has(response.status)) throw error;
      lastError = error;
      continue;
    }

    // A successful HTTP response with invalid JSON/schema is not a transient
    // provider outage. Do not conceal it by silently calling another provider.
    const data = await response.json();
    const raw = data?.choices?.[0]?.message?.content;
    const answer = parseReply(raw);
    return { answer, provider: provider.name };
  }
  throw lastError || new Error("No AI provider available");
}
