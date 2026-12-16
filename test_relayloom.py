import random
import unittest
from itertools import permutations, product

from relayloom import assign, compile_plan, replay, Shortage


class RelayTests(unittest.TestCase):
    def test_exhaustive(self):
        # All bipartite graphs with 1..4 requests and three channels.
        for n in range(1, 5):
            for rows in product(range(8), repeat=n):
                options = {i: [j for j in range(3) if r >> j & 1]
                           for i, r in enumerate(rows)}
                feasible = any(all(c in options[i] for i,c in enumerate(p))
                               for p in permutations(range(3), n))
                try:
                    out = assign(options)
                except Shortage as e:
                    self.assertFalse(feasible)
                    self.assertLess(len(e.channels), len(e.requests))
                    self.assertEqual(e.channels, {c for i in e.requests for c in options[i]})
                else:
                    self.assertTrue(feasible)
                    self.assertEqual(set(out), set(options))
                    self.assertEqual(len(set(out.values())), n)
                    self.assertTrue(all(c in options[i] for i,c in out.items()))

    def test_long_augmenting_path(self):
        # Last job forces a complete re-routing, without Python recursion.
        n = 4000
        opts = {j: [j,j+1] for j in range(n)}
        opts[None] = [0]
        result = assign(opts)
        self.assertEqual(result[None], 0)
        self.assertTrue(all(result[j]==j+1 for j in range(n)))
        self.assertEqual(assign({0:[None,None,1],1:[None]}), {0:1,1:None})

    def test_all_origins(self):
        rng = random.Random(351)
        for depth in range(8):
            n = 1 << depth
            for _ in range(12):
                # Plant a distinct channel for each required pair and add noise.
                roster = {i:[rng.randrange(n) for _ in range(5)] for i in range(n)}
                for i in roster:
                    for k in range(depth):
                        roster[i].append((k,i & ~(1<<k)))
                    rng.shuffle(roster[i])
                plan = compile_plan(roster)
                for origin in roster:
                    batches = list(plan.rounds(origin))
                    self.assertEqual([len(b) for b in batches], [1<<k for k in range(depth)])
                    self.assertTrue(replay(roster, origin, batches))

    def test_reuse(self):
        r = {"a":["red","x"],"b":["red","y"],"c":["red","x"],"d":["red","y"]}
        p = compile_plan(r)
        self.assertEqual(list(p.rounds("a"))[0][0][2], "red")
        self.assertEqual(list(p.rounds("c"))[0][0][2], "red")
        with self.assertRaises(Shortage) as err:
            compile_plan({i: [0] for i in range(4)})
        self.assertEqual(err.exception.channels, {0})
        self.assertEqual(len(err.exception.requests), 2)
        for size in (0,3,7):
            with self.assertRaises(ValueError):
                compile_plan(dict.fromkeys(range(size), []))

    def test_bad_replays(self):
        roster = {x: [0,1] for x in 'abcd'}
        ok = [('a','b',0)]
        for invalid in [
            [ok, [('a','c',0),('b','d',0)]],
            [ok, [('a','c',0),('a','d',1)]],
            [ok, [('a','c',0),('b','c',1)]],
            [[('a','b',0),('b','c',1)], [('a','d',0)]],
            [ok, [('a','c',0),('b','d',2)]],
            [ok], [],
        ]:
            with self.assertRaises(ValueError):
                replay(roster, 'a', invalid)


if __name__ == "__main__":
    unittest.main()
