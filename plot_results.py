import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

results = json.loads(Path("results.json").read_text())
print(results["national"]["baseline_minus_raw"])
fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.3), layout="constrained")
colors = ["#123b50", "#ce572d", "#008379"]
for ax in (left, right):
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#e0e9eb")
    ax.yaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.tick_params(length=0, pad=6)
months = [results["national"][key] for key in ("Nov","Dec")]
for i, key in enumerate(("observed","scaled","raw")):
    values = [m[key] if i == 0 else m[key]["mean_prediction"] for m in months]
    bars = left.bar([x + (i-1)*.23 for x in range(2)], values, .21, color=colors[i],
                    label=["Observed","Calibrated","Original"][i],zorder=3)
    left.bar_label(bars, labels=[f"{v:.1%}" for v in values], fontsize=9, padding=3)
left.set_xticks([0,1],["November","December"])
left.set_ylim(0,1)
left.set_title("US flights  /  30-minute deadline",loc="left",pad=14)
route = results["route"]
for i,key in enumerate(("observed","predicted")):
    right.plot(list(map(int,route)),[r[key] for r in route.values()],
               "o-" if not i else "s--",color=colors[i],label=["Observed","Demo estimate"][i])
right.set_xticks(list(map(int,route)))
right.set_ylim(.5,1)
right.set_title("DFW to DEN  /  Extra minutes allowed",loc="left",pad=14)
for ax in (left,right):
    ax.legend(loc="upper center", bbox_to_anchor=(.5,-.10), ncol=3, frameon=False, fontsize=9)
fig.savefig("results.png",dpi=150)
