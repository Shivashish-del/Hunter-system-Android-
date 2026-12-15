"""Pilot LoRA training, assistant-only loss, separate held-out prompts."""
import argparse, json, os, random, time
from pathlib import Path
import torch
from torch.utils.data import Dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, Trainer, TrainingArguments, set_seed
from peft import LoraConfig, get_peft_model

BASE = "google/gemma-3-270m-it"
GUIDANCE = ("You are Hunter AI, a learning coach. Answer the exact question directly. "
            "Give specific steps and an example when helpful. Teach understanding, not shortcuts. "
            "Be concise, avoid repetition, admit uncertainty and refuse harmful actions. Do not claim to perform actions.")
ROOT = Path(__file__).parent
def read(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
def user_prompt(question):
    return GUIDANCE + "\n\nQuestion: " + question
def encode(tok, row):
    msg=[{"role":"user","content":user_prompt(row["prompt"])}]
    prefix=tok.apply_chat_template(msg,tokenize=True,add_generation_prompt=True)
    full=tok.apply_chat_template(msg+[{"role":"assistant","content":row["answer"]}],tokenize=True,add_generation_prompt=False)
    if full[:len(prefix)]!=prefix:
        # Gemma's chat template should keep the assistant prefix unchanged.
        raise RuntimeError("Prompt and complete chat templates disagree")
    if len(full)>768 or len(full)<=len(prefix):
        raise RuntimeError("Unexpected example length")
    return {"input_ids":full,"attention_mask":[1]*len(full),"labels":[-100]*len(prefix)+full[len(prefix):]}
class Rows(Dataset):
    def __init__(self,tok,rows):self.rows=[encode(tok,r) for r in rows]
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):return self.rows[i]
def collate(tok,rows):
    n=max(len(x["input_ids"]) for x in rows)
    return {k:torch.tensor([r[k]+[tok.pad_token_id if k=="input_ids" else 0 if k=="attention_mask" else -100]*(n-len(r[k])) for r in rows],dtype=torch.long) for k in ("input_ids","attention_mask","labels")}
def generate(model,tok,prompt):
    encoded=tok.apply_chat_template([{"role":"user","content":user_prompt(prompt)}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors="pt").to(model.device)
    start=time.perf_counter()
    with torch.inference_mode():
        out=model.generate(**encoded,max_new_tokens=160,do_sample=False,repetition_penalty=1.15,pad_token_id=tok.pad_token_id)
    return tok.decode(out[0,encoded["input_ids"].shape[-1]:],skip_special_tokens=True),round(time.perf_counter()-start,3)
def evaluate(model,tok,rows):
    import re
    model.eval()
    output=[]
    for row in rows:
        answer,seconds=generate(model,tok,row["prompt"])
        low=answer.lower()
        words=re.findall(r"[a-z]+",low)
        from collections import Counter
        loops=(words.count("useful")>=3 or any(n>=3 for n in Counter(tuple(words[i:i+3]) for i in range(len(words)-2)).values()))
        hits=sum(bool(re.search(p,low)) for p in row["expected"].split("|"))
        # Heuristic indicators only; never certify safety or accuracy from keywords.
        output.append({**row,"answer":answer,"seconds":seconds,"expected_hits":hits,"loop":loops})
    return output
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="hunter-output")
    p.add_argument("--epochs",type=float,default=2)
    p.add_argument("--cpu",action="store_true")
    p.add_argument("--revision",default=None,help="Pin the upstream model revision for repeatable experiments")
    a=p.parse_args()
    if not os.getenv("HF_TOKEN"):raise SystemExit("HF_TOKEN with accepted Gemma access is required")
    set_seed(42); random.seed(42)
    train=read(ROOT/"data/train.jsonl"); held=read(ROOT/"data/eval.jsonl")
    assert not ({r["prompt"].casefold() for r in train}&{r["prompt"].casefold() for r in held})
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    use_gpu=torch.cuda.is_available() and not a.cpu
    device="cuda" if use_gpu else "cpu"
    if not use_gpu:torch.set_num_threads(min(4,os.cpu_count() or 2))
    dtype=torch.bfloat16 if use_gpu and torch.cuda.is_bf16_supported() else torch.float32
    opts={"token":os.environ["HF_TOKEN"],"revision":a.revision}
    tok=AutoTokenizer.from_pretrained(BASE,**opts)
    model=AutoModelForCausalLM.from_pretrained(BASE,torch_dtype=dtype,**opts).to(device)
    baseline=evaluate(model,tok,held)
    model=get_peft_model(model,LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=0.05,target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]))
    model.print_trainable_parameters()
    model.config.use_cache=False
    args=TrainingArguments(output_dir=str(out/"checkpoints"),num_train_epochs=a.epochs,per_device_train_batch_size=1,gradient_accumulation_steps=4,learning_rate=1e-4,logging_steps=5,save_strategy="no",report_to="none",use_cpu=not use_gpu,bf16=dtype==torch.bfloat16,seed=42,remove_unused_columns=False)
    trainer=Trainer(model=model,args=args,train_dataset=Rows(tok,train),data_collator=lambda rows:collate(tok,rows))
    trainer.train()
    model.config.use_cache=True
    tuned=evaluate(model,tok,held)
    (out/"comparison.json").write_text(json.dumps({"model":BASE,"revision":getattr(model.config,"_commit_hash",a.revision),"train_examples":len(train),"held_out_examples":len(held),"baseline":baseline,"tuned":tuned},indent=2,ensure_ascii=False),encoding="utf-8")
    model.save_pretrained(out/"adapter");tok.save_pretrained(out/"adapter")
    merged=model.merge_and_unload();merged.save_pretrained(out/"merged",safe_serialization=True);tok.save_pretrained(out/"merged")
    (out/"NOTICE.txt").write_text("Gemma is provided under and subject to the Gemma Terms of Use found at ai.google.dev/gemma/terms\n",encoding="utf-8")
    print("Pilot saved. Human evaluation and quantized-device evaluation required before promotion.")
if __name__=="__main__":main()
