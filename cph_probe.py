import json, time, urllib.request, collections

API = "https://api.globalping.io/v1/measurements"
TARGET = "155.133.226.68"  # Valve relay Frankfurt
UA = {"Content-Type": "application/json", "User-Agent": "gamenet"}


def post(body):
    req = urllib.request.Request(API, json.dumps(body).encode(), UA)
    return json.load(urllib.request.urlopen(req, timeout=30))["id"]


def get(mid):
    for _ in range(30):
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"{API}/{mid}", headers=UA), timeout=30))
        if r["status"] != "in-progress":
            return r
        time.sleep(2)
    return r


loc = [{"country": "DK", "city": "Copenhagen", "limit": 50}]
ping = get(post({"type": "ping", "target": TARGET, "locations": loc, "measurementOptions": {"packets": 4}}))
best = {}
for r in ping["results"]:
    p = r["probe"]
    s = r["result"].get("stats") or {}
    if not s.get("min"):
        continue
    a = p["asn"]
    if a not in best or s["min"] < best[a]["min"]:
        best[a] = {"asn": a, "net": p["network"], "city": p["city"], "min": s["min"], "avg": s["avg"], "loss": s["loss"], "n": 0}
cnt = collections.Counter(r["probe"]["asn"] for r in ping["results"])
for a in best:
    best[a]["n"] = cnt[a]
out = {"date": time.strftime("%Y-%m-%d"), "target": TARGET, "ping": sorted(best.values(), key=lambda x: x["min"]), "trace": {}}
for a in best:
    try:
        t = get(post({"type": "traceroute", "target": TARGET, "locations": [{"country": "DK", "city": "Copenhagen", "asn": a, "limit": 1}]}))
        res = t["results"][0]["result"]
        out["trace"][a] = [{"ip": h["resolvedAddress"], "host": h["resolvedHostname"], "rtt": [x["rtt"] for x in h["timings"]]} for h in res["hops"]]
    except Exception as e:
        out["trace"][a] = str(e)
json.dump(out, open("cph_probe.json", "w", encoding="utf-8"), indent=1)
for x in out["ping"]:
    print(x["asn"], x["net"], x["city"], "min", x["min"], "avg", x["avg"], "loss", x["loss"], "probes", x["n"], "hops", len(out["trace"][x["asn"]]) if isinstance(out["trace"][x["asn"]], list) else out["trace"][x["asn"]])
