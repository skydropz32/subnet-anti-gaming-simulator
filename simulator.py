"""Local Bittensor-style subnet simulator + incentive anti-gaming harness.

Stdlib only. No network, no keys, no chain. Deterministic with a seed.

Model (simplified Yuma-like consensus):
- Miners answer a task; ground truth is known to the simulator only.
- Honest miners: quality ~ skill + noise.
- Validators score miners (weights), then consensus = stake-weighted
  median-ish aggregation (here: stake-weighted mean trimmed by bond).
- Emissions split: miners by consensus score, validators by bond
  (agreement with consensus) x stake.
- Attackers: weight-copying validator (copies leader weights with lag),
  colluding validator clique (boosts a chosen miner), sybil miners
  (many low-skill clones), lazy miner (random answers).

Detection:
- Copying: correlation of a validator's weight vector with the previous
  round's consensus / leader, minus correlation with ground-truth quality.
- Collusion: validators whose weights mutually correlate far above their
  correlation with quality, and who jointly over-weight one miner.
- Sybil: miner cluster with near-identical answer vectors.
"""
from __future__ import annotations
import math, random
from dataclasses import dataclass, field

def _corr(a, b):
    n=len(a)
    if n==0: return 0.0
    ma,mb=sum(a)/n,sum(b)/n
    da=[x-ma for x in a]; db=[x-mb for x in b]
    den=math.sqrt(sum(x*x for x in da)*sum(x*x for x in db))
    return 0.0 if den==0 else sum(x*y for x,y in zip(da,db))/den

def _norm(v):
    s=sum(max(0.0,x) for x in v)
    return [max(0.0,x)/s for x in v] if s>0 else [1.0/len(v)]*len(v)

@dataclass
class Miner:
    uid:int; skill:float; kind:str="honest"  # honest|lazy|sybil
    answers:list=field(default_factory=list)
    def answer(self,rng,truth):
        if self.kind=="lazy":
            return rng.random()
        # answer in [0,1], closer to truth with higher skill
        noise=rng.gauss(0,0.35*(1-self.skill)+0.02)
        return min(1.0,max(0.0,truth+noise))

@dataclass
class Validator:
    uid:int; stake:float; kind:str="honest"  # honest|copy|collude
    target:int|None=None
    weights:list=field(default_factory=list)
    history:list=field(default_factory=list)

@dataclass
class Round:
    quality:list; consensus:list; miner_emission:list
    validator_emission:list; weights:dict

class Subnet:
    def __init__(self,miners,validators,seed=42):
        self.miners=miners; self.validators=validators
        self.rng=random.Random(seed); self.rounds=[]
        self.prev_consensus=None; self.prev_weights={}
    def step(self):
        rng=self.rng; truth=rng.random()
        answers=[m.answer(rng,truth) for m in self.miners]
        syb=[i for i,m in enumerate(self.miners) if m.kind=="sybil"]
        for i in syb[1:]: answers[i]=answers[syb[0]]
        quality=[max(0.0,1-abs(a-truth)*2) for a in answers]
        for m,a in zip(self.miners,answers): m.answers.append(a)
        weights={}
        for v in self.validators:
            if v.kind=="copy" and self.prev_consensus is not None:
                w=[x+rng.gauss(0,0.002) for x in self.prev_consensus]
            elif v.kind=="collude":
                w=[q*(0.3+0.7*rng.random()) for q in quality]
                if v.target is not None: w[v.target]+=2.0
            else:
                # honest: observes quality with noise
                w=[max(0.0,q+rng.gauss(0,0.08)) for q in quality]
            v.weights=_norm(w); weights[v.uid]=v.weights
            v.history.append(v.weights)
        # stake-weighted consensus
        tot=sum(v.stake for v in self.validators)
        consensus=[sum(v.stake*v.weights[i] for v in self.validators)/tot
                   for i in range(len(self.miners))]
        consensus=_norm(consensus)
        # emissions: 82% miners / 18% validators (illustrative split)
        miner_em=[0.82*c for c in consensus]
        bonds=[]
        for v in self.validators:
            agree=_corr(v.weights,consensus)
            bonds.append(v.stake*max(0.0,agree)**2)
        nb=_norm(bonds) if sum(bonds)>0 else bonds
        val_em=[0.18*b for b in nb]
        r=Round(quality,consensus,miner_em,val_em,weights)
        self.rounds.append(r); self.prev_consensus=consensus
        self.prev_weights=weights
        return r
    def run(self,n=30):
        for _ in range(n): self.step()
        return self.rounds

# --- detection ---------------------------------------------------------
def detect_copying(subnet):
    """Flag validators tracking lagged consensus better than quality."""
    out={}
    for v in subnet.validators:
        lag=[]; qual=[]
        for t in range(1,len(subnet.rounds)):
            lag.append(_corr(v.history[t],subnet.rounds[t-1].consensus))
            qual.append(_corr(v.history[t],subnet.rounds[t].quality))
        score=(sum(lag)/len(lag)-sum(qual)/len(qual)) if lag else 0.0
        out[v.uid]={"copy_score":round(score,3),"flagged":score>0.25}
    return out

def detect_collusion(subnet):
    """Flag validator pairs mutually correlated >> quality correlation,
    jointly overweighting the same miner."""
    out=[]
    vs=subnet.validators
    for i in range(len(vs)):
        for j in range(i+1,len(vs)):
            a,b=vs[i],vs[j]
            mutual=[_corr(a.history[t],b.history[t]) for t in range(len(subnet.rounds))]
            qa=[_corr(a.history[t],subnet.rounds[t].quality) for t in range(len(subnet.rounds))]
            m=sum(mutual)/len(mutual); q=sum(qa)/len(qa)
            # shared favourite miner
            fav_a=max(range(len(subnet.miners)),key=lambda k:sum(h[k] for h in a.history))
            fav_b=max(range(len(subnet.miners)),key=lambda k:sum(h[k] for h in b.history))
            if m-q>0.35 and fav_a==fav_b:
                out.append({"pair":(a.uid,b.uid),"mutual":round(m,3),
                            "quality_corr":round(q,3),"target_miner":fav_a})
    return out

def detect_sybil(subnet,threshold=0.98):
    """Miner clusters with near-identical answer histories."""
    out=[]; seen=set()
    for i,m in enumerate(subnet.miners):
        if i in seen: continue
        cluster=[i]
        for j in range(i+1,len(subnet.miners)):
            if _corr(m.answers,subnet.miners[j].answers)>threshold:
                cluster.append(j); seen.add(j)
        if len(cluster)>1: out.append(cluster)
    return out

def fairness(subnet):
    """Emission share vs true quality share (lower gap = fairer)."""
    q=[0.0]*len(subnet.miners); e=[0.0]*len(subnet.miners)
    for r in subnet.rounds:
        for i in range(len(q)): q[i]+=r.quality[i]; e[i]+=r.miner_emission[i]
    qn,en=_norm(q),_norm(e)
    return {"quality_share":[round(x,3) for x in qn],
            "emission_share":[round(x,3) for x in en],
            "l1_gap":round(sum(abs(a-b) for a,b in zip(qn,en)),3)}

def default_scenario(seed=42):
    rng=random.Random(seed)
    miners=[Miner(i,skill=0.55+0.4*rng.random()) for i in range(8)]
    miners.append(Miner(8,skill=0.1,kind="lazy"))
    # sybil clones share answers via identical skill+seed trick in demo:
    miners += [Miner(9,0.5,"sybil"),Miner(10,0.5,"sybil")]
    validators=[Validator(i,stake=100.0) for i in range(5)]
    validators.append(Validator(5,stake=80.0,kind="copy"))
    validators.append(Validator(6,stake=120.0,kind="collude",target=8))
    validators.append(Validator(7,stake=120.0,kind="collude",target=8))
    return Subnet(miners,validators,seed=seed)
