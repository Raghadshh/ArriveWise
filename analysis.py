"""Compare historical arrival and cancellation rates across DFW to DEN flights."""

import argparse
import calendar
import csv
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from zipfile import BadZipFile

from baseline import classify, download, flag, flights

EXTRA = ("Year", "Month", "Reporting_Airline", "CRSDepTime")
PERIODS = ("Overnight", "Morning", "Afternoon", "Evening", "Unknown")


def period(time):
    if not time.strip():
        return "Unknown"
    hhmm = int(time)
    if hhmm == 2400:
        return "Overnight"
    if not 0 <= hhmm < 2400 or hhmm % 100 >= 60:
        raise ValueError(f"Invalid scheduled time {time}")
    return PERIODS[hhmm // 600]


def analyze(year, months, get_archive=download):
    groups = defaultdict(Counter)
    for month in months:
        print(f"Reading {year}-{month:02}", flush=True)
        for row in flights(get_archive(year, month), EXTRA):
            if (int(row["Year"]), int(row["Month"])) != (year, month):
                raise ValueError("Flight date does not match the requested archive")
            keys = [
                ("Route", "DFW to DEN"),
                ("Month", calendar.month_abbr[month]),
                ("Scheduled departure", period(row["CRSDepTime"])),
                ("Reporting airline", row["Reporting_Airline"].strip() or "Unknown"),
            ]
            outcome = classify(row, 30)
            cancelled = flag(row["Cancelled"])
            for key in keys:
                tally = groups[key]
                tally[outcome] += 1
                tally["cancelled"] += cancelled is True
                tally["status"] += cancelled is not None
        if ("Month", calendar.month_abbr[month]) not in groups:
            raise ValueError(f"No DFW to DEN records for month {month}")
    return groups


def rate(n, total):
    return f"{n / total:.1%}" if total else "N/A"


def rows(groups):
    yield ("Group", "Name", "Flights", "Hits", "Misses", "Unknown", "Hit rate",
           "Cancelled", "Known status", "Cancel rate")
    for section in ("Route", "Month", "Scheduled departure", "Reporting airline"):
        labels = [name for group, name in groups if group == section]
        if section == "Scheduled departure":
            labels.sort(key=PERIODS.index)
        elif section == "Reporting airline":
            labels.sort()
        for label in labels:
            t = groups[section, label]
            known = t[True] + t[False]
            yield (section, label, known + t[None], t[True], t[False], t[None],
                   rate(t[True], known), t["cancelled"], t["status"],
                   rate(t["cancelled"], t["status"]))


def write_report(groups, stem, title):
    stem.parent.mkdir(parents=True, exist_ok=True)
    with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(rows(groups))
    html = [f"""<!doctype html><meta charset="utf-8"><title>{title}</title>
    <style>body{{font:16px system-ui;color:#15314a;margin:4% auto;width:94%;max-width:1100px}}
    table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
    td,th{{padding:10px;text-align:right;border-bottom:1px solid #d8e2ea}}
    td:first-child,th:first-child{{text-align:left}} th{{background:#eef4f7}}
    h2{{margin-top:2em}} small{{color:#486174}}</style>
    <small>ARRIVEWISE / DFW TO DEN</small><h1>{title}</h1>
    <p>How often did flights reach the gate within 30 minutes of scheduled arrival or earlier?</p>
    <p>Bars show hit rates from 0 to 100%. Cancellations count as misses.
    Unknown outcomes are excluded from hit rates. Cancellation rates use known statuses.</p>"""]
    data = rows(groups)
    headers = next(data)
    previous = None
    for section, *values in data:
        if section != previous:
            if previous:
                html.append("</table>")
            html.append(f"<h2>{section}</h2><table><tr>" +
                        "".join(f"<th>{h}</th>" for h in headers[1:]) + "</tr>")
            previous = section
        html.append("<tr>")
        for label, value in zip(headers[1:], values):
            style = ""
            if label == "Hit rate" and value != "N/A":
                style = f' style="background:linear-gradient(90deg,#9ce5d6 {value},transparent {value})"'
            html.append(f"<td{style}>{escape(str(value))}</td>")
        html.append("</tr>")
    html.append("""</table><p>Dallas local time. Overnight 00–06, morning 06–12,
    afternoon 12–18, evening 18–24. Each interval excludes the ending hour.</p>
    <small>Source: BTS Reporting Carrier On-Time Performance. Group differences
    may reflect scheduling and seasonal patterns.</small>""")
    stem.with_suffix(".html").write_text("\n".join(html), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--month", type=int, choices=range(1, 13))
    args = parser.parse_args()
    months = [args.month] if args.month else range(1, 13)
    label = f"{args.year}-{args.month:02}" if args.month else str(args.year)
    stem = Path("reports") / f"dfw-den-{label}"
    try:
        groups = analyze(args.year, months)
        write_report(groups, stem, f"Arrival reliability | {label}")
        print(stem.with_suffix(".html").resolve())
    except (OSError, BadZipFile, ValueError, csv.Error) as error:
        parser.exit(1, f"Report stopped: {error}. Retry to reuse cached months.\n")
