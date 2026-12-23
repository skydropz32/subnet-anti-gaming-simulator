# Subnet Incentive Anti-Gaming Simulator

Track 2 (incentive-mechanism tooling) for the Bittensor Global Hackathon.
A local, deterministic simulator of a Bittensor-style subnet with built-in
attackers and detectors — so subnet designers can test whether their
incentive mechanism survives gaming **before** deploying on-chain.

**No chain, no keys, no network, no dependencies.** Python 3.10+ stdlib only.

## Setup & run

```bash
cd bittensor-hackathon
python3 cli.py              # attacked scenario (default)
python3 cli.py --honest     # honest baseline
python3 cli.py --rounds 100 --seed 7
python3 -m pytest tests -q  # or run test fns directly, stdlib only
```

## What it models

- **Miners** answer a task; simulator knows ground truth, quality = closeness.
- **Validators** set weights; consensus = stake-weighted aggregation
  (simplified Yuma-like). Emissions: 82% miners by consensus, 18%
  validators by stake × bond (agreement with consensus).
- **Attackers**: weight-copying validator (lags consensus), colluding
  validator clique (boosts a lazy miner), sybil miner clones, lazy miner.

## Detectors

| Attack | Signal |
|---|---|
| Weight copying | corr(weights, lagged consensus) − corr(weights, quality) > 0.25 |
| Collusion | mutual weight corr ≫ quality corr + shared favourite miner |
| Sybil | answer-history correlation > 0.98 |

## Demo result (seed 42, 30 rounds)

- Honest subnet: fairness L1 gap **0.008** (emission ≈ quality).
- Attacked subnet: gap **0.165**; lazy miner 8 takes **13.4%** of miner
  emission on **5.1%** of quality — and every attacker is flagged:
  copier validator 5 (copy_score +1.15), colluding pair (6,7)
  (mutual corr 0.92, target miner 8), sybil cluster [9,10].

## Files

- `simulator.py` — engine + detectors + scenarios
- `cli.py` — demo CLI
- `tests/test_simulator.py` — 6 tests (emissions, each detector, fairness, determinism)
- `PITCH.md` — pitch summary · `DEMO.md` — 2-minute demo script

## Limitations (honest)

Simplified consensus (no clipping/liquid-alpha/bond EMA of real Yuma),
scalar task, quality observable to honest validators with noise. It is a
mechanism-design sandbox, not a chain replica.
