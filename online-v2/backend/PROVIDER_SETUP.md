# Hunter hosted AI provider configuration

The Android client authenticates users with Firebase and sends chat requests only to the Hunter HTTPS gateway. Provider credentials stay in backend secrets and must never be placed in Android resources, BuildConfig, assets, or the APK.

## Provider order

1. **Gemini is primary.** Configure `HUNTER_GEMINI_API_KEY`, `HUNTER_GEMINI_MODEL`, and optionally `HUNTER_GEMINI_API_BASE_URL`. The default base is Google's OpenAI-compatible Gemini endpoint: `https://generativelanguage.googleapis.com/v1beta/openai`.
2. **Groq is fallback.** Configure `HUNTER_GROQ_API_KEY`, `HUNTER_GROQ_MODEL`, and optionally `HUNTER_GROQ_API_BASE_URL`. The default base is `https://api.groq.com/openai/v1`.
3. The optional legacy OpenAI-compatible provider (`HUNTER_AI_API_KEY`, `HUNTER_AI_API_BASE_URL`, `HUNTER_MODEL`) is retained only as a compatibility option.

The backend tries providers in this order. It moves to the next provider only for network/timeouts and transient HTTP statuses 408, 429, 500, 502, 503, or 504. It does **not** hide invalid credentials or malformed requests by silently failing over. Provider errors and credentials are never returned to the Android client.

Example secret names (set values only in the hosting platform's secret manager):

```text
FIREBASE_PROJECT_ID=...
GOOGLE_APPLICATION_CREDENTIALS=... (or workload identity)
HUNTER_GEMINI_API_KEY=...
HUNTER_GEMINI_MODEL=<model enabled for the project>
HUNTER_GROQ_API_KEY=...
HUNTER_GROQ_MODEL=<model enabled for the account>
HUNTER_MODERATION_API_KEY=...
HUNTER_MODERATION_API_BASE_URL=https://api.openai.com/v1
HUNTER_MODERATION_MODEL=omni-moderation-latest
DAILY_REQUEST_CAP=...
USER_DAILY_CAP=...
```

Do not copy example placeholders into production. Verify model IDs, free-tier limits, data handling, retention, and application/commercial terms in the provider consoles before enabling beta traffic. Free tiers can change and do not guarantee unlimited use.

## Moderation and release safety

The current backend moderation call expects the OpenAI `/moderations` response schema. Configure a separately verified moderation endpoint/key. Do not assume Gemini or Groq chat compatibility means their moderation APIs are compatible. Moderation failure remains fail-closed; do not remove the gate to make chat work.

## Cloudflare gateway migration

The current checked-in client talks to the Firebase-authenticated Hunter backend endpoint. A Cloudflare Worker front door is a planned deployment stage, **not yet deployed or configured**. Before switching the Android endpoint, implement and test the Worker as a strict HTTPS proxy with request-size limits, origin restrictions, rate limiting, secret bindings, Firebase-token verification (or a verified backend-auth handoff), and no provider secrets in client code. Do not expose a public unauthenticated provider proxy.

## Operational limits

The current request counters are in-memory per process. They reset on restart and are not shared across replicas. Replace them with a durable shared limiter before public launch. Add monitoring, consent/privacy disclosures, abuse controls, and an operator kill switch before a public release.
