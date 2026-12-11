"""Aggregate data/runs.jsonl (+ optional data/peering.json) into data.json for the page."""
import json, os, statistics as S, collections


def med(v):
    v = [x for x in v if x is not None]
    return round(S.median(v), 1) if v else None


def main():
    rows = []
    stamps = []
    for line in open("data/runs.jsonl", encoding="utf-8"):
        run = json.loads(line)
        stamps.append(run["t"])
        rows += run["rows"]
    peer = json.load(open("data/peering.json", encoding="utf-8")) if os.path.exists("data/peering.json") else {"asn": {}, "valve_ix": []}
    countries = {}
    for cc in sorted({r["cc"] for r in rows}):
        cr = [r for r in rows if r["cc"] == cc]
        relays = {}
        for name in sorted({r["relay"] for r in cr}):
            rr = [r for r in cr if r["relay"] == name]
            relays[name] = {"min": med([r["min"] for r in rr]), "avg": med([r["avg"] for r in rr]),
                            "jit": med([r["jit"] for r in rr]), "n": len(rr)}
        g = collections.defaultdict(list)
        for r in cr:
            g[(r["asn"], r["net"])].append(r)
        nets = []
        for (asn, net), rr in g.items():
            p = peer["asn"].get(str(asn), {})
            by = {}
            for name in {r["relay"] for r in rr}:
                by[name] = med([r["min"] for r in rr if r["relay"] == name])
            nets.append({"asn": asn, "net": net, "n": len(rr), "min": med([r["min"] for r in rr]),
                         "avg": med([r["avg"] for r in rr]), "jit": med([r["jit"] for r in rr]),
                         "loss": med([r["loss"] for r in rr]), "relay": by,
                         "type": p.get("type"), "ix": p.get("shared_with_valve", [])})
        nets.sort(key=lambda x: (x["min"] is None, x["min"]))
        countries[cc] = {"n": len(cr), "relays": relays, "nets": nets}
    json.dump({"generated": max(stamps), "runs": len(stamps), "source": "Globalping probes, ping to Valve SDR relays (IPv4)",
               "countries": countries, "valve_ix_count": len(peer["valve_ix"])},
              open("data.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("countries", len(countries), "rows", len(rows))


if __name__ == "__main__":
    main()
