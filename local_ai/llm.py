"""Config-driven local GGUF inference boundary."""
from __future__ import annotations
import json, os
from pathlib import Path
from typing import Callable, Iterator, Optional

_CONFIG = Path(__file__).with_name("model_config.json")
_MODEL_DIR = Path(os.environ.get("HUNTER_MODEL_DIR", Path.home() / ".hunter_system" / "models"))
_MODEL = None
_MODEL_KEY = None

def load_config() -> dict:
    with _CONFIG.open("r", encoding="utf-8") as handle: return json.load(handle)

def installed_models() -> list[dict]:
    config=load_config(); result=[]
    for key,item in config["models"].items():
        path=_MODEL_DIR/item["file_name"]
        result.append({"id":key,"name":item["display_name"],"installed":path.is_file(),"path":str(path)})
    return result

def select_model(model_id: str) -> None:
    global _MODEL_KEY,_MODEL
    if model_id not in load_config()["models"]: raise ValueError("Unknown model: "+model_id)
    _MODEL_KEY,_MODEL=model_id,None

def _load_model():
    global _MODEL,_MODEL_KEY
    config=load_config(); key=_MODEL_KEY or config["active_model"]; item=config["models"][key]
    path=_MODEL_DIR/item["file_name"]
    if not path.is_file(): raise FileNotFoundError(f"Local model is not installed: {path}")
    try: from llama_cpp import Llama
    except ImportError as exc: raise RuntimeError("llama-cpp-python is unavailable; Android needs the native llama.cpp bridge.") from exc
    _MODEL=Llama(model_path=str(path),n_ctx=int(item["context_size"]),chat_format=item["chat_template"],verbose=False)
    _MODEL_KEY=key
    return _MODEL,item

def _messages(prompt: str) -> list[dict]:
    return [{"role":"system","content":"You are Hunter System's practical planning assistant. Follow the requested output format exactly."},{"role":"user","content":prompt}]

def generate(prompt: str,max_tokens: Optional[int]=None,temperature: Optional[float]=None) -> str:
    model,item=_load_model()
    response=model.create_chat_completion(messages=_messages(prompt),max_tokens=int(max_tokens or item.get("max_tokens",700)),temperature=float(item.get("default_temperature",0.3) if temperature is None else temperature))
    return response["choices"][0]["message"].get("content","").strip()

def generate_stream(prompt: str,max_tokens: Optional[int]=None,temperature: Optional[float]=None,on_token: Optional[Callable[[str],None]]=None) -> Iterator[str]:
    model,item=_load_model()
    stream=model.create_chat_completion(messages=_messages(prompt),max_tokens=int(max_tokens or item.get("max_tokens",700)),temperature=float(item.get("default_temperature",0.3) if temperature is None else temperature),stream=True)
    for chunk in stream:
        token=chunk.get("choices",[{}])[0].get("delta",{}).get("content","")
        if token:
            if on_token: on_token(token)
            yield token
