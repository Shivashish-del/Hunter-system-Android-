"""Roadmap prompt, JSON recovery, validation, and search orchestration."""
from __future__ import annotations
import json
from typing import Callable,Optional
from . import llm
from .search import search_web

def build_prompt(goal: str,snippets: list[dict],strict: bool=False) -> str:
    sources="\n\n".join(f"Source {i+1}: {s.get('title','')}\nURL: {s.get('url','')}\nText: {s.get('text','')[:1200]}" for i,s in enumerate(snippets)) or "No web results were available. Use general knowledge only and do not invent sources."
    prefix="Return ONLY one valid JSON object. No markdown fences, comments, or trailing commas. " if strict else ""
    return f"""{prefix}Create a realistic, actionable Hunter System roadmap for this goal: {goal}
Use source material when present. Do not claim unsupported facts. Output only JSON:
{{"goal":"string","summary":"one or two sentences","phases":[{{"title":"string","duration":"string","steps":["3 to 6 short actionable steps"],"quest":"one concrete daily or weekly task"}}],"sources":["URLs actually used"]}}
Requirements: 3 to 6 phases; each phase has 3 to 6 steps; each phase has one measurable daily or weekly quest. Sequence prerequisites. Sources must contain only supplied URLs that informed the plan.
SOURCE MATERIAL:
{sources}"""

def _extract_json(raw: str):
    start,end=raw.find("{"),raw.rfind("}")
    if start<0 or end<start: raise ValueError("No JSON object found")
    return json.loads(raw[start:end+1])

def validate_roadmap(data: dict,goal: str) -> dict:
    if not isinstance(data,dict): raise ValueError("Roadmap must be a JSON object")
    if not isinstance(data.get("goal"),str): data["goal"]=goal
    if not isinstance(data.get("summary"),str): raise ValueError("summary must be a string")
    phases=data.get("phases")
    if not isinstance(phases,list) or not 3<=len(phases)<=6: raise ValueError("phases must contain 3 to 6 items")
    for phase in phases:
        if not isinstance(phase,dict) or not all(isinstance(phase.get(k),str) for k in ("title","duration","quest")): raise ValueError("Each phase needs title, duration, and quest strings")
        steps=phase.get("steps")
        if not isinstance(steps,list) or not 3<=len(steps)<=6 or not all(isinstance(x,str) for x in steps): raise ValueError("Each phase needs 3 to 6 string steps")
    if not isinstance(data.get("sources"),list) or not all(isinstance(x,str) for x in data["sources"]): raise ValueError("sources must be a list of URLs")
    return data

def generate_roadmap(goal: str,search_fn: Callable=search_web,generate_fn: Callable=llm.generate,on_token: Optional[Callable[[str],None]]=None) -> dict:
    if not goal or not goal.strip(): raise ValueError("Enter a goal first")
    snippets=search_fn(goal.strip()); prompt=build_prompt(goal.strip(),snippets)
    if on_token is None: raw=generate_fn(prompt,max_tokens=700,temperature=0.3)
    else: raw="".join(llm.generate_stream(prompt,max_tokens=700,temperature=0.3,on_token=on_token))
    try: return validate_roadmap(_extract_json(raw),goal.strip()) | {"web_results_used":bool(snippets),"raw_text":raw}
    except Exception:
        retry=build_prompt(goal.strip(),snippets,strict=True)+"\nThe previous response was invalid. Correct it and obey every schema count and type."
        try:
            retry_raw=generate_fn(retry,max_tokens=700,temperature=0.1)
            return validate_roadmap(_extract_json(retry_raw),goal.strip()) | {"web_results_used":bool(snippets),"raw_text":retry_raw}
        except Exception:
            return {"goal":goal.strip(),"summary":"The model response could not be parsed as roadmap JSON.","phases":[],"sources":[],"web_results_used":bool(snippets),"raw_text":raw}
