"""Keyless DuckDuckGo HTML search with bounded best-effort extraction."""
from __future__ import annotations
from html.parser import HTMLParser
from urllib.parse import quote_plus,urlparse
from urllib.request import Request,urlopen

TIMEOUT=8
UA="Mozilla/5.0 (compatible; HunterSystemRoadmap/1.0)"

def _fetch(url: str) -> str:
    req=Request(url,headers={"User-Agent":UA})
    with urlopen(req,timeout=TIMEOUT) as response:
        raw=response.read(1_000_000); charset=response.headers.get_content_charset() or "utf-8"
    return raw.decode(charset,errors="replace")

class _Text(HTMLParser):
    blocked={"script","style","noscript","svg","nav","footer","header","form"}
    def __init__(self): super().__init__(); self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in self.blocked: self.skip+=1
        elif tag in {"p","br","h1","h2","h3","li","article","main"} and not self.skip: self.parts.append(" ")
    def handle_endtag(self,tag):
        if tag in self.blocked and self.skip: self.skip-=1
    def handle_data(self,data):
        if not self.skip and data.strip(): self.parts.append(data.strip())

def _search_ddg(query: str) -> list[dict]:
    html=_fetch("https://html.duckduckgo.com/html/?q="+quote_plus(query))
    class Parser(HTMLParser):
        def __init__(self): super().__init__(); self.items=[]; self.href=None; self.title=[]; self.active=False
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if tag=="a" and "result__a" in a.get("class",""):
                self.href=a.get("href"); self.title=[]; self.active=True
        def handle_endtag(self,tag):
            if tag=="a" and self.active:
                if self.href: self.items.append({"title":"".join(self.title).strip(),"url":self.href,"snippet":""})
                self.active=False
        def handle_data(self,data):
            if self.active: self.title.append(data)
    p=Parser(); p.feed(html); return p.items[:3]

def _extract(url: str,fallback: str) -> str:
    try:
        p=_Text(); p.feed(_fetch(url)); value=" ".join(" ".join(p.parts).split())
        return (value or fallback)[:2400]
    except Exception: return fallback[:1200]

def search_web(query: str,limit: int=3) -> list[dict]:
    """Return title/url/text snippets; network failures always return an empty list."""
    if not query or not query.strip(): return []
    engines=[_search_ddg]
    for engine in engines:
        try:
            items=engine(query.strip()); out=[]
            for item in items[:max(1,min(limit,3))]:
                url=item.get("url","")
                if urlparse(url).scheme not in {"http","https"}: continue
                out.append({"title":item.get("title",""),"url":url,"text":_extract(url,item.get("snippet",""))})
            if out: return out
        except Exception: continue
    return []
