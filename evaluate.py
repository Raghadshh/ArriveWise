"""Evaluate frozen predictions on November and December 2025."""

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

from analysis import period
from baseline import classify
from calibration import diagnostics, paired_interval, scores
from features import minutes
from models import sigmoid
from recommend import deadline_rate, explain, history
from datetime import datetime, timedelta


def national(bundle, baseline):
    blocks = []
    for month in (11, 12):
        z, y, day = np.fromiter(scores(bundle["model"], month, "test"), dtype=(float, 3)).T
        blocks.append((z, y, day + 100 * month))
    z, y, dates = np.concatenate(blocks, axis=1)
    raw = sigmoid(z)
    scaled = sigmoid(bundle["offset"] + bundle["slope"] * z)
    constant = np.full_like(y, baseline)
    result = {}
    for label, mask in [("Nov", dates < 1200), ("Dec", dates >= 1200), ("Both", dates > 0)]:
        data = dict(n=int(mask.sum()), observed=float(y[mask].mean()))
        for name, p in [("baseline", constant), ("raw", raw), ("scaled", scaled)]:
            data[name] = diagnostics(y[mask], p[mask])[0]
        result[label] = data
    result["baseline_minus_scaled"] = paired_interval(y, constant, scaled, dates)
    result["raw_minus_scaled"] = paired_interval(y, raw, scaled, dates)
    result['baseline_minus_raw'] = paired_interval(y, constant, raw, dates)
    return result


def route(bundle):
    past = history()
    buffers = (0, 15, 30, 60, 90, 120)
    groups = {}
    for window in ("Overnight", "Morning", "Afternoon", "Evening"):
        sample = [r for r in past if period(r["CRSDepTime"]) == window]
        if min(sum(classify(r, 30) == h for r in sample) for h in (True, False)) < 30:
            sample = past
        groups[window] = {b: (deadline_rate(0, b, sample), deadline_rate(1, b, sample))
                          for b in buffers}
    with open("data/inference-2025.csv", newline="") as file:
        outcomes = defaultdict(list)
        for r in csv.DictReader(file):
            if r["FlightDate"] >= "2025-11-01":
                key = (r["FlightDate"], r["Reporting_Airline"], minutes(r["CRSDepTime"]))
                outcomes[key].append(r)
    pairs = []
    for path in sorted(Path("data/features/test").glob("2025-*.csv")):
        with path.open(newline="") as file:
            for flight in csv.DictReader(file):
                if (flight["origin"], flight["destination"]) != ("DFW", "DEN"):
                    continue
                key = (flight["flight_date"], flight["carrier"], int(flight["departure_minutes"]))
                if len(outcomes[key]) != 1:
                    raise ValueError(f"Ambiguous schedule {key}")
                row = outcomes.pop(key)[0]
                day = datetime.fromisoformat(key[0])
                p, _ = explain(bundle, key[1], day + timedelta(minutes=key[2]),
                               day + timedelta(minutes=int(flight["arrival_minutes"])))
                pairs.append((row, p))
    if outcomes:
        raise ValueError("Unmatched outcomes")
    result = {}
    for b in buffers:
        y = np.array([float(classify(r, b)) for r, _ in pairs])
        pred = []
        for r, p in pairs:
            low, high = groups[period(r["CRSDepTime"])][b]
            pred.append(low + p * (high - low))
        base = np.mean([classify(r, b) for r in past])
        result[b] = dict(n=len(y), observed=float(y.mean()), predicted=float(np.mean(pred)),
                         brier=float(np.mean((y - pred)**2)), baseline=float(np.mean((y-base)**2)))
    return result


if __name__ == "__main__":
    bundle = json.loads(Path("data/calibrated.json").read_text())
    rate = json.loads(Path("reports/model-comparison.json").read_text())["training_rate"]
    result = national(bundle, rate)
    results = {"national": result, "route": route(bundle)}
    Path("results.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Saved results.json")
