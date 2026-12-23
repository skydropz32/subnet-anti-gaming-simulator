# Demo script (~2 min)

1. `python3 cli.py --honest` — baseline: fairness gap 0.008, no flags.
2. `python3 cli.py` — same subnet + copier, colluding pair, sybils, lazy miner.
   Point at miner 8: 5.1% quality → 13.4% emission. Gap 0.165.
3. Detectors: validator 5 flagged copying (+1.15), pair (6,7) collusion
   (mutual 0.92, target 8), sybil cluster [9,10].
4. `python3 cli.py --rounds 100 --seed 7` — different seed, same story.
5. Close: stdlib-only, deterministic, tests green; next step = plug in a
   real subnet's scoring function and weight matrix export.
