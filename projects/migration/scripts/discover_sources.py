import urllib.request
import urllib.parse
import json

def check_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            ct = r.headers.get("Content-Type")
            cl = r.headers.get("Content-Length")
            chunk = r.read(200)
            print("OK", r.status, ct, cl, url[:100])
            return chunk
    except Exception as e:
        print("ERR", e, url[:100])
        return None

# Test legislation.gov.au direct download patterns for C2026C00522 Vol 1
candidates = [
    "https://www.legislation.gov.au/C1958A00062/latest/downloads",
    "https://www.legislation.gov.au/C2026C00522/2026-11-27/2026-11-27/text/original/word/1",
    "https://www.legislation.gov.au/C1958A00062/2026-11-27/2026-11-27/text/original/word/1",
    "https://api.prod.legislation.gov.au/v1/Content?$filter=" + urllib.parse.quote("registerId eq 'C2026C00522'"),
    "https://api.prod.legislation.gov.au/v1/Documents/C2026C00522",
]
for u in candidates:
    check_url(u)

# Also list Migration Acts from 2024-2026 without collection eq 'Act' (use startswith(id,'C202'))
flt = "contains(name,'Migration') and startswith(id,'C202')"
url = "https://api.prod.legislation.gov.au/v1/Titles?$filter=" + urllib.parse.quote(flt) + "&$top=30&$orderby=id%20desc"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=20) as r:
    res = json.loads(r.read().decode())
print("\n=== Migration Acts C202* ===")
for v in res.get("value", []):
    print(f"  {v['id']} | {v['name']} | status={v['status']} | made={v['makingDate']}")
