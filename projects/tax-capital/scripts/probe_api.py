import urllib.request, re

HEADERS = {"User-Agent": "Mozilla/5.0"}

# Test GET (reading first 100 bytes) on ITAA 1997 volume URLs
for suffix in ["text/original/word", "text/original/word/1", "text/original/word/2", "text/original/word/3", "text/original/word/4", "text/original/word/12"]:
    u = f"https://www.legislation.gov.au/C2004A05138/2026-12-01/2026-12-01/{suffix}"
    try:
        req = urllib.request.Request(u, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=20) as r:
            ct = r.headers.get("Content-Type")
            disp = r.headers.get("Content-Disposition")
            cl = r.headers.get("Content-Length")
            magic = r.read(16)
            print("ITAA97 GET OK:", suffix, "| CT:", ct, "| len:", cl, "| disp:", disp, "| magic:", magic[:8])
    except Exception as e:
        print("ITAA97 GET ERR:", suffix, e)

# Check ABS Total Value of Dwellings latest release
try:
    req = urllib.request.Request("https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/total-value-dwellings/latest-release", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        html = r.read().decode("utf-8", errors="ignore")
    xlsx = sorted(set(re.findall(r'href="([^"]+\.xlsx)"', html)))
    print("ABS Dwellings xlsx:", xlsx[:5])
except Exception as e:
    print("ABS Dwellings ERR:", e)
