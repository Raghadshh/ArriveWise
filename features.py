"""Build one national scheduling dataset per month from cached BTS archives."""

import csv
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from io import TextIOWrapper
from operator import itemgetter
from pathlib import Path
from zipfile import ZipFile

from baseline import FIELDS, classify, download

SCHEDULE = ("FlightDate", "Reporting_Airline", "CRSDepTime", "CRSArrTime", "Distance")
FEATURES = ("origin", "destination", "carrier", "month", "weekday", "weekend",
            "departure_minutes", "arrival_minutes", "distance_miles")
HEADER = ("flight_date", *FEATURES, "met_30")


def split(month):
    return "train" if month <= 8 else "validation" if month <= 10 else "test"


def minutes(value):
    hour, minute = divmod(int(value), 100)
    if hour == 24 and minute == 0:
        return 0
    if not 0 <= hour < 24 or minute >= 60:
        raise ValueError(f"Invalid time {value}")
    return hour * 60 + minute


def transform(row, year, month):
    day = date.fromisoformat(row["FlightDate"])
    if (day.year, day.month) != (year, month):
        raise ValueError(f"Unexpected flight date {day}")
    outcome = classify(row, 30)
    if outcome is None:
        return None
    return (day.isoformat(), row["Origin"], row["Dest"], row["Reporting_Airline"],
            month, day.weekday(), int(day.weekday() >= 5), minutes(row["CRSDepTime"]),
            minutes(row["CRSArrTime"]), int(float(row["Distance"])), int(outcome))


def build(source, root, year, month):
    folder = root / split(month)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{year}-{month:02}.csv"
    temp = target.with_suffix(".part")
    fields = FIELDS + SCHEDULE
    total = kept = 0
    with ZipFile(source) as archive, temp.open("w", newline="") as output:
        name, = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        writer = csv.writer(output)
        writer.writerow(HEADER)
        with archive.open(name) as raw:
            reader = csv.reader(TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = [s.strip().lower() for s in next(reader)]
            select = itemgetter(*(header.index(f.lower()) for f in fields))
            for record in reader:
                if not record:
                    continue
                total += 1
                result = transform(dict(zip(fields, select(record))), year, month)
                if result is not None:
                    writer.writerow(result)
                    kept += 1
    if not kept:
        raise ValueError(f"No labeled flights in {source}")
    temp.replace(target)
    return split(month), month, total, kept


def process(month):
    return build(download(2025, month), Path("data/features"), 2025, month)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(process, range(1, 13)))
    for group, month, total, kept in results:
        print(f"{month:02} {group}: {kept:,} labeled, {total-kept:,} unknown")
    print(f"Total labeled: {sum(r[3] for r in results):,}")
