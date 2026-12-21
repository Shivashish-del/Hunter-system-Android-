# Hunter System cloud AI architecture

This branch is moving Hunter System from user-managed on-device GGUF inference to hosted AI. The Android app authenticates with Firebase, performs explicit public-web research for roadmap goals, validates the retrieved source URLs, and sends the research plus conversation to the Hunter HTTPS gateway. Gemini is the primary provider and Groq is the transient-failure fallback. Provider keys remain on the backend and must never be embedded in the APK.

## Current implementation

- Android Compose Hunter AI interface and local conversation-history storage.
- Mandatory online research before roadmap generation; no unaudited fallback roadmap is returned when research fails.
- Public research adapters for Wikipedia, Wikidata, Crossref and OpenAlex, with HTTPS host allowlisting.
- Firebase anonymous authentication and bearer-token verification in the backend.
- Gemini-first / Groq-fallback provider routing.
- Fail-closed moderation contract and request validation.
- Actual gateway health probing in the Android UI.
- CI-only compile configuration that uses deliberately invalid placeholders when owner configuration is missing. Its artifact is not a release APK and cannot connect to cloud AI.
- Legacy GGUF/native inference files are removed from the generated cloud AI build.

## Owner configuration still required

The app cannot make authenticated cloud AI requests until the owner creates/configures a Firebase project, enables anonymous sign-in, deploys the backend to an HTTPS host, configures Gemini and moderation secrets (and optional Groq fallback) in the host secret manager, and supplies the Android Firebase client values plus backend URL as GitHub Actions repository variables. Follow backend/PROVIDER_SETUP.md and backend/DEPLOYMENT_CHECKLIST.md.

## Release gates

A successful compile and unit-test run do not establish production readiness. Release still requires a real configured backend, end-to-end Firebase authentication, live AI and moderation tests, research citation verification, signed release build, keyboard and lifecycle testing, and real-device validation including a 2 GB RAM device. CI placeholder APKs are not for distribution.

The free-tier availability and limits of AI providers may change. Do not promise unlimited or permanently free inference. The current per-process quota counters are not durable across restarts or replicas and must be replaced before public launch.
