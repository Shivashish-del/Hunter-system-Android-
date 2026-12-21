"""Download and cryptographically verify the pinned Qwen GGUF model."""
import hashlib
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(sys.argv[1])
xml_path = root / "app/src/main/res/values/hunter_gemma.xml"
tree = ET.parse(xml_path)
resources = tree.getroot()
settings = {item.attrib["name"]: item for item in resources}
url = settings["hunter_gemma_url"].text or ""
sha = settings["hunter_gemma_sha256"].text or ""
assert url.startswith("https://huggingface.co/"), "Model URL must use Hugging Face HTTPS"
assert len(sha) == 64 and all(c in "0123456789abcdef" for c in sha), "Invalid pinned SHA-256"

dest = root / "app/src/main/assets/Hunter-Intelligence-1.0.gguf"
dest.parent.mkdir(parents=True, exist_ok=True)
part = dest.with_suffix(".partial")
digest = hashlib.sha256()
count = 0
try:
    request = urllib.request.Request(url, headers={"User-Agent": "HunterSystem-ModelBundle/1.0", "Accept-Encoding": "identity"})
    with urllib.request.urlopen(request, timeout=90) as response, part.open("wb") as out:
        assert response.url.startswith("https://"), "Model download redirected away from HTTPS"
        advertised = response.headers.get("Content-Length")
        while block := response.read(1024 * 1024):
            count += len(block)
            assert count <= 600_000_000, "Downloaded model exceeds the 600 MB safety limit"
            digest.update(block)
            out.write(block)
    actual_sha = digest.hexdigest()
    assert actual_sha == sha, (
        f"Model SHA-256 mismatch: expected {sha}, got {actual_sha}; "
        f"downloaded {count} bytes (server Content-Length={advertised})"
    )
    assert count >= 100_000_000, f"Model file is unexpectedly small: {count} bytes"
    # Use the measured byte count, not a manually rounded/guessed size, so
    # first-launch copy and integrity checks match the exact pinned artifact.
    settings["hunter_gemma_bytes"].text = str(count)
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)
    part.replace(dest)
finally:
    part.unlink(missing_ok=True)

print(f"Bundled verified Qwen GGUF: {count} bytes; SHA-256 {sha}")
