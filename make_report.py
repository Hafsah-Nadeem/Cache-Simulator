"""Build report.pdf from the CSV results, graphs and trace samples (needs reportlab)."""
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (Image, Paragraph, Preformatted, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

S = getSampleStyleSheet()
df = pd.read_csv("results/results.csv", dtype={"assoc": str})
story = []


def h(text, level=1):
    story.append(Paragraph(text, S[f"Heading{level}"]))


def p(text):
    story.append(Paragraph(text, S["BodyText"]))


def table(rows):
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                           ("FONTSIZE", (0, 0), (-1, -1), 8)]))
    story.extend([t, Spacer(1, 8)])


def sweep(exp, col):
    sub = df[df.experiment == exp]
    order = list(dict.fromkeys(sub[col]))
    rows = [["workload (input)"] + [str(o) for o in order]]
    for (w, n), g in sub.groupby(["workload", "input_size"], sort=False):
        m = dict(zip(g[col], g.miss_rate))
        rows.append([f"{w} ({n})"] + [f"{m[o] * 100:.2f}" for o in order])
    table(rows)
    for tag in ("small", "large"):
        story.append(Image(f"graphs/{exp}_{tag}.png", width=450, height=250))


story.append(Paragraph("Design and Evaluation of a Configurable Cache Simulator", S["Title"]))
p("COAL assignment. Submitted by: Hafsah Nadeem (26SP-007-MSCS)")
h("1. Introduction and objectives")
p("I built a byte-addressed cache simulator in Python and used it to study how capacity, block "
  "size, associativity and replacement policy affect workloads with different locality.")
h("2. Simulator architecture and implementation")
p("Block number = address // block size. Set index = block number mod number of sets. "
  "Tag = block number // number of sets. Offset = address mod block size. "
  "Number of sets = capacity / (block size x ways). Direct mapped is 1 way; fully associative has one set.")
p("Each set is a Python dictionary kept in eviction order. LRU moves a tag to the end on a hit, "
  "FIFO does not, and Random picks a victim using a fixed seed (42). Writes are treated like reads "
  "for hit/miss purposes (write-allocate); write-back traffic and timing are not modelled.")
h("3. Workloads, inputs and trace generation")
p("Traces are recorded while the real algorithms execute. TracedArray logs "
  "base + index x element size on every read and write. Array elements are 4 bytes. A list node is "
  "16 bytes (value at offset 0, next pointer at offset 8). Matrices A, B, C start at 0x10000000, "
  "0x20000000 and 0x30000000, in row-major order. Array, list and search data start at 0x40000000, "
  "0x50000000 and 0x60000000. Random seed is 2026. Array and list are traversed twice. "
  "Linear and binary search use the same sorted data and the same 100 keys. "
  "Initialisation of data is not traced.")
p("Matrix sizes are 64 and 96 rather than thousands, because a full pure-Python trace grows as N cubed. "
  "Each 96 x 96 matrix is 36 KB, so three matrices exceed most simulated capacities.")
h("Expected locality", 2)
table([["Workload", "Expected behaviour"],
       ["matrix_ijk", "A read by rows (good); B read by columns (poor spatial locality)"],
       ["matrix_ikj", "B and C accessed by rows (good spatial locality)"],
       ["array", "Sequential: strong spatial locality"],
       ["list_seq", "Sequential nodes, but larger than array elements"],
       ["list_random", "Shuffled nodes: little spatial locality between nodes"],
       ["linear_search", "Sequential scans repeated over the same data"],
       ["binary_search", "Jumps across data; top levels of the search are reused"]])
summary = pd.read_csv("results/trace_summary.csv")
table([list(summary.columns)] + summary.astype(str).values.tolist())
h("Trace samples", 2)
for name in ("matrix_ijk_64", "list_random_10000"):
    p(name)
    with open(f"trace_samples/{name}_sample.txt") as f:
        story.append(Preformatted("".join(f.readlines()[:8]), S["Code"]))
p("Example: in ijk the first read is A[0] = 0x10000000 and the second is B[0] = 0x20000000. "
  "The next B read is B[1][0] (index 64), i.e. 0x20000000 + 64 x 4 = 0x20000100.")
h("4. Experimental setup")
p("Baseline: 4096 B capacity, 32 B blocks, 4-way, LRU. One parameter is varied at a time: capacity "
  "1, 4, 16, 64 KB; block 16, 32, 64, 128 B; associativity 1, 2, 4, 8, full; policy LRU, FIFO, Random. "
  "Extra policy tests use 1 KB and 16 KB with 2-way, 8-way and full associativity. "
  "All values below are miss rates in percent; hit rate = 100 - miss rate. Hit and miss counts "
  "for every run are in results/results.csv.")
h("5. Results")
for exp, title in [("capacity", "Cache capacity"), ("block", "Block size"),
                   ("assoc", "Associativity"), ("policy", "Replacement policy")]:
    h(title, 2)
    sweep(exp, exp)
h("Cases without the expected improvement", 2)
table([["Case", "Observation"],
       ["linear_search (5000), 16 KB", "Miss rate 1.56% (2-way), 3.76% (8-way), 5.36% (full LRU): more ways was worse"],
       ["Same, fully associative", "Random 2.20% beats LRU 5.36%"],
       ["matrix_ijk (96), 4 KB", "Block 16 B to 128 B changes miss rate only 52.08% to 51.81%"],
       ["list_seq and array", "Capacity 1 KB to 16 KB gives no change"]])
h("6. Discussion")
p("<b>Capacity.</b> matrix_ijk benefits most: at size 64 the miss rate falls from 51.3% (1 KB) to "
  "5.2% (16 KB) and 0.29% (64 KB), because the columns of B and then whole matrices stay resident.")
p("<b>Block size.</b> list_seq changes most in percentage points (50% to 6.25%), because each doubling "
  "puts twice as many sequential nodes in one block. array, linear_search and matrix_ikj also improve "
  "by about 8 times from 16 B to 128 B (in relative terms). list_random and matrix_ijk barely change.")
p("<b>Associativity.</b> It does not always help. It removes most ijk conflict misses when fully "
  "associative at 4 KB (51.3% to 6.4%) because the column stride maps B to only a few sets. 2, 4 and "
  "8 ways are not enough for that. For a cyclic scan slightly larger than the cache (20 KB data, "
  "16 KB cache), LRU evicts exactly the block needed next, so more ways made it worse.")
p("<b>Policy.</b> No single winner. LRU was best for binary_search and matrix_ikj, which reuse recent "
  "blocks. Random was often better for cyclic or column patterns (linear_search, matrix_ijk). "
  "For array and list traversal the difference is very small. Random results use one seed.")
p("<b>Linear vs binary search.</b> At 5000 elements and the baseline, linear search has a lower miss "
  "rate (11.98% against 31.86%) but far more misses (35025 against 368). Miss rate alone does not "
  "measure total cost.")
p("<b>One optimal configuration?</b> No. A large block helps sequential workloads but not random ones, "
  "and the best associativity and policy depend on the access pattern. A large cache lowers misses "
  "but real hardware would pay in hit time, area and power, which this simulator does not model.")
h("7. Conclusion")
p("Access pattern decides which cache parameter matters. Reordering loops (ikj instead of ijk) cut "
  "the miss rate from about 51% to 4% at the baseline with no hardware change.")
SimpleDocTemplate("report.pdf").build(story)
