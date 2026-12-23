import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from simulator import (default_scenario, Subnet, Miner, Validator,
                       detect_copying, detect_collusion, detect_sybil, fairness)

def test_emissions_sum_to_one():
    sub=default_scenario(); sub.run(10)
    for r in sub.rounds:
        assert abs(sum(r.miner_emission)+sum(r.validator_emission)-1.0)<1e-6

def test_copying_validator_flagged():
    sub=default_scenario(); sub.run(40)
    d=detect_copying(sub)
    assert d[5]["flagged"], d
    assert not d[0]["flagged"], d

def test_collusion_pair_flagged():
    sub=default_scenario(); sub.run(40)
    pairs=[tuple(c["pair"]) for c in detect_collusion(sub)]
    assert (6,7) in pairs, pairs

def test_sybil_cluster_found():
    sub=default_scenario(); sub.run(20)
    assert [9,10] in detect_sybil(sub)

def test_honest_subnet_fairer_than_attacked():
    honest=Subnet([Miner(i,0.6+0.04*i) for i in range(8)],
                  [Validator(i,100.0) for i in range(5)],seed=7)
    honest.run(40)
    attacked=default_scenario(7); attacked.run(40)
    assert fairness(honest)["l1_gap"] < fairness(attacked)["l1_gap"]

def test_deterministic():
    a=default_scenario(3); a.run(5)
    b=default_scenario(3); b.run(5)
    assert a.rounds[-1].consensus==b.rounds[-1].consensus
