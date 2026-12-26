"""Workloads. Addresses are recorded while the real algorithm runs:
every element read/write goes through TracedArray, which logs base + index*size."""
import random

SEED = 2026


class Tracer:
    def __init__(self):
        self.trace = []                 # list of (op, address)


class TracedArray:
    def __init__(self, tracer, base, values, elem_size=4):
        self.t, self.base, self.size = tracer, base, elem_size
        self.data = list(values)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, i):
        self.t.trace.append(("R", self.base + i * self.size))
        return self.data[i]

    def __setitem__(self, i, v):
        self.t.trace.append(("W", self.base + i * self.size))
        self.data[i] = v


# ---------- 1. Matrix multiplication (row-major, 4-byte ints) ----------
def matrix(order, n):
    rng, t = random.Random(SEED), Tracer()
    A = TracedArray(t, 0x10000000, [rng.randint(0, 9) for _ in range(n * n)])
    B = TracedArray(t, 0x20000000, [rng.randint(0, 9) for _ in range(n * n)])
    C = TracedArray(t, 0x30000000, [0] * (n * n))   # zeroing is not traced
    if order == "ijk":
        for i in range(n):
            for j in range(n):
                total = 0
                for k in range(n):
                    total += A[i * n + k] * B[k * n + j]
                C[i * n + j] = total
    elif order == "ikj":
        for i in range(n):
            for k in range(n):
                a = A[i * n + k]
                for j in range(n):
                    C[i * n + j] = C[i * n + j] + a * B[k * n + j]
    else:
        raise ValueError(order)
    return t.trace, C.data


# ---------- 2. Array vs linked list traversal ----------
NODE_SIZE = 16                          # value(4) + pad(4) + next pointer(8)


def array_sum(n, passes=2):
    t = Tracer()
    arr = TracedArray(t, 0x40000000, range(n))
    total = 0
    for _ in range(passes):
        for i in range(n):
            total += arr[i]
    return t.trace, total


def linked_list_sum(n, shuffled=True, passes=2):
    """Node k of the list lives in slot[k] of a node pool."""
    t, base = Tracer(), 0x50000000
    slot = list(range(n))
    if shuffled:
        random.Random(SEED).shuffle(slot)
    addr = [base + s * NODE_SIZE for s in slot]
    value = {addr[k]: k for k in range(n)}
    nxt = {addr[k]: (addr[k + 1] if k + 1 < n else None) for k in range(n)}
    total = 0
    for _ in range(passes):
        node = addr[0]
        while node is not None:
            t.trace.append(("R", node))          # read node.value
            total += value[node]
            t.trace.append(("R", node + 8))      # read node.next
            node = nxt[node]
    return t.trace, total


# ---------- 3. Linear vs binary search (same data, same queries) ----------
def _dataset(n, queries):
    rng = random.Random(SEED)
    data = list(range(0, 2 * n, 2))              # sorted even numbers
    return data, [data[rng.randrange(n)] for _ in range(queries)]


def linear_search(n, queries=100):
    data, keys = _dataset(n, queries)
    t = Tracer()
    arr = TracedArray(t, 0x60000000, data)
    found = []
    for key in keys:
        pos = -1
        for i in range(n):
            if arr[i] == key:
                pos = i
                break
        found.append(pos)
    return t.trace, found


def binary_search(n, queries=100):
    data, keys = _dataset(n, queries)
    t = Tracer()
    arr = TracedArray(t, 0x60000000, data)
    found = []
    for key in keys:
        lo, hi, pos = 0, n - 1, -1
        while lo <= hi:
            mid = (lo + hi) // 2
            v = arr[mid]
            if v == key:
                pos = mid
                break
            if v < key:
                lo = mid + 1
            else:
                hi = mid - 1
        found.append(pos)
    return t.trace, found


# name -> (function, input sizes)
WORKLOADS = {
    "matrix_ijk":    (lambda n: matrix("ijk", n), [64, 96]),
    "matrix_ikj":    (lambda n: matrix("ikj", n), [64, 96]),
    "array":         (array_sum, [10000, 50000]),
    "list_seq":      (lambda n: linked_list_sum(n, False), [10000, 50000]),
    "list_random":   (linked_list_sum, [10000, 50000]),
    "linear_search": (linear_search, [5000, 20000]),
    "binary_search": (binary_search, [5000, 20000]),
}
