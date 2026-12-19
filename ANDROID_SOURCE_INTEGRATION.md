# Android local AI roadmap integration

## Source package reviewed

The supplied `Hunter_System_Local_AI_Android_Source(1).zip` contains a Kotlin/Jetpack Compose Android application, a JNI wrapper, and a CMake target for llama.cpp. The source package is the integration reference for this work.

## Existing local inference components

- `com.example.localai.NativeLlama`: JNI facade for loading a GGUF and generating text.
- `com.example.localai.LocalAiEngine`: app-private model storage and coroutine-dispatched inference.
- `com.example.ui.screens.HunterAiScreen`: current Compose chat screen.
- `app/src/main/cpp/CMakeLists.txt` and `hunter_llama_jni.cpp`: native llama.cpp build and JNI implementation.

## Required changes before this can be called integrated

1. Replace the current bundled-model install path with a first-run model download/import flow. Download to a temporary file, report progress, verify expected size and SHA-256, then atomically move into app-private storage. Never bundle the GGUF in the APK.
2. Keep the supplied Qwen 2.5 0.5B Instruct Q4_K_M model as the initial low-memory profile. Do not silently switch to a larger model. A model picker can be added later.
3. Make context length configurable, defaulting to 2048 only when the device can safely allocate it; retain a lower-memory fallback and expose a clear load failure rather than promising 2 GB compatibility without measurement.
4. Add a typed roadmap result with a goal, summary, 3–6 phases, 3–6 steps per phase, a quest per phase, and source URLs.
5. Add a roadmap service that calls local inference, validates the JSON response, strips surrounding text, retries once with a stricter prompt and lower temperature, and reports a useful error if validation still fails.
6. Add optional keyless web research with an offline fallback. Network research must be clearly distinguished from the fully local model inference; the app must never send prompts to a cloud AI service.
7. Replace or extend the current chat-first AI screen with a roadmap generator and rendered phase/quest cards. Keep the model import/load status visible.
8. Connect generated quests through the existing app's quest/habit workflow only after explicit user confirmation. AI output must not award XP, change rank, or bypass progression validation.
9. Keep rank/progression rules untouched. In particular, do not alter the established S-rank or S++ time requirements.
10. Add unit tests for schema validation, malformed output, retry behavior, offline research, and quest-import safety.

## Verification status

The supplied ZIP is source code, not a verified APK. The native llama.cpp target, JNI signatures, Gradle build, memory use, and token speed still require an Android NDK build and physical-device testing. No claim of a successful Android build or 2 GB device compatibility is made here.

## Build outline

Open the project in Android Studio, install the Android SDK and NDK plus CMake 3.22.1, allow the pinned llama.cpp dependency to resolve, then run:

```bash
./gradlew testDebugUnitTest
./gradlew assembleDebug
```

Install and exercise the resulting debug APK on a physical ARM64 device, recording peak RAM, model load time, and generation speed before setting compatibility claims.
