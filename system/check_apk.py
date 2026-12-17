import hashlib,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as apk:
    assert 'lib/arm64-v8a/libhunter_llama_jni.so' in apk.namelist()
    with apk.open('assets/Hunter-Intelligence-1.0.gguf') as model:
        digest=hashlib.sha256(); count=0
        while block:=model.read(1024*1024):digest.update(block);count+=len(block)
    assert count==241410624
    assert digest.hexdigest()=='3626e245220ca4a1c5911eb4010b3ecb7bdbf5bc53c79403c21355354d1e2dc6'
print('APK contains verified model and ARM64 native engine')
