#!/usr/bin/env python3
"""slip-factor: turn each team's own delivery history into honest forecast dates.

Every team commits to dates. Most teams land late by a fairly steady amount.
slip-factor measures that amount per team from past commitments (how long work
really took compared with how long it was planned to take), then re-forecasts
open commitments with a P50 and a P80 date. A rolling backtest shows how much
closer those dates get to reality than the committed ones.

Standard library only. Input is CSV or JSON. Output is Markdown, CSV or HTML.

    python3 slip_factor.py HISTORY [--min-history 5] [--format md|csv|html]
                           [--out FILE] [--forecast-csv FILE]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import io
import json
import math
import statistics
import sys
from dataclasses import dataclass

__version__ = "1.0.0"


# --------------------------------------------------------------------------
# Data model
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Item:
    id: str
    team: str
    name: str
    committed_on: dt.date      # the day the date was promised
    committed_date: dt.date    # the date that was promised
    actual_date: dt.date | None = None

    @property
    def planned_days(self) -> int:
        return max(1, (self.committed_date - self.committed_on).days)

    @property
    def done(self) -> bool:
        return self.actual_date is not None

    @property
    def ratio(self) -> float:
        """Actual duration divided by planned duration (1.0 = on time)."""
        if self.actual_date is None:
            raise ValueError(f"{self.id} is not finished")
        return max(0.0, (self.actual_date - self.committed_on).days) / self.planned_days

    @property
    def slip_days(self) -> int:
        if self.actual_date is None:
            raise ValueError(f"{self.id} is not finished")
        return (self.actual_date - self.committed_date).days


@dataclass
class TeamFactor:
    team: str
    samples: int
    p50: float
    p80: float
    on_time_pct: float
    median_slip_days: float
    source: str = "team"      # team | portfolio (fallback when history is thin)


@dataclass
class Forecast:
    item: Item
    factor: TeamFactor
    p50_date: dt.date
    p80_date: dt.date

    @property
    def p50_gap(self) -> int:
        return (self.p50_date - self.item.committed_date).days

    @property
    def p80_gap(self) -> int:
        return (self.p80_date - self.item.committed_date).days


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

def parse_date(text: str) -> dt.date | None:
    text = (text or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date '{text}'. Use ISO format YYYY-MM-DD.")


def _rows(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        if path.lower().endswith(".json"):
            data = json.load(fh)
            if isinstance(data, dict):
                data = next(iter(data.values()))
            rows = data
        else:
            rows = list(csv.DictReader(fh))
    return [{(k or "").strip().lower(): ("" if v is None else str(v)).strip()
             for k, v in r.items()} for r in rows]


def _first(r: dict, *keys: str) -> str:
    for k in keys:
        if r.get(k):
            return r[k]
    return ""


def load_items(path: str) -> list[Item]:
    items = []
    for i, r in enumerate(_rows(path), start=2):
        try:
            committed_on = parse_date(_first(r, "committed_on", "baseline_set", "created"))
            committed_date = parse_date(_first(r, "committed_date", "baseline_date", "due", "target_date"))
            actual = parse_date(_first(r, "actual_date", "done", "resolved", "completed"))
        except ValueError as exc:
            raise ValueError(f"{path} row {i}: {exc}") from None
        if committed_on is None or committed_date is None:
            raise ValueError(f"{path} row {i}: committed_on and committed_date are required")
        if committed_date < committed_on:
            raise ValueError(f"{path} row {i}: committed_date is before committed_on")
        items.append(Item(
            id=_first(r, "id", "key") or f"row{i}",
            team=_first(r, "team", "workstream", "squad") or "(no team)",
            name=_first(r, "name", "summary", "title"),
            committed_on=committed_on, committed_date=committed_date, actual_date=actual))
    return items


# --------------------------------------------------------------------------
# Core logic
# --------------------------------------------------------------------------

def percentile(values: list[float], pct: float) -> float:
    """Linear-interpolated percentile, pct in 0..100."""
    if not values:
        raise ValueError("no values")
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * pct / 100.0
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _factor(team: str, done: list[Item], source: str) -> TeamFactor:
    ratios = [i.ratio for i in done]
    slips = [i.slip_days for i in done]
    return TeamFactor(
        team=team, samples=len(done),
        p50=round(percentile(ratios, 50), 3), p80=round(percentile(ratios, 80), 3),
        on_time_pct=round(100 * sum(s <= 0 for s in slips) / len(slips), 1),
        median_slip_days=float(statistics.median(slips)), source=source)


def team_factors(items: list[Item], min_history: int = 5) -> dict[str, TeamFactor]:
    """Slip factors per team from finished items. Teams with fewer than
    `min_history` finished items borrow the portfolio-wide factor."""
    done = [i for i in items if i.done]
    if not done:
        return {}
    portfolio = _factor("(portfolio)", done, "portfolio")
    out = {"(portfolio)": portfolio}
    for team in sorted({i.team for i in items}):
        mine = [i for i in done if i.team == team]
        if len(mine) >= min_history:
            out[team] = _factor(team, mine, "team")
        else:
            fb = _factor(team, done, "portfolio")
            fb.samples = len(mine)
            if mine:
                fb.on_time_pct = round(100 * sum(i.slip_days <= 0 for i in mine) / len(mine), 1)
                fb.median_slip_days = float(statistics.median(i.slip_days for i in mine))
            out[team] = fb
    return out


def project(item: Item, factor: float) -> dt.date:
    return item.committed_on + dt.timedelta(days=math.ceil(item.planned_days * factor - 1e-9))


def forecast(items: list[Item], factors: dict[str, TeamFactor]) -> list[Forecast]:
    out = []
    for i in items:
        if i.done:
            continue
        f = factors.get(i.team) or factors.get("(portfolio)")
        if f is None:
            continue
        out.append(Forecast(i, f, project(i, f.p50), project(i, f.p80)))
    out.sort(key=lambda fc: (-fc.p80_gap, fc.item.committed_date, fc.item.id))
    return out


def backtest(items: list[Item], min_history: int = 5, window_days: int = 7) -> dict:
    """Rolling-origin backtest. For every finished item, use only the team's
    items that had already finished on the day the commitment was made, as a
    planner would have had them. Compare the committed date with the P50 date."""
    done = sorted((i for i in items if i.done), key=lambda i: i.committed_on)
    raw_err, adj_err, hit80, hit_committed = [], [], [], []
    for item in done:
        history = [h for h in done if h.team == item.team and h.id != item.id
                   and h.actual_date < item.committed_on]
        if len(history) < min_history:
            continue
        ratios = [h.ratio for h in history]
        p50 = project(item, percentile(ratios, 50))
        p80 = project(item, percentile(ratios, 80))
        raw_err.append(abs((item.actual_date - item.committed_date).days))
        adj_err.append(abs((item.actual_date - p50).days))
        hit80.append(item.actual_date <= p80)
        hit_committed.append(item.actual_date <= item.committed_date)
    n = len(raw_err)
    if not n:
        return {"tested": 0}

    def pct(flags):
        return round(100 * sum(flags) / n, 1)

    return {
        "tested": n,
        "raw_mae": round(statistics.mean(raw_err), 1),
        "adj_mae": round(statistics.mean(adj_err), 1),
        "raw_within": pct([e <= window_days for e in raw_err]),
        "adj_within": pct([e <= window_days for e in adj_err]),
        "window_days": window_days,
        "on_time_committed": pct(hit_committed),
        "on_time_p80": pct(hit80),
        "error_cut_pct": round(100 * (1 - statistics.mean(adj_err) / statistics.mean(raw_err)), 1)
        if statistics.mean(raw_err) else 0.0,
    }


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def _team_rows(factors):
    return [f for k, f in sorted(factors.items(), key=lambda kv: -kv[1].p50) if k != "(portfolio)"]


def render_markdown(factors, forecasts, bt) -> str:
    lines = ["# slip-factor report", ""]
    if bt.get("tested"):
        lines += [
            "## Backtest (rolling, only data known at the time)",
            "",
            f"- Commitments tested: **{bt['tested']}**",
            f"- Average miss, committed dates: **{bt['raw_mae']} days**",
            f"- Average miss, slip-adjusted P50 dates: **{bt['adj_mae']} days** "
            f"({bt['error_cut_pct']}% smaller)",
            f"- Landed within {bt['window_days']} days of the date: "
            f"**{bt['raw_within']}%** committed vs **{bt['adj_within']}%** P50",
            f"- Finished on or before the date: **{bt['on_time_committed']}%** committed "
            f"vs **{bt['on_time_p80']}%** P80",
            ""]
    lines += ["## Slip factor by team", "",
              "A factor of 1.40 means work has taken 40% longer than planned. "
              "P80 means 4 in 5 past items finished within that factor.", "",
              "| Team | Finished items | P50 factor | P80 factor | On time | Median slip | Basis |",
              "|---|---|---|---|---|---|---|"]
    for f in _team_rows(factors):
        lines.append(f"| {f.team} | {f.samples} | {f.p50:.2f} | {f.p80:.2f} | {f.on_time_pct}% | "
                     f"{f.median_slip_days:+.0f}d | {f.source} |")
    lines += ["", "## Open commitments, re-forecast", "",
              "| ID | Team | Item | Committed | P50 date | P80 date | P80 gap |",
              "|---|---|---|---|---|---|---|"]
    for fc in forecasts:
        i = fc.item
        lines.append(f"| {i.id} | {i.team} | {i.name.replace('|', '/')} | {i.committed_date} | "
                     f"{fc.p50_date} | {fc.p80_date} | {fc.p80_gap:+d}d |")
    if not forecasts:
        lines.append("| - | - | No open commitments | - | - | - | - |")
    return "\n".join(lines) + "\n"


def render_csv(forecasts) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "team", "name", "committed_on", "committed_date", "p50_factor",
                "p80_factor", "p50_date", "p80_date", "p50_gap_days", "p80_gap_days",
                "factor_basis"])
    for fc in forecasts:
        i, f = fc.item, fc.factor
        w.writerow([i.id, i.team, i.name, i.committed_on, i.committed_date, f.p50, f.p80,
                    fc.p50_date, fc.p80_date, fc.p50_gap, fc.p80_gap, f.source])
    return buf.getvalue()


def render_html(factors, forecasts, bt) -> str:
    esc = html.escape
    cards = ""
    if bt.get("tested"):
        cards = (f"<div class='card'><b>{bt['raw_mae']}d &rarr; {bt['adj_mae']}d</b>"
                 f"<span>average miss, committed vs P50</span></div>"
                 f"<div class='card'><b>{bt['on_time_committed']}% &rarr; {bt['on_time_p80']}%</b>"
                 f"<span>finished by the date, committed vs P80</span></div>"
                 f"<div class='card'><b>{bt['tested']}</b><span>commitments backtested</span></div>")
    maxp = max([f.p80 for f in _team_rows(factors)] + [1.0])
    team_rows = "".join(
        f"<tr><td>{esc(f.team)}</td><td>{f.samples}</td><td>{f.p50:.2f}</td><td>{f.p80:.2f}</td>"
        f"<td>{f.on_time_pct}%</td><td><div class='bar'><span style='width:{100 * f.p50 / maxp:.0f}%'>"
        f"</span><i style='left:{100 / maxp:.0f}%'></i></div></td></tr>"
        for f in _team_rows(factors))
    fc_rows = "".join(
        f"<tr><td>{esc(fc.item.id)}</td><td>{esc(fc.item.team)}</td><td>{esc(fc.item.name)}</td>"
        f"<td>{fc.item.committed_date}</td><td>{fc.p50_date}</td><td>{fc.p80_date}</td>"
        f"<td style='color:{'#b42318' if fc.p80_gap > 14 else '#1d2939'}'>{fc.p80_gap:+d}d</td></tr>"
        for fc in forecasts)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>slip-factor report</title>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:2rem;color:#1d2939}}
.cards{{display:flex;gap:1rem;flex-wrap:wrap;margin:1rem 0 2rem}}
.card{{border:1px solid #d0d5dd;border-radius:8px;padding:1rem 1.25rem;min-width:11rem}}
.card b{{display:block;font-size:1.5rem}} .card span{{color:#475467;font-size:.85rem}}
table{{border-collapse:collapse;width:100%;font-size:.9rem;margin-bottom:2rem}}
th,td{{text-align:left;padding:.45rem .6rem;border-bottom:1px solid #eaecf0}}
th{{background:#f9fafb}}
.bar{{position:relative;background:#f2f4f7;height:10px;border-radius:5px;min-width:140px}}
.bar span{{position:absolute;left:0;top:0;bottom:0;background:#2e90fa;border-radius:5px}}
.bar i{{position:absolute;top:-3px;bottom:-3px;width:2px;background:#1d2939}}
</style></head><body>
<h1>slip-factor report</h1>
<div class="cards">{cards}</div>
<h2>Slip factor by team</h2>
<p style="color:#475467">Bar shows the P50 factor; the black tick marks 1.0 (on plan).</p>
<table><thead><tr><th>Team</th><th>Finished</th><th>P50</th><th>P80</th><th>On time</th><th></th></tr></thead>
<tbody>{team_rows}</tbody></table>
<h2>Open commitments, re-forecast</h2>
<table><thead><tr><th>ID</th><th>Team</th><th>Item</th><th>Committed</th><th>P50</th><th>P80</th><th>P80 gap</th></tr></thead>
<tbody>{fc_rows}</tbody></table>
<p style="color:#667085;font-size:.8rem">Generated by slip-factor {__version__}</p>
</body></html>
"""


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="slip_factor",
        description="Measure each team's historical slip and re-forecast open "
                    "commitments with P50/P80 dates.")
    p.add_argument("history", help="CSV/JSON: id,team,name,committed_on,committed_date,actual_date")
    p.add_argument("--min-history", type=int, default=5,
                   help="finished items a team needs before its own factor is used (default 5)")
    p.add_argument("--window", type=int, default=7,
                   help="days either side that count as 'close' in the backtest (default 7)")
    p.add_argument("--format", choices=["md", "csv", "html"], default="md")
    p.add_argument("--out", help="write the report here instead of stdout")
    p.add_argument("--forecast-csv", metavar="FILE", help="also write the open-item forecast as CSV")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = p.parse_args(argv)

    try:
        items = load_items(a.history)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    factors = team_factors(items, a.min_history)
    if not factors:
        print("error: no finished items with an actual_date, so there is no history to learn from",
              file=sys.stderr)
        return 1
    forecasts = forecast(items, factors)
    bt = backtest(items, a.min_history, a.window)

    if a.format == "md":
        text = render_markdown(factors, forecasts, bt)
    elif a.format == "csv":
        text = render_csv(forecasts)
    else:
        text = render_html(factors, forecasts, bt)

    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        print(f"wrote {a.out}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    if a.forecast_csv:
        with open(a.forecast_csv, "w", encoding="utf-8", newline="") as fh:
            fh.write(render_csv(forecasts))
        print(f"wrote {a.forecast_csv}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
