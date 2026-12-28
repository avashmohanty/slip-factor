#!/usr/bin/env python3
"""Regenerate sample_data/history.csv (synthetic, fixed seed).

Six fictional teams, each with its own built-in optimism. Nothing here comes
from a real program. Run: python3 sample_data/generate_sample.py
"""
import csv
import datetime as dt
import os
import random

SEED = 2026
EXPORTED_ON = dt.date(2026, 12, 18)
TEAMS = {  # team: (typical actual/planned ratio, spread)
    "Payments API": (1.10, 0.12),
    "Mobile App": (1.35, 0.18),
    "Data Platform": (1.55, 0.20),
    "Vendor Integration": (1.80, 0.25),
    "Warehouse Systems": (1.25, 0.15),
    "Compliance Reporting": (1.45, 0.22),
}
WORK = ["API change", "Report", "Interface", "Migration step", "Feature", "Config release",
        "Data feed", "Screen", "Audit fix", "Batch job"]


def main():
    rng = random.Random(SEED)
    start = dt.date(2026, 1, 5)
    rows, n = [], 0
    for team, (bias, spread) in TEAMS.items():
        for k in range(34):
            n += 1
            planned = rng.randint(10, 60)
            ratio = max(0.7, rng.lognormvariate(0, spread) * bias)
            # finished work must have finished before the data was exported
            while True:
                committed_on = start + dt.timedelta(days=rng.randint(0, 300))
                actual = committed_on + dt.timedelta(days=round(planned * ratio))
                if actual <= EXPORTED_ON:
                    break
            open_item = k >= 30   # last 4 per team are still open
            if open_item:
                committed_on = dt.date(2026, 11, 2) + dt.timedelta(days=rng.randint(0, 50))
            rows.append({
                "id": f"WI-{n:03d}", "team": team,
                "name": f"{rng.choice(WORK)} {k + 1}",
                "committed_on": committed_on.isoformat(),
                "committed_date": (committed_on + dt.timedelta(days=planned)).isoformat(),
                "actual_date": "" if open_item else actual.isoformat(),
            })
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
