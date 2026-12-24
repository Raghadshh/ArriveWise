"""Export only the DFW to DEN model terms and aggregated delay counts."""

import json
from collections import Counter
from pathlib import Path

from recommend import history, period


def export():
    bundle = json.loads(Path("data/calibrated.json").read_text())
    records = history()
    carriers = sorted({r["Reporting_Airline"] for r in records})
    terms = bundle["model"]["terms"]
    allowed = dict(origin=["DFW"], destination=["DEN"], carrier=carriers,
                   route=["DFW-DEN"], distance_band=["2"],
                   carrier_departure=[f"{c}-{h}" for c in carriers for h in range(24)],
                   origin_departure=[f"DFW-{h}" for h in range(24)])
    for name, keys in allowed.items():
        if name in terms:
            terms[name] = {k: terms[name][k] for k in keys if k in terms[name]}
    groups = [Counter() for _ in range(5)]
    for row in records:
        field = "DivArrDelay" if float(row["Diverted"]) else "ArrDelay"
        failed = float(row["Cancelled"]) or (float(row["Diverted"]) and
                                             not float(row["DivReachedDest"]))
        delay = "miss" if failed else str(int(float(row[field])))
        index = ("Overnight", "Morning", "Afternoon", "Evening").index(period(row["CRSDepTime"]))
        groups[index][delay] += 1
        groups[4][delay] += 1
    bundle.update(groups=groups, carriers=carriers)
    Path("docs/data.js").write_text("const DATA = " + json.dumps(bundle) + ";\n")


if __name__ == "__main__":
    export()
