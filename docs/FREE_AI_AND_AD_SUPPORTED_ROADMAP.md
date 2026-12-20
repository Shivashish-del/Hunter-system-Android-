# Hunter System: Free AI and Ad-Supported Launch Plan

## Product promise
- The Android app is free to install and use.
- Users never enter provider API keys and never pay for AI during the initial launch.
- Ads are used to help fund ongoing operation and development.
- AI availability is subject to provider free-tier quotas, rate limits, and outages. Do not promise unlimited or permanently free AI.
- Do not ship a provider secret in the APK. APK contents can be extracted.

## Architecture decision
Use a provider-neutral AI gateway interface in the app. The app calls a controlled backend endpoint; the backend selects an available provider/model, enforces quotas, caches safe reusable results, and returns normalized responses with source metadata. Provider keys stay server-side.

### Provider strategy
1. Start with a provider that offers a currently available free developer tier and permits the intended use. Verify quotas, regional availability, data handling, and commercial/ads-supported terms before enabling it.
2. Add a second provider only after its free tier and terms are verified. Use fallback on quota or availability errors, not parallel fan-out by default (parallel calls multiply cost).
3. Keep research separate from model inference: retrieve public sources, deduplicate, preserve URLs and dates, then ask the model to synthesize evidence. Label source metadata separately from verified claims.
4. Keep a deterministic no-model fallback for core app functions: quest tracking, XP, ranks, skill tree, saved roadmaps, and local progress must continue to work if AI quota is exhausted.

## Abuse and cost controls
- Anonymous install/device identifiers are not strong authentication. Add backend-issued short-lived session tokens and abuse controls.
- Apply per-device, per-IP, and global daily request/token budgets; rate limits; request-size limits; timeouts; and concurrency caps.
- Cache research by normalized query and freshness window. Do not cache private user content across users.
- Provide clear quota-exhausted messaging and retry windows. Never silently switch to a paid provider.
- Add a remote kill switch and provider budget alerts.
- Do not collect more personal data than necessary. Avoid storing raw prompts unless required; document retention and deletion.

## Ads plan
- Use a reputable mobile ad network's official Android SDK only after the app has a privacy policy, data-safety disclosures, consent flow where legally required, and a verified publisher account.
- Prefer a small banner or clearly separated native placement on non-critical screens. Do not place ads over quest completion, AI output, buttons, or navigation.
- Consider rewarded ads only as optional extra usage after the core experience is reliable; never make basic progress or safety-critical functionality depend on watching ads.
- Do not assume ad revenue will cover AI costs at launch. Start with conservative global AI quotas and measure actual revenue per active user before increasing limits.

## Rollout gates
### Gate 1 — Engineering prototype
- Provider interface and backend proxy implemented.
- Keys absent from APK and repository.
- One provider integration passes automated tests.
- Quota exhaustion and provider outage return graceful, free-tier-safe errors.
- Core quests/progression remain usable without AI.

### Gate 2 — Private beta
- Verify provider terms and quota in the actual deployment region.
- Test abuse limits, caching, latency, and fallback.
- Add privacy policy, consent, and ad SDK test mode.
- Test on low-memory Android devices.

### Gate 3 — Public free launch
- Enable production ads only after publisher approval and policy checks.
- Start with conservative AI quotas and monitoring.
- Review costs, ad revenue, retention, and failures weekly.
- Increase usage only when measured revenue and quota capacity support it.

## Non-negotiable safeguards
- No hard-coded shared API key in the Android client.
- No hidden paid fallback.
- No claim of unlimited AI or guaranteed free provider access.
- No APK release until the six Hunter System priorities and release checks are complete.
- Keep local deterministic game/progression features available even when online AI is unavailable.
