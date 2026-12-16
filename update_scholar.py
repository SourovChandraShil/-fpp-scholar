"""Fetch Dr. Maruf Ahmed's Google Scholar totals + publication list (via SerpApi)
and save them to scholar-data.json. Runs on GitHub Actions twice a day.
Only rewrites the file when something actually changed."""
import json, os, sys, datetime, urllib.parse, urllib.request

AUTHOR_ID = "TRiGmAEAAAAJ"          # from the Scholar profile URL (user=...)
OUT = "scholar-data.json"
KEY = os.environ.get("SERPAPI_KEY")
if not KEY:
    sys.exit("SERPAPI_KEY is missing (add it in GitHub: Settings > Secrets > Actions)")

q = urllib.parse.urlencode({
    "engine": "google_scholar_author", "author_id": AUTHOR_ID, "hl": "en",
    "sort": "pubdate", "num": "100", "api_key": KEY})
with urllib.request.urlopen("https://serpapi.com/search.json?" + q, timeout=90) as r:
    data = json.load(r)
if data.get("error"):
    sys.exit("SerpApi error: " + str(data["error"]))

def pick(name):
    for row in data.get("cited_by", {}).get("table", []):
        if name in row:
            return row[name].get("all")
    return None

citations, h_index, i10 = pick("citations"), pick("h_index"), pick("i10_index")
pubs = []
for a in data.get("articles", []):
    y = str(a.get("year") or "").strip()
    pubs.append({
        "title": a.get("title", "").strip(),
        "authors": a.get("authors", "").strip(),
        "journal": a.get("publication", "").strip(),
        "year": int(y) if y.isdigit() else None,
        "link": a.get("link", ""),
        "cited_by": (a.get("cited_by") or {}).get("value", 0) or 0,
    })

# Safety: never overwrite good data with an empty/failed result
if not pubs or citations is None:
    sys.exit("Empty result from SerpApi - keeping the old file")

new = {"citations": citations, "h_index": h_index, "i10_index": i10, "publications": pubs}
old = {}
if os.path.exists(OUT):
    with open(OUT, encoding="utf-8") as f:
        old = json.load(f)
if {k: old.get(k) for k in new} == new:
    print("No change"); sys.exit(0)

new["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(new, f, ensure_ascii=False, indent=1)
print("Updated:", citations, "citations,", len(pubs), "publications")
