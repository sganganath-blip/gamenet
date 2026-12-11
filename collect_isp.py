"""Ping one Valve relay from probes inside each consumer ISP (APNIC top-10 per country, by ASN).
Appends a run to data/runs.jsonl. Budget: 2 probes x 100 ASNs = 200 of Globalping's 250/hour."""
import json, time, urllib.request, datetime
from collect import call, API, RELAYS

RELAY_FOR = {"DE": "fra", "NL": "ams", "GB": "lhr", "FR": "fra", "SE": "sto", "PL": "fra",
             "ES": "fra", "IT": "fra", "DK": "ams", "AT": "fra"}
TOP, PROBES = 10, 2

isps = json.load(open("isps.json", encoding="utf-8"))["countries"]
jobs = []
for cc, rows in isps.items():
    rl = RELAY_FOR[cc]
    for r in rows[:TOP]:
        body = {"type": "ping", "target": RELAYS[rl], "locations": [{"asn": r["asn"], "limit": PROBES}],
                "measurementOptions": {"packets": 6}}
        try:
            jobs.append((cc, rl, call(API, body)["id"]))
        except Exception as e:
            print("fail", cc, r["asn"], e)
            time.sleep(3)
        time.sleep(0.4)
out = []
for cc, rl, mid in jobs:
    for _ in range(30):
        m = call(f"{API}/{mid}")
        if m["status"] != "in-progress":
            break
        time.sleep(2)
    for r in m.get("results", []):
        p, res = r["probe"], r["result"]
        if res.get("status") != "finished":
            continue
        st = res["stats"]
        rtts = [t["rtt"] for t in res.get("timings", []) if t.get("rtt") is not None]
        d = [abs(rtts[i + 1] - rtts[i]) for i in range(len(rtts) - 1)]
        out.append({"cc": cc, "relay": rl, "asn": p.get("asn"), "net": p.get("network"), "city": p.get("city"),
                    "min": st.get("min"), "avg": st.get("avg"), "max": st.get("max"), "loss": st.get("loss"),
                    "jit": sum(d) / len(d) if d else None, "pcc": p.get("country")})
with open("data/runs.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"t": datetime.datetime.utcnow().isoformat() + "Z", "rows": out}) + "\n")
print("jobs", len(jobs), "rows", len(out))
