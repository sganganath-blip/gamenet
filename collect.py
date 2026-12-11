"""Collect ping results from Globalping probes (free, no key) to Valve relays in Europe.
Appends one run to data/runs.jsonl. Budget: Globalping free limit is 250 probe-pings/hour/IP."""
import json, time, urllib.request, datetime, os

API = "https://api.globalping.io/v1/measurements"
RELAYS = {"ams": "155.133.248.36", "fra": "155.133.226.68", "lhr": "162.254.196.66", "sto": "162.254.198.41"}
COUNTRIES = ["DE", "NL", "GB", "FR", "SE", "PL", "ES", "IT", "DK", "AT"]
PROBES = 6
PACKETS = 6


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "gamenet/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    os.makedirs("data", exist_ok=True)
    jobs = []
    for cc in COUNTRIES:
        for name, ip in RELAYS.items():
            body = {"type": "ping", "target": ip, "locations": [{"country": cc, "limit": PROBES}],
                    "measurementOptions": {"packets": PACKETS}}
            try:
                jobs.append((cc, name, ip, call(API, body)["id"]))
            except Exception as e:
                print("create failed", cc, name, e)
                time.sleep(5)
            time.sleep(0.5)
    out = []
    for cc, name, ip, mid in jobs:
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
            jit = None
            if len(rtts) > 1:
                d = [abs(rtts[i + 1] - rtts[i]) for i in range(len(rtts) - 1)]
                jit = sum(d) / len(d)
            out.append({"cc": cc, "relay": name, "asn": p.get("asn"), "net": p.get("network"),
                        "city": p.get("city"), "min": st.get("min"), "avg": st.get("avg"),
                        "max": st.get("max"), "loss": st.get("loss"), "jit": jit})
    run = {"t": datetime.datetime.utcnow().isoformat() + "Z", "rows": out}
    with open("data/runs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(run) + "\n")
    print("rows", len(out), "jobs", len(jobs))


if __name__ == "__main__":
    main()
