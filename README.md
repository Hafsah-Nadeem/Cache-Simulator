# Configurable Cache Simulator (COAL)

## Setup
Python 3.9+. The simulator and tests need no libraries. For graphs and the report:

    pip install -r requirements.txt

## Reproduce everything
    python test_cache.py          # sanity tests
    python generate_traces.py     # runs workloads -> traces/ and trace_samples/
    python run_experiments.py     # -> results/results.csv (about 1 minute)
    python plot_results.py        # -> graphs/
    python make_report.py         # -> report.pdf

## Run one workload and configuration
    python simulator.py traces/matrix_ijk_64.txt --capacity 4096 --block 32 --assoc 4 --policy LRU

`--assoc` is 1 (direct mapped), 2, 4, 8 or `full`. `--policy` is LRU, FIFO or RANDOM.
Capacity and block size are in bytes and must be powers of two.

## Files
- simulator.py: cache model and command line
- workloads.py: instrumented workloads
- generate_traces.py, run_experiments.py, plot_results.py, make_report.py
- test_cache.py: hand-checkable tests
