import urllib.request
import urllib.parse
import json

HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

# 1. Inspect DCCEEW EPBC_Referrals MapServer/0 fields & count
base = "https://gis.environment.gov.au/gispubmap/rest/services/ogc_services/EPBC_Referrals/MapServer/0"
try:
    meta = get_json(f"{base}?f=json")
    print("=== EPBC_Referrals MapServer/0 Fields ===")
    print("Name:", meta.get("name"), "| maxRecordCount:", meta.get("maxRecordCount"))
    for f in meta.get("fields", []):
        print(" ", f.get("name"), f.get("type"))
    cnt = get_json(f"{base}/query?where=1%3D1&returnCountOnly=true&f=json")
    print("Total records:", cnt)
    samp = get_json(f"{base}/query?where=1%3D1&outFields=*&returnGeometry=false&resultRecordCount=3&f=json")
    print("Sample:", json.dumps(samp.get("features", [])[:2], indent=2)[:1500])
except Exception as e:
    print("DCCEEW GIS err:", e)
