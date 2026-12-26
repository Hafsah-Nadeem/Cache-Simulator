"""Configurable cache simulator (byte addressed, write-allocate).

Example:
  python simulator.py traces/matrix_ijk_64.txt --capacity 4096 --block 32 --assoc 4 --policy LRU
"""
import argparse
import random

POLICIES = ("LRU", "FIFO", "RANDOM")


class Cache:
    def __init__(self, capacity, block_size, associativity, policy="LRU", seed=42):
        """associativity: 1 = direct mapped, 'full' = fully associative, else N-way."""
        for name, v in (("capacity", capacity), ("block_size", block_size)):
            if v <= 0 or v & (v - 1):
                raise ValueError(f"{name} must be a power of two")
        if capacity % block_size:
            raise ValueError("capacity must be a multiple of block size")
        self.num_blocks = capacity // block_size
        ways = self.num_blocks if associativity == "full" else int(associativity)
        if ways < 1 or ways > self.num_blocks or self.num_blocks % ways:
            raise ValueError("invalid associativity for this capacity/block size")
        policy = policy.upper()
        if policy not in POLICIES:
            raise ValueError("policy must be LRU, FIFO or RANDOM")
        self.capacity, self.block_size, self.ways, self.policy = capacity, block_size, ways, policy
        self.num_sets = self.num_blocks // ways
        self.rng = random.Random(seed)          # fixed seed -> reproducible
        # LRU/FIFO: each set is a dict; insertion order = eviction order.
        self.sets = [dict() for _ in range(self.num_sets)]
        # RANDOM: list of resident tags so a victim can be picked in O(1).
        self.slots = [[] for _ in range(self.num_sets)]
        self.accesses = self.hits = self.misses = self.compulsory = 0
        self.seen_blocks = set()

    def decompose(self, address):
        """Return (tag, set index, block offset)."""
        block = address // self.block_size
        return block // self.num_sets, block % self.num_sets, address % self.block_size

    def access(self, address):
        """Simulate one access. Returns True on hit, False on miss."""
        tag, index, _ = self.decompose(address)
        lines = self.sets[index]
        self.accesses += 1
        if tag in lines:
            self.hits += 1
            if self.policy == "LRU":            # move to most-recently-used end
                del lines[tag]
                lines[tag] = None
            return True
        self.misses += 1
        block = address // self.block_size
        if block not in self.seen_blocks:       # first ever touch = cold miss
            self.seen_blocks.add(block)
            self.compulsory += 1
        if self.policy == "RANDOM":
            slots = self.slots[index]
            if len(slots) < self.ways:
                slots.append(tag)
            else:
                i = self.rng.randrange(self.ways)
                del lines[slots[i]]
                slots[i] = tag
        elif len(lines) == self.ways:
            del lines[next(iter(lines))]        # oldest (FIFO) / least recent (LRU)
        lines[tag] = None
        return False

    def stats(self):
        n = self.accesses or 1
        return {"accesses": self.accesses, "hits": self.hits, "misses": self.misses,
                "hit_rate": self.hits / n, "miss_rate": self.misses / n,
                "compulsory_misses": self.compulsory}


def read_trace(filename):
    """Lines look like 'R 0x1000' / 'W 0x1000'; a bare '0x1000' also works."""
    with open(filename) as f:
        return [int(line.split()[-1], 16) for line in f if line.strip()]


def simulate(addresses, capacity, block_size, associativity, policy="LRU", seed=42):
    cache = Cache(capacity, block_size, associativity, policy, seed)
    access = cache.access
    for a in addresses:
        access(a)
    return cache.stats()


def main():
    p = argparse.ArgumentParser(description="Cache simulator")
    p.add_argument("trace")
    p.add_argument("--capacity", type=int, default=4096, help="bytes")
    p.add_argument("--block", type=int, default=32, help="bytes")
    p.add_argument("--assoc", default="4", help="1, 2, 4, 8 or full")
    p.add_argument("--policy", default="LRU", help="LRU, FIFO, RANDOM")
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    assoc = "full" if a.assoc == "full" else int(a.assoc)
    s = simulate(read_trace(a.trace), a.capacity, a.block, assoc, a.policy, a.seed)
    print(f"Total memory accesses : {s['accesses']}")
    print(f"Cache hits            : {s['hits']}")
    print(f"Cache misses          : {s['misses']}")
    print(f"Hit rate              : {s['hit_rate']:.4f}")
    print(f"Miss rate             : {s['miss_rate']:.4f}")
    print(f"Compulsory misses     : {s['compulsory_misses']}")


if __name__ == "__main__":
    main()
