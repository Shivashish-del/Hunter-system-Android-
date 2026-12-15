# Hunter System 2.0 — online preview

This branch builds the existing Android archive with a versioned source overlay. The original working offline branch is not altered. No model weights or native inference library are packaged. The APK must be under 200,000,000 bytes or CI fails.

## Configure online AI
1. Create/choose a Firebase project, add Android package com.aistudio.hunterindris.xrtz, enable Anonymous sign-in, download google-services.json. Base64-encode that Android client configuration and set GitHub Actions variable FIREBASE_ANDROID_CONFIG_B64. It is not the server credential.
2. Deploy online-v2/backend as an HTTPS service (e.g. Cloud Run with a Firebase-project service account and application default credentials). Set FIREBASE_PROJECT_ID and OPENAI_API_KEY securely on the server; never in Android or GitHub source. HUNTER_MODEL defaults to gpt-5-mini. Set request caps; the in-memory preview quota is per instance and resets on restart, so use one instance for preview and durable shared quotas, provider budget controls, abuse prevention/App Check and monitoring before public release. Anonymous Firebase auth alone is not sufficient to prevent account farming.
3. Set GitHub Actions variable HUNTER_AI_ENDPOINT to the HTTPS service URL. Rebuild. An unconfigured APK displays an explicit setup error for AI queries; there is no offline fallback.
4. Test legitimate learning, harmful requests, jailbreaks, mixed-language prompts, output moderation and network failure. Policy and moderation reduce risk, not guarantee prevention. The backend buffers answers until output moderation completes; speed must be measured in deployment.

## Ads
Preview uses Google's demo interstitial IDs; no revenue. Create AdMob app and video-enabled interstitial unit; configure consent/privacy messages, applicable audience/age requirements, video-only where supported, and app review before live release. Set ADMOB_APP_ID and ADMOB_AD_UNIT and ENABLE_LIVE_ADS=true only after test/approval. Google controls creative availability. One placement: successful new goal save, not edits, searches or chat. Skips unavailable ads, persists frequency limits of 3 minutes and two new goals between displays. No delayed ad. No guaranteed video fill.

## Timers
Examples: "set a 25-minute study timer", "pause timer", "resume timer", "cancel timer", "timer status". The app validates standalone commands locally; model output cannot execute actions. One timer at a time; persists across process death on the same boot. Notification permission is needed, exact-alarm access improves precision, Android may delay inexact alarms, and reboot resets timers. Test lock screen and permission denial. Chat requires internet; timer execution does not.

## Signing
Debug preview builds use a newly generated debug key unless an existing key is supplied. Android may reject an update over the prior APK because of signing mismatch; back up app data before any uninstall. Production requires a stable signing key.

## CI
Select feature/hunter-online-ai-v2 in the existing Android workflow. This branch uses its own workflow and automatically builds on pushes. CI runs backend policy tests, prepares the Android overlay, builds the APK and checks size and absence of offline AI assets. These are not live model or device tests.
