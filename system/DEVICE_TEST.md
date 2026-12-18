# Realme 8 (4 GB) test

1. Install the PR's `Hunter-System-Offline-APK` debug artifact from its successful GitHub Actions run. This build bundles the pinned Gemma 3 270M Q4 model. Do not use an older Hunter APK for this comparison.
2. Enable Developer options and USB debugging on the phone. Install Android platform tools (`adb`) on the computer. Run `adb devices` and approve the phone's prompt.
3. Close other apps, open Hunter System Offline, select **Local AI**, and wait for **ready**. Keep the phone connected and unlocked.
4. Run `python3 system/device_benchmark.py` on the computer. Enter the three prompts exactly. Press Enter immediately after tapping **Send**, then again when each full answer appears. Save screenshots or paste the replies.
5. Repeat after a fresh app launch. Record Android version, available storage, whether the phone was warm, and any crash, app restart, or Android process kill.
6. Send `hunter_device_benchmark.json` and screenshots for quality scoring. Check factual accuracy, whether each follow-up uses the previous answer, clarity, repetition, and whether the model admits uncertainty. A successful build or three plausible answers alone do not establish broad AI quality.

The script samples **app process PSS**, which includes shared mapped pages proportionally. It does not measure all system memory or a native model-only peak. JNI returns a complete string, so the timing is **time to visible complete answer**, with human keypress delay. It cannot report time to first token. A real 4 GB support claim requires repeat runs without process kills and acceptable speed and memory on that phone.
