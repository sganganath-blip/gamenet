"""Fetch PeeringDB facts for every probe network seen in data/runs.jsonl plus Valve (AS32590).
Writes data/peering.json: per ASN type, IX list, and IXs shared with Valve."""
import json, time, urllib.request, urllib.error

VALVE = 32590


def get(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "gamenet/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["data"]
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(20)
                continue
            if e.code == 404:
                return []
            raise
    return []


def main():
    asns = set()
    for line in open("data/runs.jsonl", encoding="utf-8"):
        for r in json.loads(line)["rows"]:
            if r["asn"]:
                asns.add(r["asn"])
    asns.discard(VALVE)
    valve_ix = {x["ix_id"]: x["name"] for x in get(f"https://www.peeringdb.com/api/netixlan?asn={VALVE}")}
    out = {"valve_ix": sorted(set(valve_ix.values())), "asn": {}}
    for a in sorted(asns):
        net = get(f"https://www.peeringdb.com/api/net?asn={a}")
        time.sleep(3)
        ixs = get(f"https://www.peeringdb.com/api/netixlan?asn={a}")
        time.sleep(3)
        mine = {x["ix_id"]: x["name"] for x in ixs}
        out["asn"][str(a)] = {
            "type": net[0].get("info_type") if net else None,
            "policy": net[0].get("policy_general") if net else None,
            "ix": sorted(set(mine.values())),
            "shared_with_valve": sorted({mine[i] for i in mine if i in valve_ix}),
        }
        print(a, out["asn"][str(a)]["type"], len(mine))
    json.dump(out, open("data/peering.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
