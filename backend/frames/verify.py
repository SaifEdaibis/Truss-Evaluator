"""Independent cut-body reference: three whole-frame balances plus a moment at each release."""
from collections import Counter
from math import atan2, cos, degrees, dist, hypot, isclose, radians, sin
import re
from statistics import mean, median, quantiles
from time import perf_counter

import numpy as np

from .generator import POOLS, generate
from .worked import lesson


def reference(frame):
    # Replace each uniform segment by two half-resultants at its endpoints.
    applied = []
    for l in frame.loads:
        sites, value = [l.at], l.value
        if l.end:
            sites.append(l.end)
            value *= dist(frame.points[l.at], frame.points[l.end])/2
        for site in sites:
            applied.append((l.body,site,np.array([value*(a==l.axis) for a in ("x","y","m")])))

    reactions = {}
    for s in frame.supports:
        b, = [b for b,path in frame.bodies.items() if s.joint in path]
        if s.kind in ("pin","fixed"):
            reactions["R"+s.joint+"x"] = b,s.joint,(1,0,0)
            reactions["R"+s.joint+"y"] = b,s.joint,(0,1,0)
            if s.kind=="fixed":
                reactions["M"+s.joint] = b,s.joint,(0,0,1)
        else:
            a = radians(s.surface_deg)
            reactions["R"+s.joint+"n"] = b,s.joint,(-sin(a),cos(a),0)

    def resultant(terms, group, origin):
        net = np.zeros(3)
        for body, at, (x,y,m) in terms:
            if body in group:
                px,py = frame.points[at]
                net += (x,y,m+(px-origin[0])*y-(py-origin[1])*x)
        return net

    cuts = {}
    for cut in frame.pins:
        group = {cut.first}
        for _ in frame.bodies:
            for p in frame.pins:
                if p != cut and group.intersection((p.first,p.second)):
                    group.update((p.first,p.second))
        cuts[cut.at] = group

    def external_equations(terms):
        rows = list(resultant(terms,frame.bodies,(0,0)))
        rows.extend(resultant(terms,group,frame.points[at])[2] for at,group in cuts.items())
        return np.array(rows)
    matrix = np.column_stack([external_equations([r]) for r in reactions.values()])
    solved = np.linalg.solve(matrix, -external_equations(applied))
    values = dict(zip(reactions,solved))
    external = applied + [(body,at,np.array(v)*values[key]) for key,(body,at,v) in reactions.items()]
    assert np.max(np.abs(resultant(external,frame.bodies,(0,0)))) < 1e-8
    interactions = []
    for p in frame.pins:
        at = p.at
        x,y,_ = -resultant(external,cuts[at],frame.points[at])
        values[at+"x"],values[at+"y"] = x,y
        interactions += [(p.first,at,(x,y,0)),(p.second,at,(-x,-y,0))]
    for body in frame.bodies:
        assert np.max(np.abs(resultant(external+interactions,{body},(0,0)))) < 1e-8
    return values


def check_answers(e, answers, expected):
    """Read the presented magnitudes, directions and classifications back against the cut solution."""
    for target, text in zip(e.targets,answers,strict=True):
        at = target.at
        if target.kind == "support":
            keys = [k for k in expected if k.startswith("R"+at) or k == "M"+at]
            components = [expected[k] for k in keys]
            positive = []
            for k in keys:
                if k.endswith("n"):
                    surface = next(s.surface_deg for s in e.frame.supports if s.joint == at)
                    positive.append({0:"up",90:"left",-90:"right",180:"down"}[surface])
                else:
                    positive.append("counterclockwise" if k.startswith("M") else "right" if k.endswith("x") else "up")
        else:
            pin = next(p for p in e.frame.pins if p.at == at)
            sign = 1 if pin.first == target.body else -1
            x,y = (sign*expected[at+a] for a in ("x","y"))
            components,positive = [x,y],["right","up"]
            if target.kind in ("resultant","link"):
                magnitude = float(re.search(r"= ([\d.eE+\-]+) kN",text)[1])
                assert isclose(magnitude,hypot(x,y),rel_tol=5e-5,abs_tol=1e-8)
                if target.kind == "resultant":
                    angle = float(re.search(r"gives ([\d.eE+\-]+)°",text)[1])
                    diff = (angle-degrees(atan2(y,x))+180)%360-180
                    assert abs(diff)<0.006
                else:
                    ends = e.frame.bodies[target.body]
                    other = next(p for p in ends if p != at)
                    px,py = e.frame.points[at]
                    qx,qy = e.frame.points[other]
                    assert ("compression" in text) == (x*(qx-px)+y*(qy-py)>0)
                continue
        opposite = {"up":"down","down":"up","right":"left","left":"right","counterclockwise":"clockwise"}
        for part, v, direction in zip(text.split(", "),components,positive,strict=True):
            mag = float(re.search(r"= ([\d.eE+\-]+) kN",part)[1])
            assert isclose(mag,abs(v),rel_tol=5e-5,abs_tol=1e-8)
            if abs(v)>1e-8:
                assert part.split()[-1] == (direction if v>0 else opposite[direction])


def audit(per_level=204):
    times, counts, rejects = [], Counter(), Counter()
    maximum = 0.
    for level in POOLS:
        for seed in range(per_level):
            start = perf_counter()
            e = generate(seed,level)
            times.append(1000*(perf_counter()-start))
            expected = reference(e.frame)
            assert expected.keys() == e.result.values.keys()
            delta = max(abs(v-expected[k]) for k,v in e.result.values.items())
            assert delta < 1e-8, (seed,level,delta)
            maximum = max(maximum, delta)
            worked = lesson(e)
            check_answers(e,worked["answers"],expected)
            counts[level+"/"+e.family] += 1
            rejects.update(e.rejected)
    return {"successful":sum(counts.values()), "counts":dict(counts), "rejected":dict(rejects),
            "max_difference":maximum, "generation_ms_mean_median_p95":
            [round(t,3) for t in (mean(times),median(times),quantiles(times,n=100)[94])]}


if __name__ == "__main__":
    print(audit())
