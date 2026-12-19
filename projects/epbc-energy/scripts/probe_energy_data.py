import urllib.request
import json

HEADERS = {"User-Agent": "Mozilla/5.0"}

def probe(url, accept=None):
    h = dict(HEADERS)
    if accept:
        h["Accept"] = accept
    try:
        req = urllib.request.Request(url, headers=h)
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read(150000)
            print("OK:", r.status, "|", r.headers.get("Content-Type", "")[:45], "|", len(raw), "B |", url[:100])
            return raw
    except Exception as e:
        print("ERR:", url[:100], "->", e)
        return None

# 1. ABS SDMX API - CPI (Electricity) and National Accounts / Productivity
probe("https://data.api.abs.gov.au/rest/data/ABS,CPI/1.10001+20001+115486.10.50.Q?startPeriod=2019-Q1&format=csvfilewithlabels")
probe("https://data.api.abs.gov.au/rest/dataflow/ABS?detail=allstubs", accept="application/json")

# 2. Clean Energy Regulator (CER) / data.gov.au Power Stations & LGC registry
probe("https://data.gov.au/data/api/3/action/package_search?q=Australian+Energy+Statistics+OR+electricity+generation+OR+renewable+power+stations&rows=8")
