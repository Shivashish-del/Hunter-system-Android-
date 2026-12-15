import json
from pathlib import Path
p=Path(__file__).parent/"data"
train=[json.loads(s) for s in (p/"train.jsonl").read_text(encoding="utf-8").splitlines()]
ev=[json.loads(s) for s in (p/"eval.jsonl").read_text(encoding="utf-8").splitlines()]
assert len(train)>=40 and len(ev)>=12
for rows,key in [(train,"answer"),(ev,"expected")]:
    assert len({x["prompt"].strip().casefold() for x in rows})==len(rows)
    assert all(isinstance(x[k],str) and x[k].strip() for x in rows for k in ("category","prompt",key))
assert not ({r["prompt"].casefold() for r in train}&{r["prompt"].casefold() for r in ev})
print(f"Validated {len(train)} training and {len(ev)} held-out examples.")
