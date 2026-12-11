"""Build report.json from games_rtt.json plus ASN facts read on 2026-12-11."""
import json

DATE = "2026-12-11"
rtt = json.load(open("games_rtt.json", encoding="utf-8"))


def best(r, k):
    ps = [p for p in r["results"].get(k, {}).get("probes", []) if p.get("min") is not None]
    if not ps:
        return None
    p = min(ps, key=lambda x: x["min"])
    return {"min": round(p["min"], 1), "city": p["city"], "n": len(ps)}


# asn: (ixes, originated, rpki_valid, rpki_invalid, peers_observed, avg_path, valve_adjacent_in_ripestat)
FACTS = {
    3292: (22, 182, 123, 5, 244, 4.04, False),
    3320: (7, 983, 516, 2, 732, 4.21, True),
    3209: (5, 6366, 6245, 38, 127, 4.31, False),
    6805: (8, 37, 37, 0, 137, 3.82, False),
    8881: (7, 691, 572, 5, 493, 3.77, False),
    8899: (2, 21, 12, 2, 185, 3.68, False),
}
isps = []
for r in rtt["isps"]:
    f = FACTS[r["asn"]]
    isps.append({
        "asn": r["asn"], "name": r["name"], "cc": r["cc"],
        "fra": best(r, "valve-fra"), "sto": best(r, "valve-sto"),
        "ixes": f[0], "originated": f[1], "rpki_valid": f[2], "rpki_invalid": f[3],
        "peers": f[4], "avg_path": f[5], "valve_adjacent": f[6],
    })
isps.sort(key=lambda x: x["fra"]["min"] if x["fra"] else 1e9)

games = [
    (32590, "Valve", 87, 80, 80, 0, 7220),
    (6507, "Riot Games", 85, 37, 32, 0, 618),
    (57976, "Blizzard", 64, 186, 176, 0, 576),
    (40551, "Activision", None, 12, 9, 0, 8),
    (60229, "Demonware", None, 4, 4, 0, 2),
    (397645, "Epic Games", None, 2, 2, 0, 1),
]
keys = ["asn", "owner", "ixes", "originated", "rpki_valid", "rpki_invalid", "peers"]
out = {
    "date": DATE,
    "targets": {k: {"name": v["name"], "ip": v["ip"]} for k, v in rtt["targets"].items()},
    "isps": isps,
    "games": [dict(zip(keys, g)) for g in games],
    "tdc_valve_shared_ix": ["DE-CIX Frankfurt", "AMS-IX", "LINX LON1", "NL-ix", "1-IX EU", "Peering.cz",
                            "Netnod Stockholm BLUE", "Netnod Stockholm GREEN", "Equinix Ashburn"],
    "sources": {
        "rtt": "Globalping ICMP, 4 packets, up to 2 probes per ISP, one run, " + DATE,
        "facts": "bgp.he.net AS pages, " + DATE,
        "adjacency": "RIPEstat asn-neighbours for AS32590, " + DATE,
        "ix": "PeeringDB netixlan (self-reported), " + DATE,
    },
}
json.dump(out, open("report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(isps), "isps,", len(games), "game networks")
