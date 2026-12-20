"""Live smoke test for the public research endpoints used by CompactAi."""
import json
import urllib.parse
import urllib.request

UA = {"User-Agent": "HunterSystem-CI/1.0 (https://github.com/Shivashish-del/Hunter-system-Android-)"}

def fetch(url):
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=15) as response:
        if response.status != 200 or not response.url.startswith("https://"):
            raise RuntimeError("Research endpoint did not return HTTPS 200")
        data = response.read(65537)
        if len(data) > 65536:
            raise RuntimeError("Research response exceeded the 64 KiB limit")
        return json.loads(data.decode("utf-8"))

query = urllib.parse.quote("software engineering education")
wiki_url = ("https://en.wikipedia.org/w/api.php?action=query&generator=search&gsrsearch="
            + query + "&gsrlimit=3&prop=extracts&exintro=1&explaintext=1&exchars=650&format=json&formatversion=2")
wiki = fetch(wiki_url)
pages = wiki.get("query", {}).get("pages", [])
sources = [p for p in pages if p.get("pageid") and p.get("extract", "").strip()]
if not sources:
    raise RuntimeError("Wikipedia live search returned no usable research excerpts")
for page in sources:
    if not str(page["pageid"]).isdigit() or not page["title"]:
        raise RuntimeError("Invalid Wikipedia source metadata")
    print("WIKIPEDIA", "https://en.wikipedia.org/?curid=" + str(page["pageid"]), page["title"][:120])

crossref_url = "https://api.crossref.org/works?query=" + query + "&rows=2&select=DOI,title,publisher,published"
crossref = fetch(crossref_url)
items = crossref.get("message", {}).get("items", [])
valid = [item for item in items if item.get("DOI") and item.get("title")]
if not valid:
    raise RuntimeError("Crossref live search returned no publication metadata")
for item in valid:
    print("CROSSREF_METADATA_ONLY", "https://doi.org/" + item["DOI"], item["title"][0][:120])

print("LIVE_RESEARCH_ENDPOINTS_OK; excerpts and metadata retrieved over HTTPS")
