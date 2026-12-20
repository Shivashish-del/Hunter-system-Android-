const RETRYABLE = new Set([408, 429, 500, 502, 503, 504]);

/**
 * Try configured providers in priority order. Only transient upstream failures
 * advance to the next provider; auth/configuration and client errors fail fast.
 */
export async function completeWithFallback({ providers, messages, systemPrompt, parseReply, fetchImpl = fetch }) {
  let lastError;
  for (const provider of providers) {
    try {
      const response = await fetchImpl(provider.base + "/chat/completions", {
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
      if (!response.ok) {
        const error = new Error("AI provider request failed");
        error.status = response.status;
        if (!RETRYABLE.has(response.status)) throw error;
        lastError = error;
        continue;
      }
      const data = await response.json();
      return { answer: parseReply(data.choices?.[0]?.message?.content), provider: provider.name };
    } catch (error) {
      if (error.status && !RETRYABLE.has(error.status)) throw error;
      lastError = error;
    }
  }
  throw lastError || new Error("No AI provider available");
}
