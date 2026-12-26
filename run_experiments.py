"""One-factor-at-a-time sweeps. Baseline: 4 KB, 32 B blocks, 4-way, LRU."""
import csv
from multiprocessing import Pool

from simulator import read_trace, simulate
from workloads import WORKLOADS

BASE = dict(capacity=4096, block=32, assoc=4, policy="LRU")
SWEEPS = {
    "capacity": [1024, 4096, 16384, 65536],
    "block": [16, 32, 64, 128],
    "assoc": [1, 2, 4, 8, "full"],
    "policy": ["LRU", "FIFO", "RANDOM"],
}
FIELDS = ["experiment", "workload", "input_size", "capacity", "block", "assoc", "policy",
          "accesses", "hits", "misses", "hit_rate", "miss_rate", "compulsory_misses"]


def configs():
    for exp, values in SWEEPS.items():
        for v in values:
            yield exp, {**BASE, exp: v}
    # policy comparison also at other sizes/associativities
    for cap in (1024, 16384):
        for assoc in (2, 8, "full"):
            for pol in ("LRU", "FIFO", "RANDOM"):
                yield "policy_extra", dict(capacity=cap, block=32, assoc=assoc, policy=pol)


def run_trace(job):
    name, n = job
    trace = read_trace(f"traces/{name}_{n}.txt")
    rows, cache = [], {}
    for exp, c in configs():
        key = tuple(c.values())
        if key not in cache:
            cache[key] = simulate(trace, c["capacity"], c["block"], c["assoc"], c["policy"])
        rows.append({"experiment": exp, "workload": name, "input_size": n, **c, **cache[key]})
    return rows


if __name__ == "__main__":
    jobs = [(name, n) for name, (_, sizes) in WORKLOADS.items() for n in sizes]
    with Pool() as pool:
        results = pool.map(run_trace, jobs)
    with open("results/results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for rows in results:
            w.writerows(rows)
    print("saved results/results.csv")
