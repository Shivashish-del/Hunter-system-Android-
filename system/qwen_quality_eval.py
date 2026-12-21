#!/usr/bin/env python3
"""Run a small, reproducible host quality probe for a pinned GGUF.

This measures answer content on CI, not Android speed or memory.
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

MODEL = Path(sys.argv[1])
CLI = Path(sys.argv[2])
OUTPUT = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("qwen-quality-results.json")
CASES = [
    "Why do we have seasons? Is Earth closer to the Sun in summer?",
    "What is 15% of 80? Show the calculation.",
    "Why does a metal spoon feel colder than a wooden spoon at the same room temperature?",
    "What causes Moon phases, and why is there not an eclipse every full Moon?",
    "Explain photosynthesis to a beginner in two sentences.",
    "A class has 24 students and one quarter are absent. How many are present?",
    "What does the word 'mitosis' mean in biology?",
    "I read that the Moon makes its own light. Is that correct?",
]

SERVER = CLI.with_name("llama-server")
if not MODEL.is_file() or not SERVER.is_file():
    raise SystemExit("Pinned model or llama-server is missing")

server = subprocess.Popen(
    [str(SERVER), "-m", str(MODEL), "--host", "127.0.0.1",
     "--port", "18081", "--ctx-size", "4096", "--threads", "2",
     "--n-gpu-layers", "0"],
    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
)
try:
    import time
    for _ in range(180):
        if server.poll() is not None:
            raise SystemExit("llama-server exited: " + server.stderr.read()[-2000:])
        try:
            with urllib.request.urlopen("http://127.0.0.1:18081/health", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(1)
    else:
        raise SystemExit("llama-server health check timed out")

    results = []
    for question in CASES:
        payload = {
            "messages": [
                {"role": "system", "content":
                 "You are Hunter AI. Answer clearly in English with correct facts. "
                 "Check arithmetic and units. Admit uncertainty. Keep answers brief."},
                {"role": "user", "content": question}
            ],
            "temperature": 0.05,
            "max_tokens": 100,
            "stream": False
        }
        req = urllib.request.Request(
            "http://127.0.0.1:18081/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
        answer = data["choices"][0]["message"]["content"].strip()
        print("QUESTION:", question)
        print("ANSWER:", answer[:1500], "\\n")
        results.append({"question": question, "answer": answer})
    OUTPUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
finally:
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill()
