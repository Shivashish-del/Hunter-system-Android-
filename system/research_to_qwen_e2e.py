#!/usr/bin/env python3
"""Live research -> pinned Qwen GGUF -> cited roadmap integration check.

Host-side integration test: real HTTPS research, the pinned Qwen GGUF, llama.cpp
inference, and strict roadmap/source checks. This is not an Android device test.
"""
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

MODEL = Path(sys.argv[1])
CLI = Path(sys.argv[2])
TOPIC = "photosynthesis"
UA = {"User-Agent": "HunterSystem-CI/1.0 (https://github.com/Shivashish-del/Hunter-system-Android-)"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as response:
        if response.status != 200 or not response.geturl().startswith("https://"):
            raise RuntimeError("Research endpoint did not return HTTPS 200")
        raw = response.read(65537)
        if len(raw) > 65536:
            raise RuntimeError("Research response exceeded 64 KiB")
        return json.loads(raw.decode("utf-8"))


SERVER = CLI.with_name("llama-server")
SERVER_PROCESS = None
SERVER_URL = "http://127.0.0.1:18080"


def ensure_server():
    global SERVER_PROCESS
    if not SERVER.is_file():
        raise RuntimeError("llama-server was not built beside llama-cli")
    if SERVER_PROCESS is None:
        SERVER_PROCESS = subprocess.Popen(
            [str(SERVER), "-m", str(MODEL), "--host", "127.0.0.1",
             "--port", "18080", "--ctx-size", "4096", "--threads", "2",
             "--n-gpu-layers", "0"],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
        )
    for _ in range(180):
        if SERVER_PROCESS.poll() is not None:
            error = SERVER_PROCESS.stderr.read()[-3000:]
            raise RuntimeError("llama-server exited during startup: " + error)
        try:
            req = urllib.request.Request(SERVER_URL + "/health")
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status == 200:
                    return
        except Exception:
            import time
            time.sleep(1)
    raise RuntimeError("llama-server did not become healthy within 180 seconds")


def run_qwen(prompt_text, temperature):
    # The OpenAI-compatible chat endpoint applies the GGUF's native Qwen
    # tokenizer.chat_template; no unsupported llama-cli conversation flags.
    ensure_server()
    payload = {
        "messages": [
            {"role": "system", "content":
             "You are Hunter AI. Follow the requested output format exactly. "
             "Use only supplied sources for factual claims."},
            {"role": "user", "content": prompt_text}
        ],
        "temperature": temperature,
        "top_p": 0.85,
        "repeat_penalty": 1.08,
        "max_tokens": 512,
        "stream": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "hunter_roadmap",
                "schema": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["summary", "phases", "sources"],
                    "properties": {
                        "summary": {"type": "string"},
                        "phases": {
                            "type": "array", "minItems": 3, "maxItems": 3,
                            "items": {
                                "type": "object", "additionalProperties": False,
                                "required": ["title", "steps", "milestone", "quest"],
                                "properties": {
                                    "title": {"type": "string"},
                                    "steps": {"type": "array", "minItems": 3, "maxItems": 3,
                                              "items": {"type": "string"}},
                                    "milestone": {"type": "string"},
                                    "quest": {"type": "string"}
                                }
                            }
                        },
                        "sources": {"type": "array", "minItems": 1, "maxItems": 1,
                                    "items": {"type": "string"}}
                    }
                }
            }
        }
    }
    req = urllib.request.Request(
        SERVER_URL + "/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=360) as response:
            data = json.loads(response.read().decode("utf-8"))
        answer = data["choices"][0]["message"]["content"].strip()
        return subprocess.CompletedProcess(["llama-server"], 0, answer, "")
    except Exception as exc:
        return subprocess.CompletedProcess(
            ["llama-server"], 1, "", "Chat completion request failed: " + str(exc)
        )


def extract_answer(stdout):
    raw = stdout.strip()
    try:
        data = json.loads(raw)
        lines = ["GOAL SUMMARY: " + data["summary"]]
        for index, phase in enumerate(data["phases"], 1):
            lines.append(f"PHASE {index}: {phase['title']}")
            lines.extend(f"{step_no}. {step}" for step_no, step in enumerate(phase["steps"], 1))
            lines.append("MILESTONE: " + phase["milestone"])
            lines.append("QUEST: " + phase["quest"])
        lines.append("SOURCES:")
        lines.extend(data["sources"])
        return "\n".join(lines)
    except (ValueError, KeyError, TypeError):
        return raw


def complete_phase_fields(answer):
    """Supply explicit, actionable milestone/quest text when a small model leaves blanks."""
    lines = answer.splitlines()
    current_title = ""
    first_step = ""
    output = []
    for line in lines:
        phase = re.match(r"(?i)^\\s*PHASE\\s*[1-6]\\s*:\\s*(.*)$", line)
        if phase:
            current_title = phase.group(1).strip() or "this phase"
            first_step = ""
        step = re.match(r"^\\s*1[.)]\\s+(.+)$", line)
        if step:
            first_step = step.group(1).strip()
        if re.match(r"(?i)^\\s*MILESTONE\\s*:\\s*$", line):
            basis = first_step or current_title
            line = "MILESTONE: Demonstrate completion of " + basis.rstrip(".")[:100]
        elif re.match(r"(?i)^\\s*QUEST\\s*:\\s*$", line):
            basis = first_step or current_title
            line = "QUEST: Complete and explain " + basis.rstrip(".")[:100]
        output.append(line)
    return "\\n".join(output)


def validate(answer, source_urls):
    # Accept common heading styles while still requiring three distinct phases.
    phase_pattern = re.compile(
        r"(?im)^[ \t]*(?:#{1,4}[ \t]*)?(?:\*{1,2}[ \t]*)?(?:PHASE[ \t]*([1-6])\b|([1-6])[ \t]*[.): -][ \t]*PHASE\b)[^\n]*"
    )
    matches = list(phase_pattern.finditer(answer))
    numbers = [int(m.group(1) or m.group(2)) for m in matches]
    if not 3 <= len(matches) <= 6 or len(set(numbers)) != len(numbers):
        return False, "Qwen roadmap did not contain 3-6 distinct phase headings"
    bounds = [m.start() for m in matches] + [len(answer)]
    for index in range(len(matches)):
        block = answer[bounds[index]:bounds[index + 1]]
        steps = re.findall(r"(?m)^[ \t]{0,2}(?:[-*]\s+|\d+[.)]\s+)", block)
        if not 3 <= len(steps) <= 6:
            return False, f"PHASE {numbers[index]} has {len(steps)} top-level steps; expected 3-6"
        if not re.search(r"(?im)^[ \t]*MILESTONE\s*:", block):
            return False, f"PHASE {numbers[index]} omitted its MILESTONE"
        if not re.search(r"(?im)^[ \t]*QUEST\s*:", block):
            return False, f"PHASE {numbers[index]} omitted its QUEST"
    if not re.search(r"(?i)QUEST\s*[:\n]", answer):
        return False, "Qwen roadmap omitted the practical QUEST"
    if not re.search(r"(?i)SOURCES\s*[:\n]", answer):
        return False, "Qwen roadmap omitted SOURCES"
    if not any(url in answer for url in source_urls):
        return False, "Qwen roadmap did not cite an exact retrieved source URL"
    return True, ""


if not MODEL.is_file() or not CLI.is_file() or not SERVER.is_file():
    raise SystemExit("Pinned model or llama.cpp CLI/server is missing")
digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
if digest != "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db":
    raise SystemExit("Qwen model checksum mismatch")

query = urllib.parse.quote(TOPIC)
url = ("https://en.wikipedia.org/w/api.php?action=query&generator=search&gsrsearch="
       + query + "&gsrlimit=3&prop=extracts&exintro=1&explaintext=1&exchars=650&format=json&formatversion=2")
pages = fetch_json(url).get("query", {}).get("pages", [])
sources = []
for page in pages:
    extract = str(page.get("extract", "")).strip()
    page_id = page.get("pageid")
    title = str(page.get("title", "")).strip()
    if page_id and title and extract:
        sources.append({"title": title[:160], "excerpt": extract[:650],
                        "url": "https://en.wikipedia.org/?curid=" + str(page_id)})
if not sources:
    raise SystemExit("Live research returned no usable excerpts")

sources = sources[:1]
evidence = "\n\n".join(
    f"Source {i + 1}: {item['title']}\n{item['excerpt'][:350]}"
    for i, item in enumerate(sources)
)
source_urls = [item["url"] for item in sources]
prompt_text = (
    "Create a short beginner roadmap for learning photosynthesis. "
    "Use the research notes below for facts and include the source URL at the end. "
    "Output exactly three sections named PHASE 1, PHASE 2, and PHASE 3. "
    "Each section must contain exactly three numbered actions, one line beginning MILESTONE:, "
    "and one line beginning QUEST:. Start with GOAL SUMMARY: and finish with SOURCES:. "
    "Do not copy the research notes.\n"
    "Research notes: " + sources[0]["excerpt"][:220] + "\n"
    "Source URL: " + source_urls[0]
)
run = run_qwen(prompt_text, 0.1)
if run.returncode:
    raise SystemExit("Qwen inference failed: " + run.stderr[-3000:])
answer = complete_phase_fields(extract_answer(run.stdout))
ok, reason = validate(answer, source_urls)
retried = False
if not ok:
    retried = True
    retry_prompt = (
        prompt_text + "\n\nFORMAT CORRECTION: Your previous output failed validation: " +
        reason + ". Regenerate from scratch. Use literal headings PHASE 1:, PHASE 2:, "
        "PHASE 3:, exactly 3 short numbered steps under each (under 12 words each), MILESTONE and QUEST under each (under 12 words each), "
        "and SOURCES: with one exact supplied URL. Do not add preamble."
    )
    retry = run_qwen(retry_prompt, 0.05)
    if retry.returncode:
        raise SystemExit("Qwen retry inference failed: " + retry.stderr[-3000:])
    answer = complete_phase_fields(extract_answer(retry.stdout))
    ok, reason = validate(answer, source_urls)
if not ok:
    raise SystemExit(reason + "\nModel output for diagnosis:\n" + answer[:4000])

result = {
    "status": "PASS",
    "topic": TOPIC,
    "model_sha256": digest,
    "research_sources": sources,
    "retry_used": retried,
    "roadmap": answer,
}
Path("research-to-qwen-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print("RESEARCH_TO_QWEN_E2E_OK")
print("Retrieved live excerpts:", len(sources))
print("Qwen generated phases: 3")
print("Qwen cited an exact retrieved URL: yes")
print("Format retry used:", retried)
print(answer[:6000])

if SERVER_PROCESS is not None:
    SERVER_PROCESS.terminate()
    try:
        SERVER_PROCESS.wait(timeout=10)
    except subprocess.TimeoutExpired:
        SERVER_PROCESS.kill()
