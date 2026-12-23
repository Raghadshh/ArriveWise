"""Compare schedule-based probability models on later flights."""

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path("data/features")
NAMES = ("origin", "destination", "carrier", "weekday", "departure_hour",
         "arrival_hour", "distance_band", "route", "carrier_departure", "origin_departure")


def inputs(row):
    origin, dest, carrier = row[1:4]
    hour = int(row[7]) // 60
    return (origin, dest, carrier, int(row[5]), hour, int(row[8]) // 60,
            int(row[9]) // 250, origin + "-" + dest, f"{carrier}-{hour}", f"{origin}-{hour}")


def encode(records, vocab, training):
    for row in records:
        keys = inputs(row)
        if training:
            yield (*(d.setdefault(k, len(d) + 1) for d, k in zip(vocab, keys)), int(row[-1]))
        else:
            yield (*(d.get(k, 0) for d, k in zip(vocab, keys)), int(row[-1]))


def load(group, vocab):
    months = range(1, 9) if group == "train" else range(9, 11)
    blocks = []
    for month in months:
        path = ROOT / group / f"2025-{month:02}.csv"
        print(path, flush=True)
        with path.open(newline="") as file:
            reader = csv.reader(file)
            if next(reader) != ["flight_date", "origin", "destination", "carrier", "month",
                                "weekday", "weekend", "departure_minutes", "arrival_minutes",
                                "distance_miles", "met_30"]:
                raise ValueError("Unexpected feature columns")
            blocks.append(np.fromiter(encode(reader, vocab, group == "train"),
                                      dtype=(np.int32, len(NAMES) + 1)))
    matrix = np.concatenate(blocks).T.copy()
    return matrix[:-1], matrix[-1].astype(float)


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -35, 35)))


def fit(x, y, penalty=20, passes=5):
    """Fit one-hot logistic regression by damped block Newton updates."""
    if not 0 < y.mean() < 1:
        raise ValueError("Training needs both outcomes")
    intercept = np.log(y.mean() / (1 - y.mean()))
    weights = [np.zeros(int(col.max()) + 1) for col in x]
    logits = np.full(len(y), intercept)
    for _ in range(passes):
        p = sigmoid(logits)
        change = (y - p).sum() / (p * (1 - p)).sum()
        intercept += change
        logits += change
        for ids, w in zip(x, weights):
            p = sigmoid(logits)
            gradient = np.bincount(ids, weights=y - p) - penalty * w
            curvature = np.bincount(ids, weights=p * (1 - p)) + penalty
            step = np.clip(0.8 * gradient / curvature, -1, 1)
            step[0] = 0
            w += step
            logits += step[ids]
    return intercept, weights


def predict(model, x):
    intercept, weights = model
    logits = np.full(x.shape[1], float(intercept))
    for ids, w in zip(x, weights):
        logits += w[ids]
    return sigmoid(logits)


def metrics(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return dict(brier=float(np.mean((p - y)**2)),
                log_loss=float(-np.mean(y * np.log(p) + (1 - y) * np.log1p(-p))))


def compare(x, y, a, b, vocab):
    base = float(y.mean())
    results = {"constant": metrics(b, base)}
    winner = "constant"
    best = {"intercept": float(np.log(base / (1 - base))), "terms": {}}
    for name, width in (("additive", 7), ("interactions", 10)):
        model = fit(x[:width], y)
        results[name] = metrics(b, predict(model, a))
        print(name, results[name], flush=True)
        if results[name]["brier"] < results[winner]["brier"]:
            winner = name
            best = {"intercept": float(model[0]), "terms": {
                key: dict(zip(map(str, categories), w[1:].tolist()))
                for key, categories, w in zip(NAMES, vocab, model[1])}}
    Path("reports").mkdir(exist_ok=True)
    Path("data/model.json").write_text(json.dumps(best))
    summary = dict(training=len(y), validation=len(b), training_rate=base,
                   validation_rate=float(b.mean()), scores=results, selected=winner)
    print(json.dumps(summary, indent=2))
    Path("reports/model-comparison.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    vocab = [{} for _ in NAMES]
    x, y = load("train", vocab)
    a, b = load("validation", vocab)
    compare(x, y, a, b, vocab)
