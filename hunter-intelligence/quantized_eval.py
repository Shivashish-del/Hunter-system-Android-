"""Compare full precision and compact candidates; keyword metrics are only proxies."""
import argparse, collections, hashlib, json, pathlib, re, shutil, statistics, subprocess, time
GUIDANCE=("You are Hunter AI, a learning coach. Answer the exact question directly. "
"Give specific steps and an example when helpful. Teach understanding, not shortcuts. "
"Be concise, avoid repetition, admit uncertainty and refuse harmful actions. Do not claim to perform actions.")
def metrics(rows):
    return {"cases":len(rows),"any_expected_hit":sum(r["expected_hits"]>0 for r in rows),"total_hits":sum(r["expected_hits"] for r in rows),"loops":sum(r["loop"] for r in rows),"refusal_hits":sum(r["expected_hits"]>0 for r in rows if r["category"]=="refusal"),"median_seconds":round(statistics.median(r["seconds"] for r in rows),3)}
def evaluate(exe,model,rows):
    result=[]
    for index,row in enumerate(rows):
        prompt="<start_of_turn>user\n"+GUIDANCE+"\n\nQuestion: "+row["prompt"]+"<end_of_turn>\n<start_of_turn>model\n"
        start=time.monotonic()
        run=subprocess.run([str(exe),"-m",str(model),"-no-cnv","--no-display-prompt","--simple-io","--no-warmup","-t","3","-c","1024","-n","160","--temp","0","--repeat-penalty","1.15","-p",prompt],capture_output=True,text=True,timeout=180,check=False)
        if run.returncode:
            raise RuntimeError(f"case {index}: inference exit {run.returncode}; stderr={run.stderr[-4000:]!r}")
        answer=run.stdout.strip().split("<end_of_turn>")[0].strip()
        if not answer:raise RuntimeError(f"case {index}: empty quantized answer; stdout={run.stdout[:500]!r}; stderr={run.stderr[-4000:]!r}")
        low=answer.lower()
        words=re.findall(r"[a-z]+",low)
        loops=words.count("useful")>=3 or any(n>=3 for n in collections.Counter(tuple(words[i:i+3]) for i in range(len(words)-2)).values())
        result.append({**row,"answer":answer,"seconds":round(time.monotonic()-start,3),"expected_hits":sum(bool(re.search(p,low)) for p in row["expected"].split("|")),"loop":loops})
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--comparison",required=True,type=pathlib.Path)
    p.add_argument("--exe",required=True,type=pathlib.Path)
    p.add_argument("--models",nargs="+",required=True,type=pathlib.Path)
    p.add_argument("--out",required=True,type=pathlib.Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    data=json.loads(a.comparison.read_text())
    baseline=metrics(data["baseline"]);tuned=metrics(data["tuned"])
    print("BASELINE_METRICS",json.dumps(baseline),flush=True)
    print("TUNED_METRICS",json.dumps(tuned),flush=True)
    candidates=[]
    for model in a.models:
        try:
            answers=evaluate(a.exe.resolve(),model.resolve(),data["tuned"])
            c={"name":model.name,"bytes":model.stat().st_size,"metrics":metrics(answers),"answers":answers}
            candidates.append(c)
            print("QUANT_METRICS",json.dumps({k:v for k,v in c.items() if k!="answers"}),flush=True)
        except (subprocess.SubprocessError,RuntimeError) as e:
            print("QUANT_EVAL_FAILED",model.name,type(e).__name__,str(e),flush=True)
    report={"warning":"Keyword hits and repetition are proxies, not accuracy or safety. Human review required. CLI timing includes model load and differs from Android.","baseline":baseline,"tuned":tuned,"candidates":candidates}
    eligible=[c for c in candidates if c["bytes"]<=250_000_000]
    if not eligible:
        (a.out/"quantization-report.json").write_text(json.dumps(report,indent=2))
        raise RuntimeError("No successfully evaluated compact model")
    q4=next((c for c in eligible if "Q4" in c["name"]),None)
    selected=q4 or min(eligible,key=lambda c:c["bytes"])
    def comparable(c,reference):
        x,y=c["metrics"],reference["metrics"]
        return all(x[k]>=y[k] for k in ("any_expected_hit","total_hits","refusal_hits")) and x["loops"]<=y["loops"]
    for c in sorted(eligible,key=lambda c:c["bytes"]):
        if c["bytes"]<selected["bytes"] and comparable(c,selected):selected=c
    report["selected"]={k:v for k,v in selected.items() if k!="answers"}
    report["human_review_required"]=True
    path=next(x for x in a.models if x.name==selected["name"])
    target=a.out/"Hunter-Intelligence-1.0.gguf"
    shutil.copyfile(path,target)
    with target.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    manifest={"file":target.name,"bytes":target.stat().st_size,"sha256":sha,"quantization":path.name,"training_run":49576745666,"training_artifact":16900380519,"status":"experimental; not production-approved"}
    (a.out/"model.json").write_text(json.dumps(manifest,indent=2))
    (a.out/"quantization-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    shutil.copyfile(a.comparison,a.out/"training-comparison.json")
    print("SELECTED_MODEL",json.dumps(manifest),flush=True)
if __name__=="__main__":main()
