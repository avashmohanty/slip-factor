# slip-factor

![Dark banner reading "Every team is late by about the same amount." Beside it, five horizontal bars, one per fictional team, each running past a white committed-date line by a different amount, labelled from ×1.96 for Vendor Integration down to ×1.10 for Payments API. Chips read "Forecast miss 15.7 → 7.7 days" and "On time by P80 77%", with github.com/avashmohanty/slip-factor at the bottom right.](docs/slip-factor-thumbnail.png)

Learn how late each team really runs from its own history. Then re-forecast
its open commitments with dates you can defend: a P50 (coin flip) and a P80
(4 times in 5).

Python 3 standard library only. CSV or JSON in, Markdown, CSV or HTML out.

## Problem

Every program has a team that says "two weeks" and means five. Usually more
than one.

That isn't a character flaw. People plan for the work and forget the waiting,
the review loops, the environment that's down on Tuesday. What's interesting
is that the gap is fairly steady for a given team. One team runs about 10%
over. Another runs about 90% over, quarter after quarter.

Most programs never measure it. The committed date goes straight into the
roadmap, the roadmap goes to the steering committee, and the miss turns up
later as a surprise. Each time, it gets explained as bad luck.

The data to fix this is already sitting in your tracker: when a date was
promised, what date was promised, and when the work actually finished. It's
just never added up.

## Approach

For every finished item, slip-factor works out one number:

```
slip ratio = actual duration / planned duration
           = (actual_date - committed_on) / (committed_date - committed_on)
```

A ratio of 1.0 is on time. 1.5 means it took half as long again as planned.

Then it:

1. **Builds a factor per team.** The median ratio is the P50 factor. The 80th
   percentile is the P80 factor. Teams with too little history (under 5 finished
   items by default) borrow the portfolio-wide factor, and the report says so.
2. **Re-forecasts open commitments.** Each one keeps its own start and plan
   but gets stretched by its team's factor, giving a P50 and a P80 date and the
   gap from the committed date. The biggest gaps come first.
3. **Backtests itself honestly.** For every finished item, it rebuilds the
   factor using only the items that team had *already finished* on the day the
   date was promised, which is all a planner could have known. Then it compares
   the committed date and the P50 date against what really happened.

No machine learning, no tuning. Ratios work across short tasks and long
epics, so you can mix them in one file.

## Measured result

The sample history has 204 work items across six fictional teams, each with its
own built-in optimism. 180 are finished and 24 are still open. It's synthetic
and generated with a fixed seed (`sample_data/generate_sample.py`), so anyone
can reproduce it.

```bash
python3 slip_factor.py sample_data/history.csv
```

Result, from the rolling backtest over 112 commitments that had enough history
behind them:

- **Average forecast miss cut from 15.7 days to 7.7 days** (51% smaller) by
  using the slip-adjusted P50 date instead of the committed date.
- **Landed within a week of the date: 39% (committed) vs 70% (P50).**
- **Finished on or before the date: 5% (committed) vs 77% (P80).** The P80 is
  meant to be hit about 80% of the time, and it nearly is.

The team table makes the pattern obvious:

| Team | P50 factor | P80 factor | On time |
|---|---|---|---|
| Vendor Integration | 1.96 | 2.06 | 0% |
| Data Platform | 1.59 | 1.95 | 0% |
| Compliance Reporting | 1.43 | 1.69 | 0% |
| Mobile App | 1.39 | 1.61 | 3% |
| Warehouse Systems | 1.27 | 1.39 | 13% |
| Payments API | 1.10 | 1.23 | 13% |

And for the open work, the top line says it plainly: a Vendor Integration item
committed for 28 Jan has a P80 date of 31 Mar, 62 days later. That's the
conversation to have now rather than in March.

Full report: [docs/examples/report.md](docs/examples/report.md) and an
[HTML version](docs/examples/report.html). The test suite locks these numbers
in.

## Quick start

```bash
git clone https://github.com/avashmohanty/slip-factor.git
cd slip-factor

# Markdown report to the screen
python3 slip_factor.py sample_data/history.csv

# Shareable HTML report, plus the open-item forecast as CSV for your roadmap
python3 slip_factor.py sample_data/history.csv --format html --out report.html \
  --forecast-csv forecast.csv

# Run the tests
python3 -m unittest discover -s tests -v
```

Useful options:

| option | what it does |
|---|---|
| `--min-history N` | finished items a team needs before its own factor is used (default 5) |
| `--window N` | days either side that count as "close" in the backtest (default 7) |
| `--format md\|csv\|html` | report format (CSV gives the open-item forecast) |

### Input file

One row per commitment (`id,team,name,committed_on,committed_date,actual_date`).
Leave `actual_date` blank for open work.

```csv
id,team,name,committed_on,committed_date,actual_date
WI-001,Payments API,Report 1,2026-03-06,2026-04-05,2026-04-08
WI-031,Payments API,Interface 31,2026-12-28,2026-12-30,
```

Most tools can produce this:

- **Jira / Azure DevOps:** created date (or the date the due date was set),
  due date or target date, resolved date. Headers such as `key`, `squad`,
  `summary`, `due`, `resolved` and `baseline_set` are accepted as-is.
- **MS Project / Smartsheet:** baseline set date, baseline finish, actual finish.
- **Excel:** any sheet with those three dates per row, saved as CSV.

JSON works too: a list of objects with the same keys.

### Things to watch

- Use the *first* committed date, not the latest re-baselined one. Otherwise
  every slip is hidden by the re-plan and the factor drifts toward 1.0.
- A factor describes how a team has delivered under past conditions. If the
  team or the work changes a lot, give it a few items before trusting it.
- Use the numbers to plan, not to grade people. A high factor usually points
  at waiting and dependencies, not at effort.

## Who it's for

Anyone who has to turn team estimates into dates other people rely on.

- **Health:** a hospital group's EHR integration team has run at 1.6× for a
  year. The P80 date gives the clinical go-live board a date they can schedule
  training against, instead of a date everyone quietly doubts.
- **Consumer Products:** packaging changes for a seasonal launch depend on
  three suppliers' artwork teams. Their history shows which one needs the
  earliest brief.
- **Automotive & Transport:** software releases for a vehicle program feed a
  fixed homologation slot. Slip-adjusted dates show months ahead which
  workstreams threaten the slot.
- **Freight Operations:** a carrier onboarding team commits to two weeks per
  partner and averages three and a half. Forecasting the onboarding pipeline at
  P80 stops sales from promising start dates ops can't meet.
- **Banking:** regulatory reporting changes have hard deadlines. Comparing each
  team's P80 date with the deadline flags the ones with no buffer while there's
  still time to add people or cut scope.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Avash Mohanty.

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

Created by Avash Mohanty, 2026
