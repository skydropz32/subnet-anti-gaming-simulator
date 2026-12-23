#!/usr/bin/env python3
"""CLI demo: python3 cli.py [--rounds N] [--seed S] [--honest]"""
import argparse
from simulator import (default_scenario, Subnet, Miner, Validator,
                       detect_copying, detect_collusion, detect_sybil, fairness)

def main():
    p=argparse.ArgumentParser(description="Subnet incentive anti-gaming simulator")
    p.add_argument("--rounds",type=int,default=30)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--honest",action="store_true",help="no attackers baseline")
    a=p.parse_args()
    if a.honest:
        sub=Subnet([Miner(i,0.6+0.04*i) for i in range(8)],
                   [Validator(i,100.0) for i in range(5)],seed=a.seed)
    else:
        sub=default_scenario(a.seed)
    sub.run(a.rounds)
    print(f"rounds={a.rounds} miners={len(sub.miners)} validators={len(sub.validators)}")
    f=fairness(sub)
    print("miner quality_share :",f["quality_share"])
    print("miner emission_share:",f["emission_share"])
    print("fairness L1 gap     :",f["l1_gap"],"(lower=fairer)")
    print("\nweight-copying detection:")
    for uid,d in detect_copying(sub).items():
        print(f"  validator {uid}: copy_score={d['copy_score']:+.3f} flagged={d['flagged']}")
    print("\ncollusion detection:")
    col=detect_collusion(sub)
    print(" ",col if col else "none")
    print("\nsybil clusters:",detect_sybil(sub) or "none")

if __name__=="__main__":
    main()
