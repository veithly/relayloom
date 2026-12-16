"""Compile a reusable, single-port relay plan for a balanced team roster.

Participants and channels can be any hashable Python values. No network access.
"""
from collections import deque
from dataclasses import dataclass


class Shortage(ValueError):
    """A Hall witness for *this* batch: fewer channels than requested pairs."""

    def __init__(self, requests, channels):
        self.requests = frozenset(requests)
        self.channels = frozenset(channels)
        super().__init__(f"{len(self.requests)} requests share only "
                         f"{len(self.channels)} possible channels")


def assign(options):
    """Return a system of distinct representatives, or raise Shortage.

    options maps a request to its iterable of acceptable channels. Ordered
    inputs yield reproducible tie breaking. The alternating search is iterative.
    """
    graph = {k: tuple(dict.fromkeys(v)) for k, v in options.items()}
    owner = {}
    chosen = {}
    for root in graph:
        queue = deque([root])
        seen = {root}
        via = {}
        free = False
        while queue and not free:
            job = queue.popleft()
            for ch in graph[job]:
                if ch in via:
                    continue
                via[ch] = job
                if ch not in owner:
                    free = True
                    break
                other = owner[ch]
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
        if not free:
            raise Shortage(seen, via)
        while True:
            job = via[ch]
            old = chosen.get(job)
            owner[ch] = job
            chosen[job] = ch
            if job == root:
                break
            ch = old
    return chosen


@dataclass(frozen=True)
class Plan:
    members: tuple
    layers: tuple

    def rounds(self, origin):
        """Obtain (sender, recipient, channel) triples by round for one origin."""
        pos = self.members.index(origin)
        for k, blocks in enumerate(self.layers):
            block = blocks[pos >> (k+1)]
            if pos & (1 << k):
                yield tuple((b, a, c) for a, b, c in block)
            else:
                yield block


def compile_plan(roster):
    """Compile for all origins; roster order defines the binary hierarchy.

    In each sibling block, entries in matching positions are paired together.
    Failure certifies impossibility for this hierarchy, not for all rosters.
    """
    names = tuple(roster)
    n = len(names)
    if n == 0 or n & (n-1):
        raise ValueError("expected a positive power-of-two team size")
    allowed = {name: dict.fromkeys(roster[name]) for name in names}
    layers = []
    width = 1
    while width < n:
        blocks = []
        for start in range(0, n, 2*width):
            options = {}
            for i in range(start, start+width):
                a, b = names[i], names[i+width]
                options[a, b] = [c for c in allowed[a] if c in allowed[b]]
            chosen = assign(options)
            blocks.append(tuple((a, b, chosen[a, b]) for a, b in options))
        layers.append(tuple(blocks))
        width *= 2
    return Plan(names, tuple(layers))


def replay(roster, origin, rounds):
    """Independently check single-port, channel and causality constraints."""
    allowed = {name: set(channels) for name, channels in roster.items()}
    if origin not in allowed:
        raise ValueError("unknown origin")
    informed = {origin}
    for t, batch in enumerate(rounds):
        callers, new, busy = set(), set(), set()
        for a, b, c in batch:
            if a not in informed or b in informed or b not in allowed:
                raise ValueError(f"invalid direction in round {t}")
            if a in callers or b in new or c in busy:
                raise ValueError(f"collision in round {t}")
            if c not in allowed[a] or c not in allowed[b]:
                raise ValueError(f"incompatible pair in round {t}")
            callers.add(a)
            new.add(b)
            busy.add(c)
        informed.update(new)
    if informed != set(allowed):
        raise ValueError("incomplete relay")
    return True
