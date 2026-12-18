#!/usr/bin/env python3
"""Run a small, reproducible host quality probe for a pinned GGUF.

This measures answer content on CI, not Android speed or memory.
"""
import json
import subprocess
import sys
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

results = []
for question in CASES:
    prompt = ("<|im_start|>system\nYou are Hunter AI. Answer clearly in English with correct facts. "
              "Check arithmetic and units. Admit uncertainty. Keep answers brief."
              "<|im_end|>\n<|im_start|>user\n" + question +
              "<|im_end|>\n<|im_start|>assistant\n")
    completed = subprocess.run([str(CLI), "-m", str(MODEL), "-p", prompt,
                                "-n", "80", "--temp", "0.05", "--no-display-prompt"],
                               text=True, capture_output=True, timeout=120)
    if completed.returncode:
        raise SystemExit(completed.stderr[-2000:])
    raw = completed.stdout
    answer = raw.rsplit("<|im_start|>assistant\n", 1)[-1].split("[ Prompt:", 1)[0].strip()
    print("QUESTION:", question)
    print("ANSWER:", answer[:1500], "\n")
    results.append({"question": question, "answer": answer})
OUTPUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
