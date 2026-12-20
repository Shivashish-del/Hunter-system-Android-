# Hosted AI provider configuration (operator guide)

This backend already uses an OpenAI-compatible chat-completions interface. The Android app sends an authenticated request to the Hunter backend; provider credentials stay on the backend and must never be placed in Android resources, BuildConfig, assets, or the APK.

## Provider settings

Set these environment variables in the backend hosting platform's secret/configuration panel:

- `HUNTER_AI_API_KEY`: provider API key (secret).
- `HUNTER_AI_API_BASE_URL`: provider's OpenAI-compatible API root, without a trailing slash.
- `HUNTER_MODEL`: exact chat model ID enabled for the provider account.
- `FIREBASE_PROJECT_ID`: Firebase project ID.
- `GOOGLE_APPLICATION_CREDENTIALS` or the hosting platform's workload identity: Firebase Admin credentials.
- `HUNTER_MODERATION_API_KEY`: moderation provider key. Defaults to the chat key only when the same provider supports the configured moderation endpoint.
- `HUNTER_MODERATION_API_BASE_URL`: moderation API root. Defaults to the chat API root.
- `HUNTER_MODERATION_MODEL`: moderation model ID; default is `omni-moderation-latest`.
- `DAILY_REQUEST_CAP` and `USER_DAILY_CAP`: backend-wide and per-user process-local request caps.

Never commit real values. Rotate a key immediately if it is ever exposed.

## Candidate: GroqCloud

Groq documents an OpenAI-compatible API and publishes per-model rate limits. It is a candidate for a no-cost beta, not a guarantee of unlimited or permanently available inference. Limits are organization-wide and can change; verify the actual limits shown in the account console before enabling users.

Candidate chat settings (confirm the model is currently available to the account):

```text
HUNTER_AI_API_BASE_URL=https://api.groq.com/openai/v1
HUNTER_MODEL=openai/gpt-oss-20b
```

Official provider references:
- API compatibility: https://console.groq.com/docs/openai
- Model catalogue: https://console.groq.com/docs/models
- Rate limits: https://console.groq.com/docs/rate-limits
- Billing: https://console.groq.com/docs/billing

## Critical moderation compatibility gate

The current server calls `POST /moderations` and expects the OpenAI moderation response schema. Do not switch only the chat base URL to a provider that does not implement that exact endpoint and schema. Before a provider is enabled, configure a separately verified moderation endpoint/key or implement and test a provider-specific moderation adapter. A moderation failure currently fails closed and returns service unavailable; do not remove that gate just to make chat work.

## Release checklist

1. Add secrets only in the backend host's secret manager.
2. Confirm the chosen model is available and its current free-tier limits, data handling, retention, and permitted application/commercial use.
3. Verify moderation endpoint compatibility and run policy tests.
4. Test valid Firebase tokens, invalid tokens, oversized payloads, per-user/global limits, provider 429/5xx/timeouts, and malformed model output.
5. Confirm the Android APK contains no provider key and points only to the HTTPS Hunter backend.
6. Keep the public rollout disabled until backend hosting, monitoring, privacy disclosures, and abuse controls are in place.

The request counters in the current server are in-memory per process. They reset on restart and are not shared across replicas; replace them with a durable shared limiter before public launch. A free provider tier is suitable only for a controlled beta with strict caps and a clear service-unavailable state.
