"""Create graphs from results/results.csv (needs pandas + matplotlib)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

os.makedirs("graphs", exist_ok=True)
df = pd.read_csv("results/results.csv", dtype={"assoc": str})
largest = df.groupby("workload").input_size.transform("max")

for exp, label in [("capacity", "Cache capacity (bytes)"), ("block", "Block size (bytes)"),
                   ("assoc", "Associativity (ways)"), ("policy", "Replacement policy")]:
    for tag, data in (("large", df[df.input_size == largest]),
                      ("small", df[df.input_size != largest])):
        sub = data[data.experiment == exp]
        col = {"capacity": "capacity", "block": "block", "assoc": "assoc", "policy": "policy"}[exp]
        order = list(dict.fromkeys(sub[col]))
        table = sub.pivot(index=col, columns="workload", values="miss_rate").loc[order] * 100
        table.index = table.index.astype(str)          # even spacing on x axis
        style = {"kind": "bar"} if exp == "policy" else {"kind": "line", "marker": "o"}
        ax = table.plot(figsize=(9, 5), rot=0, **style)
        ax.set_xticks(range(len(order)), [str(o) for o in order])
        ax.set_xlabel(label)
        ax.set_ylabel("Miss rate (%)")
        ax.set_title(f"Miss rate vs {label.split(' (')[0].lower()} ({tag} inputs)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, bbox_to_anchor=(1.01, 1), loc="upper left")
        plt.tight_layout()
        plt.savefig(f"graphs/{exp}_{tag}.png", dpi=130)
        plt.close()
print("graphs saved in graphs/")
