"""Estimate historical DFW to DEN deadline rates from a monthly BTS archive."""

import argparse
import csv
from collections import Counter
from io import TextIOWrapper
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlretrieve
from zipfile import BadZipFile, ZipFile

from outcomes import met_deadline

BASE = "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present"
FIELDS = ("Origin", "Dest", "Cancelled", "Diverted", "ArrDelay",
          "DivReachedDest", "DivArrDelay")
BUFFERS = (0, 15, 30, 60, 90, 120)


def download(year, month):
    path = Path("data") / f"bts-{year}-{month:02}.zip"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        temp = path.with_suffix(".part")
        try:
            urlretrieve(f"{BASE}_{year}_{month}.zip", temp)
            with ZipFile(temp) as archive:
                if archive.testzip() is not None:
                    raise ValueError("Corrupt BTS archive")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    return path


def flag(value):
    if not value.strip():
        return None
    number = float(value)
    if number not in (0, 1):
        raise ValueError(f"Invalid BTS flag {value!r}")
    return bool(number)


def flights(path, extra=()):
    """Stream only DFW to DEN records from a national monthly archive."""
    with ZipFile(path) as archive:
        files = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(files) != 1:
            raise ValueError("Expected one CSV in the BTS archive")
        with archive.open(files[0]) as raw:
            reader = csv.reader(TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = [name.strip().lower() for name in next(reader, [])]
            indices = [header.index(name.lower()) for name in FIELDS + extra]
            for row in reader:
                if not row:
                    continue
                if len(row) <= max(indices):
                    raise ValueError(f"Incomplete row at line {reader.line_num}")
                if row[indices[0]] != "DFW" or row[indices[1]] != "DEN":
                    continue
                yield {field: row[i] for field, i in zip(FIELDS + extra, indices)}


def classify(row, buffer):
    cancelled = flag(row["Cancelled"])
    diverted = flag(row["Diverted"])
    if cancelled is None or (not cancelled and diverted is None):
        return None
    delay = row["ArrDelay"].strip()
    final = row["DivArrDelay"].strip()
    return met_deadline(
        buffer, float(delay) if delay else None,
        cancelled=cancelled, diverted=diverted,
        reached_destination=flag(row["DivReachedDest"]),
        diverted_arrival_delay=float(final) if final else None,
    )


def summarize(path):
    counts = {minutes: Counter() for minutes in BUFFERS}
    for row in flights(path):
        for buffer, tally in counts.items():
            tally[classify(row, buffer)] += 1
    if not counts[0]:
        raise ValueError("No DFW to DEN flights found")
    return counts


def report(counts):
    yield "Buffer     Hits   Misses  Unknown   Hit rate"
    for minutes, tally in counts.items():
        hits, misses = tally[True], tally[False]
        known = hits + misses
        rate = f"{hits / known:.1%}" if known else "N/A"
        yield f"{minutes:3} min {hits:7} {misses:8} {tally[None]:8} {rate:>10}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--month", type=int, choices=range(1, 13), default=1)
    parser.add_argument("--archive", type=Path, help="Use a local ZIP instead of downloading")
    args = parser.parse_args()
    try:
        source = args.archive or download(args.year, args.month)
        print(f"DFW to DEN | {source.name}")
        print(*report(summarize(source)), sep="\n")
    except (OSError, URLError, BadZipFile, ValueError, csv.Error) as error:
        parser.exit(1, f"Could not process BTS data: {error}\n")
