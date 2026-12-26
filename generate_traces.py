"""Run every workload and save its trace (traces/) plus a 40-line sample."""
import csv
import os

from workloads import WORKLOADS

os.makedirs("traces", exist_ok=True)
os.makedirs("trace_samples", exist_ok=True)
os.makedirs("results", exist_ok=True)
rows = []
for name, (fn, sizes) in WORKLOADS.items():
    for n in sizes:
        trace, _ = fn(n)
        lines = [f"{op} {addr:#010x}\n" for op, addr in trace]
        with open(f"traces/{name}_{n}.txt", "w") as f:
            f.writelines(lines)
        with open(f"trace_samples/{name}_{n}_sample.txt", "w") as f:
            f.writelines(lines[:40])
        reads = sum(op == "R" for op, _ in trace)
        rows.append([name, n, len(trace), reads, len(trace) - reads])
        print(name, n, len(trace))
with open("results/trace_summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["workload", "input_size", "trace_length", "reads", "writes"])
    w.writerows(rows)
