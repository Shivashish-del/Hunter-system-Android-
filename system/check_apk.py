import hashlib,sys,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
if len(sys.argv)>2:
    settings={x.attrib['name']:x.text for x in ET.parse(Path(sys.argv[2])/'app/src/main/res/values/hunter_gemma.xml').getroot()}
    expected=int(settings['hunter_gemma_bytes']); sha=settings['hunter_gemma_sha256']
else:
    expected=241410624; sha='3626e245220ca4a1c5911eb4010b3ecb7bdbf5bc53c79403c21355354d1e2dc6'
with zipfile.ZipFile(sys.argv[1]) as apk:
    assert 'lib/arm64-v8a/libhunter_llama_jni.so' in apk.namelist()
    with apk.open('assets/Hunter-Intelligence-1.0.gguf') as model:
        digest=hashlib.sha256(); count=0
        while block:=model.read(1024*1024):digest.update(block);count+=len(block)
    assert count==expected
    assert digest.hexdigest()==sha
print('APK contains verified model and ARM64 native engine')
