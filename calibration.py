"""Fit September calibration and measure the change on October flights."""

import csv
import json
from pathlib import Path

import numpy as np

from models import NAMES, ROOT, inputs, metrics, sigmoid


def scores(model, month, split="validation"):
    terms = [model["terms"].get(key, {}) for key in NAMES]
    with (ROOT / split / f"2025-{month:02}.csv").open(newline="") as file:
        reader = csv.reader(file)
        next(reader)
        for row in reader:
            if not row[0].startswith(f"2025-{month:02}-"):
                raise ValueError("Unexpected flight date")
            z = model["intercept"] + sum(
                table.get(str(value), 0) for table, value in zip(terms, inputs(row))
            )
            yield z, int(row[-1]), int(row[0][-2:])


def fit_scale(z, y):
    """Estimate a logistic intercept and slope on frozen model scores."""
    if not 0 < y.mean() < 1 or np.ptp(z) == 0:
        raise ValueError("Calibration requires both outcomes and varying scores")
    offset, slope = 0., 1.
    for _ in range(40):
        p = sigmoid(offset + slope * z)
        w = p * (1 - p)
        residual = y - p
        cross = (w * z).sum()
        step = np.linalg.solve([[w.sum(), cross], [cross, (w * z * z).sum()]],
                               [residual.sum(), (residual * z).sum()])
        offset += step[0]
        slope += step[1]
        if abs(step).max() < 1e-8:
            return float(offset), float(slope)
    raise ValueError("Calibration did not converge")


def diagnostics(y, p):
    bins = np.minimum((p * 10).astype(int), 9)
    groups = []
    for i in np.unique(bins):
        mask = bins == i
        groups.append((int(i), int(mask.sum()), float(p[mask].mean()), float(y[mask].mean())))
    error = sum(n * abs(pred - observed) for _, n, pred, observed in groups) / len(y)
    return dict(**metrics(y, p), mean_prediction=float(p.mean()), ece=error), groups


def paired_interval(y, raw, scaled, dates):
    """Resample dates together for both models, preserving within-day dependence."""
    _, index = np.unique(dates, return_inverse=True)
    counts = np.bincount(index)
    gains = np.bincount(index, weights=(raw - y)**2 - (scaled - y)**2)
    draws = np.random.default_rng(2025).integers(len(counts), size=(5000, len(counts)))
    changes = gains[draws].sum(axis=1) / counts[draws].sum(axis=1)
    return np.quantile(changes, [.025, .975]).tolist()


def main():
    model = json.loads(Path("data/model.json").read_text())
    z, y, _ = np.fromiter(scores(model, 9), dtype=(float, 3)).T
    offset, slope = fit_scale(z, y)
    z, y, dates = np.fromiter(scores(model, 10), dtype=(float, 3)).T
    raw = sigmoid(z)
    scaled = sigmoid(offset + slope * z)
    summary = dict(october_count=len(y), observed=float(y.mean()), offset=offset, slope=slope,
                   brier_gain_interval=paired_interval(y, raw, scaled, dates))
    Path("reports").mkdir(exist_ok=True)
    with Path("reports/reliability.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["model", "lower_bound", "flights", "predicted", "observed"])
        for name, probabilities in (("raw", raw), ("scaled", scaled)):
            summary[name], groups = diagnostics(y, probabilities)
            for i, n, pred, observed in groups:
                writer.writerow([name, i / 10, n, pred, observed])
    result = json.dumps(summary, indent=2)
    Path("reports/calibration.json").write_text(result)
    Path("data/calibrated.json").write_text(json.dumps(dict(
        model=model, offset=offset, slope=slope)))
    print(result)


if __name__ == "__main__":
    main()
