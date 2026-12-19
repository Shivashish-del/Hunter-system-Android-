# Hunter System Local AI Roadmap Generator

The Android application uses in-process llama.cpp JNI with the pinned Qwen 2.5 0.5B Instruct Q4_K_M model. The GGUF is downloaded/imported into app-private storage and SHA-256 verified; it is not bundled in the APK.

Optional keyless web research sends only the user's goal query to DuckDuckGo, retrieves bounded HTTPS excerpts, and passes those excerpts to the on-device model. The prompt, model output, and model weights are never sent to a cloud AI endpoint. If research is unavailable, the Android planner falls back to local knowledge and shows no citations.

The Python CLI/core in this directory is a development helper using llama-cpp-python; Android inference is the native JNI implementation. The configured default is Qwen 0.5B Q4_K_M at a conservative 1024-token context, not a larger replacement model.

Physical Android verification is still required. Record phone model, Android version, RAM, ABI, model SHA-256, context, peak PSS, and tokens/second. A 2 GB RAM profile is not a compatibility guarantee until tested on a real 2 GB ARM64 device.