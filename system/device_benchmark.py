#!/usr/bin/env python3
"""Manual, repeatable 4 GB Android chat measurement with adb.

The app's JNI bridge returns complete responses, so this measures time to the
visible full reply, not time to first token. Human keypress adds some latency.
"""
import json
import re
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

PACKAGE = "com.aistudio.hunterindris.xrtz.offline"
PROMPTS = [
    "Explain why the Moon has phases. Include a simple observation I can make tonight.",
    "Does a lunar eclipse happen at every full Moon? Explain why or why not.",
    "Summarize the difference between Moon phases and eclipses in two sentences.",
]


def adb(*args):
    result = subprocess.run(["adb", *args], text=True, capture_output=True, timeout=12)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "adb failed")
    return result.stdout.strip()


def pss_kb():
    output = adb("shell", "dumpsys", "meminfo", PACKAGE)
    match = re.search(r"^\s*TOTAL\s+(\d+)\s+", output, re.MULTILINE)
    return int(match.group(1)) if match else None


def sample(stop, points):
    while not stop.wait(0.5):
        try:
            pid = adb("shell", "pidof", PACKAGE).strip()
            points.append({"time": time.time(), "pid": pid, "pss_kb": pss_kb() if pid else None})
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            points.append({"time": time.time(), "error": str(exc)})


def main():
    devices = adb("devices")
    if "\tdevice" not in devices:
        raise SystemExit("Connect one Android phone, enable USB debugging, and accept its authorization prompt.")
    print("Phone:", adb("shell", "getprop", "ro.product.model"))
    print("Reported RAM (kB):", adb("shell", "cat", "/proc/meminfo").splitlines()[0])
    print("Open Hunter AI. Wait for the model to show ready, then press Enter.")
    input()
    results = []
    for prompt in PROMPTS:
        print("\nType this exact prompt into Hunter AI:\n", prompt)
        input("Press Enter immediately AFTER tapping Send: ")
        started = time.monotonic()
        points = []
        stop = threading.Event()
        worker = threading.Thread(target=sample, args=(stop, points), daemon=True)
        worker.start()
        input("Press Enter as soon as the complete reply is visible: ")
        elapsed = time.monotonic() - started
        stop.set(); worker.join(timeout=2)
        print("Copy or screenshot the reply for quality review.")
        reply = input("Paste the reply here (or enter screenshot filename): ")
        pids = {p.get("pid") for p in points if p.get("pid")}
        row = {"prompt": prompt, "reply": reply, "visible_reply_seconds": round(elapsed, 2),
               "peak_pss_mb": round(max((p["pss_kb"] for p in points if p.get("pss_kb")), default=0) / 1024, 1),
               "process_pids": sorted(pids), "process_missing_samples": sum(not p.get("pid") for p in points),
               "samples": points}
        results.append(row)
        print("Elapsed:", row["visible_reply_seconds"], "s; peak app PSS:", row["peak_pss_mb"], "MiB")
    output = Path("hunter_device_benchmark.json")
    output.write_text(json.dumps({"package": PACKAGE, "captured_at": datetime.now(timezone.utc).isoformat(),
                                  "measurement_note": "Visible complete reply, not first token; PSS is app process only.",
                                  "results": results}, indent=2), encoding="utf-8")
    print("Saved", output.resolve())
    print("Send this JSON file and screenshots of the three replies for review.")


if __name__ == "__main__":
    main()
