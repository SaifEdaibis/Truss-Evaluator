"""Deterministic exam corpus and comparative local timings: python -m backend.audit_exam."""
from collections import Counter
from statistics import mean, median, quantiles
from time import perf_counter
from math import dist, isclose, pi

from . import advanced, exam
from .audit import verify


def check_axial(t,result,item):
    """Reference areas by subtracting voids; deformation via axial stiffness."""
    data=result["axial_result"]
    s=item["section"]
    b,h,f=s["width"],s["depth"],s["flange"]
    def area(d):
        return {"square":d*d,"circle":pi*(d/2)**2,"rectangle":d*h,
                "tube":pi*((b/2)**2-(b/2-d)**2),
                "square tube":b*h-(b-2*d)*(h-2*d),"rectangular tube":b*h-(b-2*d)*(h-2*d),
                "built-up box":b*h-(b-2*d)*(h-2*f),"I-section":b*h-(b-d)*(h-2*f)}[s["kind"]]
    a=area(data["size_mm"])
    assert isclose(a,data["area_mm2"])
    m=next(m for m in t.members if m.id==data["member"])
    coords={j.id:(j.x,j.y) for j in t.joints}
    length=1000*dist(coords[m.start],coords[m.end])
    n=1000*result["member_forces"][m.id]*data["service_ratio"]
    assert isclose(data["delta_mm"],n/(a*data["modulus_mpa"]/length))
    assert isclose(data["strain"],data["delta_mm"]/length)
    assert isclose(data["stress_mpa"],n/a)
    if design:=data["design"]:
        maximum=max(result["member_forces"][mid] for mid in item["targets"])
        demand=design["factor"]*maximum*1000
        assert isclose(demand/design["limit_mpa"],design["required_mm2"])
        assert a*design["limit_mpa"]>=demand-1e-8
        smaller=data["size_mm"]-design["increment_mm"]
        assert smaller==0 or area(smaller)*design["limit_mpa"]<demand


def main():
    categories=("mixed","reactions","joints","sections","zero_force","materials","transfer","inverse")
    objectives,families,fingerprints,rejections=Counter(),Counter(),Counter(),Counter()
    samples={}
    shapes=set()
    sections=Counter()
    times=[]
    worst=0
    for level in exam.LEVEL:
        for category in categories:
            for seed in range(90):
                start=perf_counter()
                try:
                    t,r,item=exam.generate(seed,level,category,rejections)
                except Exception as e:
                    raise RuntimeError(f"v3.{seed}.{level}.{category}: {dict(rejections)}") from e
                times.append((perf_counter()-start)*1000)
                worst=max(worst,verify(t,r))
                if item["section"]:
                    check_axial(t,r,item)
                options=advanced.exterior_options(t)
                for l in t.loads:
                    magnitude=abs(l.fx)+abs(l.fy)
                    assert (l.fx/magnitude,l.fy/magnitude) in options.get(l.joint,[])
                if item["beam"]:
                    left,right=t.loads
                    b=item["beam"]
                    assert abs(left.fy+right.fy+b["udl"]*b["span"]+b["point"])<1e-8
                    assert abs(right.fy*b["span"]+b["udl"]*b["span"]**2/2+b["point"]*b["station"])<1e-8
                objectives[item["objective"]]+=1
                families[item["family"]]+=1
                fingerprints[item["fingerprint"]]+=1
                shapes.add(item["geometry_key"])
                if item["section"]:
                    sections[item["section"]["kind"]]+=1
                samples.setdefault(item["objective"],f"v3.{seed}.{level}.{category}")
    assert set(objectives)==set(exam.TASKS)
    print("accepted",len(times),"rejected",dict(rejections),"worst force difference",worst)
    print("objectives",dict(objectives),"families",dict(families))
    print("fingerprints",len(fingerprints),"mean/median/p95 ms",mean(times),median(times),quantiles(times,n=100)[94])
    print("gallery",samples)
    print("normalized shapes",len(shapes),"section coverage",dict(sections))
    for version in ("v2","v3"):
        start=perf_counter()
        for seed in range(240):
            if version=="v2": advanced.generate(seed,"medium","warren","joints")
            else: exam.generate(seed,"medium","joints")
        print(version,"medium joints mean ms",1000*(perf_counter()-start)/240)


if __name__=="__main__":
    main()
