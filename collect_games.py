"""Ping verified game-network targets from ISP probes (Globalping). Writes games_rtt.json."""
import json, subprocess, time, datetime, sys

TARGETS = {
    "valve-fra": ("Valve relay Frankfurt", "155.133.226.68"),
    "valve-sto": ("Valve relay Stockholm", "162.254.198.41"),
}
ISPS = [
    (3292, "TDC / Nuuday", "DK"),
    (3320, "Deutsche Telekom", "DE"),
    (3209, "Vodafone", "DE"),
    (6805, "Telefonica Germany", "DE"),
    (8881, "1&1 Versatel", "DE"),
    (8899, "Deutsche Glasfaser", "DE"),
]
LIMIT = 2


def curl(args):
    r = subprocess.run(["curl.exe", "-s", "-m", "40", "--ssl-no-revoke"] + args,
                       capture_output=True, text=True, encoding="utf-8")
    return r.stdout


def measure(asn, target):
    body = json.dumps({"type": "ping", "target": target,
                       "locations": [{"asn": asn, "limit": LIMIT}],
                       "measurementOptions": {"packets": 4}})
    with open("_body.json", "w", encoding="utf-8") as f:
        f.write(body)
    r = json.loads(curl(["-X", "POST", "-H", "Content-Type: application/json",
                         "--data-binary", "@_body.json",
                         "https://api.globalping.io/v1/measurements"]) or "{}")
    mid = r.get("id")
    if not mid:
        return {"error": str(r.get("error", {}).get("message", "no id"))}
    for _ in range(12):
        time.sleep(4)
        m = json.loads(curl(["https://api.globalping.io/v1/measurements/" + mid]) or "{}")
        if m.get("status") == "finished":
            out = []
            for x in m["results"]:
                st = x["result"].get("stats", {})
                out.append({"city": x["probe"].get("city"), "network": x["probe"].get("network"),
                            "min": st.get("min"), "avg": st.get("avg"), "loss": st.get("loss")})
            return {"id": mid, "probes": out}
    return {"id": mid, "error": "timeout"}


def main():
    res = {"date": datetime.date.today().isoformat(), "source": "Globalping, ICMP ping, 4 packets",
           "targets": {k: {"name": v[0], "ip": v[1]} for k, v in TARGETS.items()}, "isps": []}
    for asn, name, cc in ISPS:
        row = {"asn": asn, "name": name, "cc": cc, "results": {}}
        for k, (_, ip) in TARGETS.items():
            row["results"][k] = measure(asn, ip)
            print(asn, k, json.dumps(row["results"][k])[:200], flush=True)
        res["isps"].append(row)
    with open("games_rtt.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)


main()
