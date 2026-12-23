# Pitch

Subnet owners design incentive mechanisms blind: weight-copying, collusion
and sybils only show up after real TAO is at stake. We built a local,
deterministic subnet simulator with those attackers built in and detectors
for each — run your mechanism against them in seconds, no chain, no keys,
no dependencies. In our demo a colluding pair pushes a lazy miner from
5.1% of quality to 13.4% of emissions; the harness flags the copier, the
colluding pair and the sybil cluster, and quantifies fairness as one number
(L1 gap: 0.008 honest vs 0.165 attacked). Mechanism design you can test
before you deploy.
