"""Explore departure-time uncertainty and compare carriers on a common schedule."""

import csv
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import quantiles

from analysis import EXTRA, period
from baseline import classify, download, flights


def extract(year, path):
    temp = path.with_suffix(".part")
    temp.parent.mkdir(exist_ok=True)
    with temp.open("w", newline="") as file:
        out = None
        for month in range(1, 13):
            for row in flights(download(year, month), EXTRA + ("FlightDate",)):
                if out is None:
                    out = csv.DictWriter(file, fieldnames=row.keys())
                    out.writeheader()
                out.writerow(row)
    if out is None:
        raise ValueError("No flight records")
    temp.replace(path)


def collect(records):
    days = defaultdict(lambda: [0, 0, 0, 0])
    cells = defaultdict(Counter)
    for row in records:
        outcome = classify(row, 30)
        if outcome is None:
            continue
        window = period(row["CRSDepTime"])
        carrier = row["Reporting_Airline"]
        cells[row["Month"], window][carrier, outcome] += 1
        day = days[row["FlightDate"]]
        if window in ("Morning", "Evening"):
            i = 0 if window == "Morning" else 2
            day[i] += int(outcome)
            day[i + 1] += 1
    return days, cells


def rates(sample):
    morning, n, evening, m = map(sum, zip(*sample))
    if not n or not m:
        raise ValueError("Both departure windows need observations")
    return morning / n, evening / m, morning / n - evening / m


def bootstrap(days, repetitions=5000, seed=2025):
    # Keep flights on the same date together to preserve shared disruptions.
    months = defaultdict(list)
    for date, counts in sorted(days.items()):
        months[date[:7]].append(counts)
    rng = random.Random(seed)
    observed = rates(days.values())
    draws = []
    for _ in range(repetitions):
        sample = [day for month in months.values()
                  for day in rng.choices(month, k=len(month))]
        draws.append(rates(sample))
    intervals = []
    for values in zip(*draws):
        cuts = quantiles(values, n=40, method="inclusive")
        intervals.append((cuts[0], cuts[-1]))
    extreme = sum(abs(d - observed[2]) >= abs(observed[2]) for _, _, d in draws)
    return observed, intervals, (extreme + 1) / (repetitions + 1)


def adjusted(cells, carriers=("AA", "F9", "UA"), minimum=5):
    scores = Counter()
    weight = 0
    retained = 0
    for cell in cells.values():
        counts = {c: cell[c, True] + cell[c, False] for c in carriers}
        if min(counts.values()) < minimum:
            continue
        size = sum(counts.values())
        retained += 1
        weight += size
        for c, n in counts.items():
            scores[c] += size * cell[c, True] / n
    if not weight:
        raise ValueError("No shared schedule groups")
    return {c: scores[c] / weight for c in carriers}, retained, weight


def report(days, cells):
    estimates, intervals, p = bootstrap(days)
    scores, retained, weight = adjusted(cells)
    parts = ["""<!doctype html><meta charset="utf-8"><title>DFW to DEN | 2025</title>
    <style>body{max-width:790px;margin:5vh auto;padding:20px;font:17px/1.5 system-ui;color:#173450}
    small{letter-spacing:.12em;color:#076e68}h1{line-height:1.15}h2{margin-top:40px}
    .track{height:14px;background:#e6edf2;border-radius:5px;margin:6px 0 19px;position:relative}
    i{display:block;height:100%;background:#087b72;border-radius:5px}
    b{position:absolute;top:4px;height:6px;background:#102541;border-inline:2px solid white}
    strong{float:right}</style><small>ARRIVEWISE / DFW TO DEN / 2025</small>
    <h1>How much does departure time matter?</h1>
    <p>Each bar shows the share reaching the gate by 30 minutes after scheduled arrival.
    Cancellations count as misses. All bars run from 0 to 100%.</p>"""]

    def bar(name, value, interval=None):
        mark = ""
        if interval:
            lo, hi = interval
            name += f" · 95% interval {lo:.1%} to {hi:.1%}"
            mark = f'<b style="left:{lo:.3%};width:{hi-lo:.3%}"></b>'
        parts.append(f'{name}<strong>{value:.1%}</strong><div class="track">'
                     f'<i style="width:{value:.3%}"></i>{mark}</div>')

    for i, label in enumerate(("Morning", "Evening")):
        bar(label, estimates[i], intervals[i])
    low, high = intervals[2]
    parts.append(f"""<h2>Morning minus evening: {estimates[2]*100:.1f} percentage points</h2>
    <p>95% interval from {low*100:.1f} to {high*100:.1f} points.
    Exploratory two-sided test of equal rates, p = {p:.4f}.
    I resampled {len(days)} dates within months 5,000 times, keeping same-day flights together.
    This assumes independent days within each month. The estimate describes similar operating
    conditions and cannot establish causation.</p>
    <h2>Airlines on a shared schedule</h2>
    <p>I weighted each airline using the same mix of months and six-hour departure windows.
    Only {retained} groups with at least five flights per airline qualified ({weight:,} flights).
    These comparisons apply only to that subset.</p>""")
    for carrier, value in scores.items():
        bar(carrier, value)
    parts.append("<small>Source · BTS Reporting Carrier On-Time Performance</small>")
    print(estimates, intervals, p, scores, retained, weight)
    return "\n".join(parts)


if __name__ == "__main__":
    source = Path("data/inference-2025.csv")
    if not source.exists():
        extract(2025, source)
    with source.open(newline="") as file:
        days, cells = collect(csv.DictReader(file))
    if len({date[:7] for date in days}) != 12:
        raise ValueError("Expected all twelve months. Rebuild the route extract.")
    output = Path("reports/inference-2025.html")
    output.parent.mkdir(exist_ok=True)
    output.write_text(report(days, cells), encoding="utf-8")
    print(output.resolve())
