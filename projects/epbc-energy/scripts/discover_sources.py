import urllib.request
import json

HEADERS = {"User-Agent": "Mozilla/5.0"}

for url in [
    "https://www.legislation.gov.au/C2025A00068/2025-12-01/2025-12-01/text/original/word",
    "https://www.legislation.gov.au/C2004A00485/2026-08-24/2026-08-24/text/original/word",
    "https://www.legislation.gov.au/C2004A00485/2026-08-24/2026-08-24/text/original/word/1",
    "https://www.legislation.gov.au/C2004A00485/2026-08-24/2026-08-24/text/original/epub",
]:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read()
            ct = r.headers.get("Content-Type")
            print("OK:", url, "| CT:", ct, "| len:", len(raw))
            if "json" in (ct or ""):
                j = json.loads(raw.decode("utf-8"))
                print("  keys:", list(j.keys()), "bytes_len:", len(j.get("bytes") or ""), "fileName:", j.get("fileName"))
            else:
                print("  magic:", raw[:10])
    except Exception as e:
        print("FAIL:", url, "|", e)
