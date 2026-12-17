"""Download only the pinned baseline already configured by the existing project."""
import hashlib, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
root=Path(sys.argv[1])
settings={x.attrib['name']:x.text for x in ET.parse(root/'app/src/main/res/values/hunter_gemma.xml').getroot()}
url=settings['hunter_gemma_url']; expected=int(settings['hunter_gemma_bytes']); sha=settings['hunter_gemma_sha256']
assert url.startswith('https://huggingface.co/')
dest=root/'app/src/main/assets/Hunter-Intelligence-1.0.gguf'
part=dest.with_suffix('.partial'); digest=hashlib.sha256(); count=0
try:
    with urllib.request.urlopen(url,timeout=60) as response,part.open('wb') as out:
        assert response.url.startswith('https://')
        while block:=response.read(1024*1024):
            count+=len(block); assert count<=expected
            digest.update(block);out.write(block)
    assert count==expected and digest.hexdigest()==sha,'Model checksum mismatch'
    part.replace(dest)
finally:
    part.unlink(missing_ok=True)
print('Bundled verified existing model:',count,'bytes')
