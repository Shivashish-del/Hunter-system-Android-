"""Repair extra multimodal tokenizer tokens in the *conversion copy* only.
Never change trained tensors, the original artifact, or supported text token IDs."""
import json, pathlib, sys
from transformers import AutoTokenizer
from safetensors import safe_open
root=pathlib.Path(sys.argv[1])
cfg=json.loads((root/"config.json").read_text())
size=cfg.get("vocab_size",cfg.get("text_config",{}).get("vocab_size"))
assert isinstance(size,int) and size>0
embeddings=[]
for p in root.glob("*.safetensors"):
    with safe_open(str(p),framework="pt",device="cpu") as f:
        for key in f.keys():
            if key.endswith("embed_tokens.weight"):embeddings.append(f.get_slice(key).get_shape()[0])
assert embeddings and all(n==size for n in embeddings), (size,embeddings)
old=AutoTokenizer.from_pretrained(root,local_files_only=True)
old_vocab=old.get_vocab()
extra={s:i for s,i in old_vocab.items() if i>=size}
print("Configured vocabulary:",size,"extra tokens:",extra,flush=True)
if not extra:sys.exit(0)
# The 270M model is text-only. Reject unexpected extra tokens rather than
# silently dropping ordinary text, BOS/EOS, or the trained chat delimiters.
assert all(i in old.all_special_ids or i in old.added_tokens_decoder and old.added_tokens_decoder[i].special for i in extra.values()),extra
assert all(any(k in s.lower() for k in ("image","vision","video","audio")) for s in extra),extra
assert not set(extra.values()) & {old.bos_token_id,old.eos_token_id,old.pad_token_id,old.unk_token_id}
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2))
def refers_extra(v):
    if isinstance(v,str):return v in extra
    if isinstance(v,dict):return v.get("content") in extra
    return False
p=root/"tokenizer.json"
j=read(p)
assert max(j["model"]["vocab"].values())<size,"Base vocabulary outside embeddings"
j["added_tokens"]=[t for t in j.get("added_tokens",[]) if t["id"]<size]
write(p,j)
p=root/"tokenizer_config.json";j=read(p)
for k,v in list(j.items()):
    if refers_extra(v):del j[k]
    elif k=="added_tokens_decoder":
        j[k]={i:t for i,t in v.items() if int(i)<size}
    elif k in ("model_specific_special_tokens","extra_special_tokens","additional_special_tokens"):
        if isinstance(v,dict):j[k]={a:b for a,b in v.items() if not refers_extra(b)}
        elif isinstance(v,list):j[k]=[a for a in v if not refers_extra(a)]
write(p,j)
p=root/"special_tokens_map.json"
if p.exists():
    j=read(p)
    for k,v in list(j.items()):
        if refers_extra(v):del j[k]
        elif isinstance(v,list):j[k]=[a for a in v if not refers_extra(a)]
    write(p,j)
p=root/"added_tokens.json"
if p.exists():write(p,{s:i for s,i in read(p).items() if i<size})
new=AutoTokenizer.from_pretrained(root,local_files_only=True)
assert max(new.get_vocab().values())<size,"Out-of-range tokens remain"
assert new.get_vocab()=={s:i for s,i in old_vocab.items() if i<size},"Text vocabulary changed"
prompts=["Hello, how are you?","<start_of_turn>user\nLearn physics.<end_of_turn>\n<start_of_turn>model\n","2 + 2 = 4","नमस्ते","What is active recall?"]
data=pathlib.Path(__file__).parent/"data"
for p in data.glob("*.jsonl"):
    for line in p.read_text().splitlines():
        row=json.loads(line);prompts.append(row["prompt"])
        if "answer" in row:prompts.append(row["answer"])
for s in prompts:
    assert old.encode(s,add_special_tokens=False)==new.encode(s,add_special_tokens=False),"Text encoding changed"
print("Verified identical in-range vocabulary and text tokenization on",len(prompts),"examples.",flush=True)
