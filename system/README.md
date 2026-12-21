# Hunter System Offline

This is a database-free edition of the existing Hunter Android app. All System progress and settings are in `files/hunter-system.json`; Android AtomicFile keeps writes recoverable. Timers use Android's local preferences. No database server, SQLite, Room, paid API, cloud inference or ads are included. The AI tab can send the current non-personal question to public Wikipedia or Crossref endpoints when **Public web lookup** is enabled (on by default, with an off switch and Wi-Fi-only option). It shows the retrieved excerpt and source link directly. Local model chat and the System work without Internet. Automatic Android cloud backup is disabled; backups are explicit JSON exports.

The native model is the existing pinned Gemma 3 270M instruction model, not a newly trained model. It is bundled during the build and installed automatically on first launch. The model file is 241,410,624 bytes. Runtime memory includes weights, context, buffers and the UI; this is NOT a measured RAM requirement. Target: ARM64 Android 8+; physical 4 GB phone performance remains to be measured.

## Architecture

```mermaid
flowchart TD
 UI[Compose interface] --> S[System service]
 S --> A[Model adapter]
 A --> N[Native llama.cpp]
 S --> V[Strict JSON validator]
 V --> UI
 UI --> G[Deterministic game engine]
 G --> F[Atomic local JSON file]
 G --> M[Bounded history summary]
 M --> S
```

Folders under `online-v2/overlay/app/src/main/java/com/example/`:

- `localai/`: existing model installation, inference and chat.
- `system/model/`: replaceable `SystemModel` interface and native adapter.
- `system/contract/`: strict System response parsing and safe text rendering.
- `system/game/`: quests, XP, rank, stats, streaks and rewards.
- `system/memory/`: JSON encoding, validation and atomic file persistence.
- `system/`: System service, interface and notifications.
- `ui/screens/HunterAiScreen.kt`: existing chat interface with optional System suggestions.

`system/prepare.py` creates this edition from the existing archive and overlays. Legacy database screens remain in the original repository/archive but are excluded from this generated application. A separate application ID (`com.aistudio.hunterindris.xrtz.offline`) lets this build install alongside the old app. It does not import legacy SQLite records.

## Models to evaluate on the 4 GB phone

| Model | Intended role | Trade-off | License |
|---|---|---|---|
| Gemma 3 270M IT, existing Q4 baseline | Current integration and small download | Small; limited reasoning and JSON reliability, so fallback is essential | Gemma terms |
| Qwen2.5 0.5B Instruct, quantized GGUF | Next small-model comparison | More weights; requires its own chat template and measured memory test | Apache 2.0 |
| Qwen2.5 1.5B Instruct, quantized GGUF | Quality-oriented comparison | Expected higher memory/latency; no verified 4 GB result | Apache 2.0 |

These are engineering candidates, not benchmark winners. No Qwen weights are downloaded or bundled here. Source cards:
https://huggingface.co/google/gemma-3-270m-it
https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct
https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct

Do not load a Qwen model with the Gemma turn template. Add a new SystemModel adapter with its proper tokenizer/template, pinned hash and model terms before switching. No training is required.

## System response contract

Exactly three fields, no additional properties:

```json
{"version":1,"template":"study_review","minutes":5}
```

`version` is integer 1. `template` must match the selected goal: `study_review`, `coding_practice`, `wellbeing_reflection` or `rest`. Study/coding/wellbeing minutes are integers 5, 10 or 15; rest minutes are 0. Duplicate keys, string/numeric coercion, missing keys, unknown fields, markdown fences, trailing content and oversized replies are rejected. One retry is permitted. Failures use a deterministic 5-minute safe template; rest bypasses inference. Cancellation propagates.

The System displays only trusted template text, never arbitrary model-authored activities. Food restriction, sleep deprivation, strenuous exercise and punishments cannot be encoded. General chat is a separate existing feature with its own local safety filter; it is not the authority for game actions. System output never awards XP, edits files, runs code or calls arbitrary tools.

## Game behavior

- Daily quests follow selected study/coding/wellbeing goals. Wellbeing is reflection and rest planning, not exercise prescription.
- One weekly and one boss quest per calendar week. Boss completion needs three completed daily quests that week. Boss means a learning milestone, not extreme physical effort.
- Recent success rate selects 5, 10 or 15 minutes. Rest days are excluded. Unopened days count as missed opportunities in the recent-rate calculation.
- XP: daily minutes × 2, weekly 40, boss 60. Levels: 1 + total XP / 100. Ranks: E (1–4), D (5–9), C (10–19), B (20–34), A (35–49), S (50+).
- Completing the same quest twice has no additional effect. Expired daily quests cannot earn rewards.
- Stats are practice minutes, not medical or intelligence measurements. Titles, skill unlocks and cosmetic inventory are calculated by code.
- Streaks count active days, bridge declared rest days, and break after a missed day. Today's incomplete quests do not break a streak early.
- Mild penalty: missed quests earn no XP/coins; earned progress is never deducted. Rest is always free.
- Skill tree: Focus I precedes Focus II; Planner is an independent branch. Unlocks are cosmetic progression, not claims of increased real-world ability.
- Weekly report uses the last seven days of completion dates. Local daily reminders run around 7 PM; Sunday reminders include the report. Android may defer notifications. Rest days suppress reminders.
- Memory is a bounded code-generated summary of profile, goals and recent totals; original history stays in the JSON file.

## Build and test

Install Git, Python 3, JDK 17, Android SDK, NDK 27.2.12479018, CMake 3.22.1 and Gradle 9.3.1. Building requires Internet to obtain dependencies and the model. The installed System and local model work offline; optional public web lookup uses Internet only when enabled in the AI tab.

```bash
git clone --branch feature/hunter-system-stage1 https://github.com/Shivashish-del/Hunter-system-Android-.git
cd Hunter-system-Android-
python3 -c "import zipfile; zipfile.ZipFile('hunter-system.zip').extractall('android-project')"
python3 system/prepare.py android-project
sdkmanager "platforms;android-36" "build-tools;36.0.0" "ndk;27.2.12479018" "cmake;3.22.1"
cd android-project
gradle --no-daemon :app:testDebugUnitTest --tests com.example.HunterSystemTest
cd ..
python3 system/bundle_model.py android-project
cd android-project
gradle --no-daemon assembleDebug
cd ..
python3 system/check_apk.py android-project/app/build/outputs/apk/debug/app-debug.apk
adb install android-project/app/build/outputs/apk/debug/app-debug.apk
```

The preparation script expects a FRESH extraction. Re-extract into a new directory before rerunning it. The CI workflow runs the same preparation, unit tests, model checksum verification, APK build and permission check.

## Stages and validation

| Stage | Runnable files | Tests/checks | Common issue and fix |
|---|---|---|---|
| Local chat | Existing `CompactAi`, `GemmaModel`, native JNI; System adapter and validator | Valid/invalid contracts, retry, fallback, cancellation; airplane-mode device chat | Model unavailable: let automatic extraction finish, open Local AI and retry initialization; verify free storage |
| Profile persistence | `HunterState`, `StateCodec`, `LocalStateFile` | JSON round-trip and invalid restore; restart app on device | Corrupt JSON: do not reset it silently; restore an exported backup |
| Quest/XP engine | `GameEngine` | Duplicate completion, expired quests, boss prerequisite, weekly uniqueness, streaks, difficulty and reward limits | Boss cannot complete: finish three daily quests this week; do not increase XP manually |
| Memory | `GameEngine.memory`, `SystemService` | Bounded summary and code-derived totals | Context overflow: native backend rejects it; retry/fallback keeps the app usable |
| Interface/notifications | `HunterSystemScreen`, `SystemReminder`, existing timer | Build; manual status/permission/rest/reboot tests | No notification: grant notification permission and allow Android background operation; inexact reminders may be delayed |
| Backup/settings/package | SAF export/restore, `system/prepare.py`, workflow and APK verifier | JSON validation, pending restore confirmation, bundled SHA, optional AI web permission | Restore invalid: use a version-1 Hunter JSON export; signature mismatch: use the same signing key for future updates |

Additional device checks before calling this production-ready: first launch with airplane mode enabled; app restart; double-tap completion; midnight/week rollover; canceled/invalid restore; denied notification permission; reminder after reboot; prolonged generation, peak process memory and thermal behavior on the 4 GB phone. Unit tests and APK assembly do not establish AI quality or physical-device compatibility.

## Licensing and cost

The reused llama.cpp engine is MIT licensed; model weights use their own terms. Gemma notice is packaged by the existing preparation script. Model terms: https://ai.google.dev/gemma/terms and https://ai.google.dev/gemma/prohibited_use_policy . This build does not integrate Ollama or Open WebUI code. It has no subscriptions, paid runtime APIs, ad SDKs or developer-hosted server. Storage and one-time build/download bandwidth are still needed.
