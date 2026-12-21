"""Verify the cloud-AI debug APK contains no bundled local model or provider secrets."""
import re
import sys
import zipfile

apk_path = sys.argv[1]
with zipfile.ZipFile(apk_path) as apk:
    names = apk.namelist()
    assert "AndroidManifest.xml" in names, "APK manifest is missing"
    model_files = [name for name in names if name.lower().endswith(".gguf")]
    assert not model_files, f"Cloud-AI APK must not bundle local GGUF models: {model_files}"

    # Scan packaged text/resources for obvious provider credential leakage.
    for name in names:
        if not (name.endswith((".xml", ".json", ".properties", ".txt", ".kt", ".java"))):
            continue
        try:
            data = apk.read(name)
        except (KeyError, OSError):
            continue
        assert b"AIza" not in data, f"Possible Google API key in {name}"
        assert b"gsk_" not in data, f"Possible Groq API key in {name}"
        assert b"sk-" not in data, f"Possible provider API key in {name}"

print("APK has no bundled GGUF model or obvious provider API keys")
