import json, re, urllib.request

HEADERS = {"User-Agent": "Mozilla/5.0"}

# 1. Check ABS EEH page for table titles
req = urllib.request.Request(
    "https://www.abs.gov.au/statistics/labour/earnings-and-working-conditions/employee-earnings-and-hours-australia/may-2025",
    headers=HEADERS,
)
with urllib.request.urlopen(req, timeout=20) as r:
    html = r.read().decode("utf-8", errors="replace")

for m in re.finditer(r'(63060DO\d+_202505\.xlsx)', html):
    start = max(0, m.start() - 250)
    snippet = re.sub(r"<[^>]+>", " ", html[start:m.end()+50])
    snippet = re.sub(r"\s+", " ", snippet).strip()
    print(m.group(1), "->", snippet[-140:])

# 2. Check FRL _FutureSunsetDateSearch & Affect (capital A)
for url in [
    "https://api.prod.legislation.gov.au/v1/_FutureSunsetDateSearch?$count=true&$top=1",
    "https://api.prod.legislation.gov.au/v1/Affect?$filter=affectedTitleId%20eq%20'C2004A01224'&$top=5",
    "https://api.prod.legislation.gov.au/v1/Affect?$filter=affectedTitleId%20eq%20'C2009A00028'&$count=true&$top=5",
]:
    try:
        req = urllib.request.Request(url, headers={**HEADERS, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
        print("API OK:", url.split("?")[0], "count=", d.get("@odata.count"), "n=", len(d.get("value", [])))
    except Exception as e:
        print("API ERR:", url.split("?")[0], e)
