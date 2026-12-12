"""Run python -m backend.audit_v2 for the stratified phase 2 audit."""
from collections import Counter
from statistics import mean,median,quantiles
from time import perf_counter
from random import Random
from .advanced import FAMILIES_V2, generate, exterior_options, signature
from .audit import verify
from .equilibrium import _assemble
from .generator import FAMILIES, generate_solved
from .truss import validate_truss
from .worked import _solution_steps
import numpy as np


def main():
    worst=residual=moment=condition=force=0
    times=[]
    configs=Counter()
    features=Counter()
    errors=[]
    for family in FAMILIES_V2:
        rejected, geometries=Counter(),set()
        accepted=0
        for level in ("easy","medium","hard"):
            for seed in range(240):
                task=("joints","sections","reactions","zero_force","mixed")[seed%5]
                start=perf_counter()
                try:
                    t,result=generate(seed,level,family,task,rejected)
                except RuntimeError:
                    errors.append((family,level,seed,task))
                    continue
                times.append((perf_counter()-start)*1000)
                worst=max(worst,verify(t,result))
                residual=max(residual,result["checks"]["max_joint_residual"])
                moment=max(moment,abs(result["checks"]["global_moment"]))
                force=max(force,abs(result["checks"]["global_fx"]),abs(result["checks"]["global_fy"]))
                condition=max(condition,float(np.linalg.cond(_assemble(t)[0])))
                eligible=exterior_options(t)
                for l in t.loads:
                    mag=abs(l.fx)+abs(l.fy)
                    assert (l.fx/mag,l.fy/mag) in eligible[l.joint]
                for step in result["steps"]:
                    for key,value in step.get("values",{}).items():
                        if key in result["member_forces"]:
                            assert abs(result["member_forces"][key]-value)<1e-8
                geometries.add(signature(t))
                configs[t.supports[1].kind,t.supports[1].surface_deg]+=1
                points={j.id:j for j in t.joints}
                p,b=(points[s.joint] for s in t.supports)
                features["offset elevations"]+=p.y!=b.y
                features["vertically aligned"]+=p.x==b.x
                xs=[j.x for j in t.joints]
                features["double overhang"]+=min(xs)<min(p.x,b.x) and max(xs)>max(p.x,b.x)
                features["load beyond support span"]+=any(points[l.joint].x<min(p.x,b.x) or points[l.joint].x>max(p.x,b.x) for l in t.loads)
                features["multiple rule steps"]+=sum(s["title"].startswith("Zero-force rule") for s in result["steps"])>1
                features["two cuts"]+=sum("section" in s for s in result["steps"])==2
                accepted+=1
        print(family,accepted,len(geometries),dict(rejected),flush=True)
    print("exhaustions",len(errors),errors[:8],"contacts",configs)
    print("observed problem characteristics",features)
    print("max disagreement, joint residual, global moment",worst,residual,moment)
    print("max global force residual, 2-norm condition number",force,condition)
    print("mean, median, p95 ms",mean(times),median(times),quantiles(times,n=100)[94])
    assert not errors
    sample_sessions()


def sample_sessions():
    """Replay a fixed stream of fresh requests with the browser's recent-history policy."""
    for retries in (0, 3):
        rng = Random(1701)
        recent, families = [], Counter()
        repeated = draws = 0
        for _ in range(1000):
            for attempt in range(retries + 1):
                seed = rng.getrandbits(32)
                family = Random(seed).choice(FAMILIES_V2)
                t, _result = generate(seed, "medium", family, "joints")
                key = signature(t)
                draws += 1
                if key not in recent:
                    break
            repeated += key in recent
            families[family] += 1
            recent = recent[-11:] + [key]
        print("fresh requests: retries, draws, recent repeats, families", retries, draws, repeated, dict(families))

    samples = {key: [] for key in ("v1", "v2", "validate", "linear solve", "worked joints")}
    def timed(key, fn, *args):
        start = perf_counter()
        value = fn(*args)
        samples[key].append(1000 * (perf_counter() - start))
        return value
    for seed in range(240):
        family, level = FAMILIES[seed % len(FAMILIES)], ("easy", "medium", "hard")[seed % 3]
        timed("v1", generate_solved, seed, level, family, False, "joints")
        t, solution = timed("v2", generate, seed, level, family, "joints")
        timed("validate", validate_truss, t)
        matrix, rhs, _ = _assemble(t)
        timed("linear solve", np.linalg.solve, matrix, rhs)
        timed("worked joints", _solution_steps, t, solution["member_forces"], solution["reactions"])
    for operation, times in samples.items():
        print(operation, "mean/median/p95 ms", mean(times), median(times), quantiles(times,n=100)[94])

if __name__=="__main__":
    main()
