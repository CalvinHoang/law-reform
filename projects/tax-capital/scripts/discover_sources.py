import urllib.request
import urllib.parse
import json

HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

# 1. Exact lookups for companion Acts
for name in [
    "Income Tax Assessment Act 1997",
    "Federal Financial Relations Act 2009",
    "Income Tax Rates Act 1986",
    "Taxation Administration Act 1953",
]:
    q = urllib.parse.quote(f"name eq '{name}'")
    d = get(f"https://api.prod.legislation.gov.au/v1/titles?$filter={q}&$top=5")
    for v in d.get("value", []):
        print("ACT:", v.get("id"), "|", v.get("name"), "| inForce=", v.get("isInForce"), "| hasUninc=", v.get("hasCommencedUnincorporatedAmendments"))

# 2. Check versions + document download endpoints for FFRA 2009 and ITAA 1997
for tid in ["C2009A00011", "C2004A05138"]:
    d = get(f"https://api.prod.legislation.gov.au/v1/titles/{tid}?$expand=versions")
    vs = d.get("versions", [])
    print(f"\n=== {tid} ({d.get('name')}): {len(vs)} versions ===")
    if vs:
        # Sort by start date descending
        vs_sorted = sorted(vs, key=lambda x: x.get("start") or "", reverse=True)
        latest = vs_sorted[0]
        print("Latest:", json.dumps(latest, indent=2))
        reg_id = latest.get("registerId")
        # Check /v1/titles/{tid}/versions/{reg_id} or /v1/documents
        for ep in [
            f"https://api.prod.legislation.gov.au/v1/titles/{tid}/versions/{reg_id}",
            f"https://api.prod.legislation.gov.au/v1/titles/{tid}/documents",
            f"https://api.prod.legislation.gov.au/v1/titles/{tid}/amendments?$top=5",
            f"https://api.prod.legislation.gov.au/v1/titles/{tid}?$expand=documents",
            f"https://api.prod.legislation.gov.au/v1/registeritems/{reg_id}",
        ]:
            try:
                res = get(ep)
                print("  OK:", ep, "->", str(res)[:350])
            except Exception as e:
                print("  ERR:", ep, "->", e)
