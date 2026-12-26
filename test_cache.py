"""Hand-checkable tests: python test_cache.py"""
from simulator import Cache, simulate
from workloads import matrix, linear_search, binary_search

# address decomposition: 1024 B, 32 B blocks, 4-way -> 8 sets
assert Cache(1024, 32, 4).decompose(0x1234) == (18, 1, 20)

# direct mapped conflict: 0 and 64 share a line in a 64 B cache
assert simulate([0, 64, 0, 64], 64, 16, 1)["hits"] == 0
assert simulate([0, 64, 0, 64], 64, 16, 2)["hits"] == 2

# LRU vs FIFO, 2 lines, blocks A B A C A
seq = [0, 16, 0, 32, 0]
assert simulate(seq, 32, 16, "full", "LRU")["hits"] == 2
assert simulate(seq, 32, 16, "full", "FIFO")["hits"] == 1

# spatial locality: 16 ints, 16 B blocks -> 4 misses
assert simulate([0x1000 + 4 * i for i in range(16)], 1024, 16, 1)["misses"] == 4

# workloads compute correct answers
assert matrix("ijk", 8)[1] == matrix("ikj", 8)[1]
assert linear_search(500, 20)[1] == binary_search(500, 20)[1]
print("All tests passed")
