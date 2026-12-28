# slip-factor report

## Backtest (rolling, only data known at the time)

- Commitments tested: **112**
- Average miss, committed dates: **15.7 days**
- Average miss, slip-adjusted P50 dates: **7.7 days** (50.9% smaller)
- Landed within 7 days of the date: **39.3%** committed vs **69.6%** P50
- Finished on or before the date: **5.4%** committed vs **76.8%** P80

## Slip factor by team

A factor of 1.40 means work has taken 40% longer than planned. P80 means 4 in 5 past items finished within that factor.

| Team | Finished items | P50 factor | P80 factor | On time | Median slip | Basis |
|---|---|---|---|---|---|---|
| Vendor Integration | 30 | 1.96 | 2.06 | 0.0% | +26d | team |
| Data Platform | 30 | 1.59 | 1.95 | 0.0% | +22d | team |
| Compliance Reporting | 30 | 1.43 | 1.69 | 0.0% | +12d | team |
| Mobile App | 30 | 1.39 | 1.61 | 3.3% | +12d | team |
| Warehouse Systems | 30 | 1.27 | 1.39 | 13.3% | +7d | team |
| Payments API | 30 | 1.10 | 1.23 | 13.3% | +3d | team |

## Open commitments, re-forecast

| ID | Team | Item | Committed | P50 date | P80 date | P80 gap |
|---|---|---|---|---|---|---|
| WI-136 | Vendor Integration | Audit fix 34 | 2027-02-13 | 2027-04-05 | 2027-04-11 | +57d |
| WI-100 | Data Platform | API change 32 | 2027-01-02 | 2027-02-04 | 2027-02-24 | +53d |
| WI-135 | Vendor Integration | Feature 33 | 2027-02-06 | 2027-03-24 | 2027-03-29 | +51d |
| WI-133 | Vendor Integration | Interface 31 | 2027-01-15 | 2027-02-26 | 2027-03-02 | +46d |
| WI-099 | Data Platform | Data feed 31 | 2027-01-25 | 2027-02-23 | 2027-03-12 | +46d |
| WI-201 | Compliance Reporting | API change 31 | 2027-01-14 | 2027-02-08 | 2027-02-23 | +40d |
| WI-068 | Mobile App | Report 34 | 2027-01-09 | 2027-02-02 | 2027-02-15 | +37d |
| WI-066 | Mobile App | Data feed 32 | 2027-02-10 | 2027-03-06 | 2027-03-19 | +37d |
| WI-202 | Compliance Reporting | Feature 32 | 2027-01-12 | 2027-02-01 | 2027-02-13 | +32d |
| WI-102 | Data Platform | Config release 34 | 2027-01-03 | 2027-01-22 | 2027-02-02 | +30d |
| WI-204 | Compliance Reporting | Migration step 34 | 2027-01-22 | 2027-02-10 | 2027-02-21 | +30d |
| WI-101 | Data Platform | Config release 33 | 2026-12-29 | 2027-01-14 | 2027-01-24 | +26d |
| WI-168 | Warehouse Systems | Report 32 | 2027-01-06 | 2027-01-22 | 2027-01-29 | +23d |
| WI-134 | Vendor Integration | Data feed 32 | 2026-12-17 | 2027-01-02 | 2027-01-03 | +17d |
| WI-203 | Compliance Reporting | Config release 33 | 2026-12-05 | 2026-12-15 | 2026-12-21 | +16d |
| WI-065 | Mobile App | Screen 31 | 2026-12-29 | 2027-01-07 | 2027-01-12 | +14d |
| WI-167 | Warehouse Systems | Screen 31 | 2026-12-16 | 2026-12-24 | 2026-12-28 | +12d |
| WI-067 | Mobile App | Data feed 33 | 2026-12-24 | 2027-01-01 | 2027-01-05 | +12d |
| WI-033 | Payments API | Migration step 33 | 2027-02-09 | 2027-02-15 | 2027-02-21 | +12d |
| WI-031 | Payments API | Batch job 31 | 2027-01-17 | 2027-01-22 | 2027-01-28 | +11d |
| WI-034 | Payments API | Interface 34 | 2026-12-20 | 2026-12-25 | 2026-12-30 | +10d |
| WI-169 | Warehouse Systems | Batch job 33 | 2026-12-18 | 2026-12-23 | 2026-12-26 | +8d |
| WI-170 | Warehouse Systems | Screen 34 | 2026-12-06 | 2026-12-11 | 2026-12-13 | +7d |
| WI-032 | Payments API | Migration step 32 | 2026-11-28 | 2026-12-01 | 2026-12-04 | +6d |
