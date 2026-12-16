# Relayloom

Build an offline relay plan for a balanced team. Each participant has a list of
supported channels. A round uses each caller and each channel at most once.
Only people informed before the round can pass the message along. Compile once,
then select **any origin** and obtain a schedule in the minimum possible
number of rounds. The library never sends anything itself.

Python 3.9+, standard library only. Copy `relayloom.py` beside your program.

```python
>>> from relayloom import compile_plan, replay, assign, Shortage
>>> team = {"Ada":["red","x"], "Bo":["red","y"],
...         "Cy":["red","x"], "Dee":["red","y"]}
>>> plan = compile_plan(team)
>>> list(plan.rounds("Dee"))
[(('Dee', 'Cy', 'red'),), (('Cy', 'Ada', 'red'), ('Dee', 'Bo', 'y'))]
>>> all(replay(team, root, plan.rounds(root)) for root in team)
True
>>> assign({"job1": ["x","y"], "job2": ["x"]})
{'job1': 'y', 'job2': 'x'}
>>> try:
...     assign({"p":[7], "q":[7], "r":[8]})
... except Shortage as e:
...     print(sorted(e.requests), sorted(e.channels))
['p', 'q'] [7]

```

## How it works

Roster insertion order fixes a complete binary tree with a positive power of
two leaves. At level k, pair corresponding entries across each pair of
neighboring blocks of size 2^k. Each such batch gets its own channel matching.
For a fixed origin only one batch per level is active: the informed block
doubles each round. Its direction depends on the origin. This permits reuse
between inactive batches and between rounds. Doubling is optimal because
each informed person can reach at most one new person in a round.

The iterative augmenting-path matcher is exact for each batch. On failure,
`Shortage.requests` names a subset of pairs with too few available channels,
and `Shortage.channels` is their entire neighborhood. This certifies
impossibility for that fixed pairing, not for all permutations of the team.
Try a different order or add channels. The matcher also works independently
on arbitrary request-to-options mappings, taking O(r(E+r)) worst-case time
and O(E+r) space for r requests and E incidences. Use ordered channel lists
for reproducible tie breaking. Use reusable iterables when replaying a plan.

## Tests

```sh
python -m unittest -q
python -m doctest README.md
```

The tests compare 4,680 small graphs to exhaustive search, reroute a
4,001-request chain, replay 3,060 all-origin schedules, and reject malformed
rounds. MIT licensed.
