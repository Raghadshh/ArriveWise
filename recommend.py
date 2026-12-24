"""Compare user-supplied nonstop DFW to DEN options against a gate deadline."""

import argparse
import csv
import json
from datetime import datetime
from math import isfinite
from pathlib import Path

from analysis import period
from baseline import classify
from models import NAMES, inputs, sigmoid


def history(path=Path("data/inference-2025.csv")):
    with path.open(newline="") as file:
        return [row for row in csv.DictReader(file)
                if row["Origin"] == "DFW" and row["Dest"] == "DEN"
                and "2025-01-01" <= row["FlightDate"] < "2025-09-01"
                and classify(row, 30) is not None]


def explain(bundle, carrier, departure, arrival):
    weekday = departure.weekday()
    row = ["", "DFW", "DEN", carrier, departure.month, weekday, int(weekday >= 5),
           departure.hour * 60 + departure.minute, arrival.hour * 60 + arrival.minute, 641]
    model = bundle["model"]
    slope = bundle["slope"]
    effects = {"intercept": bundle["offset"] + slope * model["intercept"]}
    for name, key in zip(NAMES, inputs(row)):
        effects[name] = slope * model["terms"].get(name, {}).get(str(key), 0)
    return float(sigmoid(sum(effects.values()))), effects


def deadline_rate(p30, buffer, sample):
    # For shorter buffers only 30-minute hits can qualify. For longer ones,
    # estimate how many misses recover before the later deadline.
    if buffer == 30:
        return p30
    short = buffer < 30
    pool = [r for r in sample if classify(r, 30) == short]
    if not pool:
        raise ValueError("No history for this deadline adjustment")
    fraction = sum(classify(r, buffer) for r in pool) / len(pool)
    return p30 * fraction if short else p30 + (1 - p30) * fraction


def local(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo or stamp.second or stamp.microsecond or "T" not in value:
        raise ValueError("Use airport local time as YYYY-MM-DDTHH:MM")
    return stamp


def compare(options, bundle, records, deadline, budget, minimum, earliest=None):
    if not 0 <= minimum <= 1 or not isfinite(budget) or budget < 0:
        raise ValueError("Check budget and minimum probability")
    supported = {r["Reporting_Airline"] for r in records}
    ranked = []
    for option in options:
        dep, arr = local(option["departure"]), local(option["arrival"])
        price = float(option["price"])
        carrier = option["carrier"].strip().upper()
        if carrier not in supported or not isfinite(price) or price < 0:
            raise ValueError(f"Unsupported carrier or invalid fare for {carrier}")
        if price > budget or (earliest and dep < earliest):
            continue
        buffer = int((deadline - arr).total_seconds() // 60)
        p30, effects = explain(bundle, carrier, dep, arr)
        window = period(dep.strftime("%H%M"))
        sample = [r for r in records if period(r["CRSDepTime"]) == window]
        if min(sum(classify(r, 30) == hit for r in sample) for hit in (True, False)) < 30:
            sample = records
            window = "All departures"
        chance = deadline_rate(p30, buffer, sample)
        ranked.append(dict(option=option["option"], price=price, departure=dep,
                           buffer=buffer, probability=chance, p30=p30, effects=effects,
                           window=window, count=len(sample), eligible=chance >= minimum))
    return sorted(ranked, key=lambda r: (not r["eligible"], r["price"], -r["probability"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--options", type=Path, default=Path("examples/dfw-den.csv"))
    parser.add_argument("--deadline", type=local, default="2027-03-12T15:00")
    parser.add_argument("--earliest", type=local)
    parser.add_argument("--budget", type=float, default=250)
    parser.add_argument("--minimum", type=float, default=.90)
    args = parser.parse_args()
    bundle = json.loads(Path("data/calibrated.json").read_text())
    with args.options.open(newline="") as file:
        results = compare(csv.DictReader(file), bundle, history(), args.deadline,
                          args.budget, args.minimum, args.earliest)
    print(f"DFW to DEN | Denver gate deadline {args.deadline:%Y-%m-%d %H:%M}")
    print("Historical estimates only. Example fares and schedules are fictional.")
    for r in results:
        print(f"{r['option']}  ${r['price']:.2f}  {r['buffer']} min buffer  "
              f"deadline {r['probability']:.1%}  30-min model {r['p30']:.1%}  "
              f"{r['window']} (n={r['count']})")
        terms = [(k, v) for k, v in r["effects"].items() if k != "intercept"]
        top = sorted(terms, key=lambda item: -abs(item[1]))[:3]
        print("  Largest 30-min log-odds terms: " +
              ", ".join(f"{k} {v:+.2f}" for k, v in top))
    if results and results[0]["eligible"]:
        print("Lowest qualifying fare:", results[0]["option"])
    else:
        print("No option meets all preferences.")
