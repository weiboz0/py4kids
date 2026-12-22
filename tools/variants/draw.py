"""The generators' sampler (design 018 D2).

Everything is built on `getrandbits` of a `random.Random` seeded with an integer, and golden vectors
pin the first outputs, so a Python change that altered them fails a test instead of silently
redrawing every variant. The confined child imports this file alone: it uses only the standard
library.
"""

import random
from collections.abc import Sequence


class Draw:
    def __init__(self, seed: int):
        self._bits = random.Random(seed).getrandbits

    def below(self, n: int) -> int:
        """A whole number r with 0 <= r < n, by rejection."""
        if n < 1:
            raise ValueError(f"below({n}): n must be at least 1")
        size = n.bit_length()
        value = self._bits(size)
        while value >= n:
            value = self._bits(size)
        return value

    def pick(self, sequence: Sequence):
        """One element of an ordered sequence (never a set, whose order is not fixed)."""
        return sequence[self.below(len(sequence))]

    def bits(self, k: int) -> int:
        """A whole number of `k` random bits."""
        return self._bits(k)
