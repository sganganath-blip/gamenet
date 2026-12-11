"""Fetch per-country ISP user estimates from APNIC Labs (aspop) into isps.json."""
import json, subprocess, sys

CC = ["DE", "NL", "GB", "FR", "SE", "PL", "ES", "IT", "DK", "AT"]
out = {"source": "APNIC Labs user-population estimates per AS (stats.labs.apnic.net/aspop)", "countries": {}}
for cc in CC:
    raw = subprocess.run(["curl.exe", "-s", "--ssl-no-revoke", "-m", "60",
                          f"https://stats.labs.apnic.net/cgi-bin/aspop?c={cc}&f=j"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    j = json.loads(raw)
    rows = [{"asn": r["AS"], "name": r["Description"], "users": r["Users"], "pct": r["Percent of CC Pop"]}
            for r in j["Data"][:15]]
    out["countries"][cc] = rows
    out["date"] = j.get("Date")
    print(cc, len(rows), rows[0]["name"])
json.dump(out, open("isps.json", "w", encoding="utf-8"), ensure_ascii=False)
