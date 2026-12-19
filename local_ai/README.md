# Hunter System Local AI Roadmap Generator

This package adds the shared Python search/model/roadmap core and a CLI. No GGUF model is bundled.

## Status

- Shared Python core, prompt/JSON validation, and CLI are implemented.
- Android inference is not yet validated. This repository branch currently exposes a ZIP artifact rather than an unpacked Android source tree, and no physical 4 GB Android device is available to this build environment.
- Kivy screen and quest-system adapter must be added after inspecting the unpacked app source and its existing quest interfaces.
- Model download/progress/hash verification and voice input remain later milestones.

## Android llama.cpp integration decision

Preferred Android path: compile llama.cpp with the Android NDK as an ARM64 native shared library and expose it through a small JNI bridge (option b). This avoids cross-compiling the full CPython extension and C++ dependency graph inside python-for-android. This is a design decision, not a validated build result; the bridge must pass the first on-device prompt test before release. Desktop/CLI development can use llama-cpp-python as an optional adapter.

## CLI

Install llama-cpp-python in the development environment and place the configured GGUF under ~/.hunter_system/models/ (or set HUNTER_MODEL_DIR). Then run:

    python -m local_ai.cli "Learn Python programming"

Search uses Python standard-library networking and DuckDuckGo HTML. It degrades to an empty source list on errors. No API key is required.

## Device test report still required

Record phone model, Android version, RAM, ABI, model SHA-256, peak process RSS, and generation tokens/second. These cannot be honestly reported until measured on real hardware. Initial context remains 2048 tokens.
