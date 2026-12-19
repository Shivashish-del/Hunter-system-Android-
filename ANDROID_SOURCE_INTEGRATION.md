# Android local AI roadmap integration

## Source integration

The Android app is stored in `hunter-system.zip`. The branch now carries `android-overlay.patch.gz`, a source overlay applied by `.github/workflows/android.yml` immediately after extracting the archive. The CI build therefore compiles the integrated Android source, not the unmodified ZIP alone.

## Implemented in the Android overlay

- Native in-process llama.cpp JNI inference; arm64-v8a only.
- Official Qwen 2.5 0.5B Instruct Q4_K_M GGUF, pinned revision and SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
- Model download/import to app-private storage with progress, temporary-file handling, GGUF validation and SHA-256 verification; model weights are not bundled in the APK.
- Roadmap UI and local JSON planner: 3–6 phases, 3–6 steps per phase, one measurable quest per phase, one strict retry, and validated source URLs.
- Optional keyless DuckDuckGo research. Only the goal query is sent to the search engine; the AI prompt and model output stay on-device. Research failure falls back to offline local generation.
- Firebase, Gemini, Google Services and Secrets Gradle dependencies/plugins removed from the Android build.
- Conservative device memory profile: 1024-token context / one CPU thread for low-memory and 2 GB-class devices; native context allocation can fall back further. The app refuses model loading under a low-memory condition.
- AI-generated plans do not award XP, change ranks or complete quests. Existing progression code is not modified.
- Unit tests for roadmap validation/source allowlisting and memory-profile selection, plus an instrumented on-device model smoke test.

## Verification status

The previous CI run `50520319818` built the pre-overlay source archive successfully, verified the ARM64 JNI library and confirmed no GGUF was bundled. That APK is not the final roadmap build.

The new overlay-enabled build is running under GitHub Actions. Its Gradle tests, NDK build, APK inspection and artifact upload must all pass before a candidate APK is considered build-verified.

Physical-device verification is still mandatory: install the candidate on a real ARM64 Android phone, import/download the model, run repeated inference offline and with web research, and record peak PSS, load time, token speed and thermal behavior. A real 2 GB RAM device must pass those tests before 2 GB compatibility can be claimed. This environment cannot operate the user's phone or report those measurements.

## Release gate

Do not label the app complete or distribute a final APK until the overlay-enabled CI build and physical-device tests pass. A CI debug APK is a test artifact; a production release requires the user's own signing key.
