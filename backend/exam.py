"""Version 3 items. Select the learning objective before drawing the structure."""
from dataclasses import asdict, dataclass, replace
from itertools import combinations
from hashlib import sha256
from math import hypot
from random import Random

from . import advanced
from .beam import Beam
from .materials import Section, axial, tensile_design
from .model import InvalidTruss, Joint, Load, Member, Support, Truss
from .truss import solve_truss
from .worked import _section_solution_steps


@dataclass(frozen=True)
class Task:
    category: str
    demand: int
    families: tuple[str, ...]


BRIDGES = ("warren","pratt","bowstring")
ROOFS = ("gable","diamond","polygonal")
TASKS = {
    "balance": Task("reactions",1,BRIDGES),
    "wall": Task("reactions",2,("cantilever",)),
    "incline": Task("reactions",3,("overhang","gable")),
    "hinge": Task("reactions",4,("portal",)),
    "joint": Task("joints",1,BRIDGES+ROOFS),
    "equal loads": Task("joints",2,("tower","warren")),
    "crossing": Task("joints",3,("crossing",)),
    "cut": Task("sections",2,BRIDGES+("inverted","cantilever")),
    "two cuts": Task("sections",4,("pratt","diamond","bowstring")),
    "local zero": Task("zero_force",1,ROOFS+("tower",)),
    "successive zero": Task("zero_force",3,("cantilever",)),
    "elastic": Task("materials",2,BRIDGES+("tower",)),
    "size": Task("materials",3,ROOFS+("pratt",)),
    "shared size": Task("materials",4,BRIDGES),
    "beam": Task("transfer",2,("pratt","howe")),
    "beam and sizing": Task("transfer",4,("pratt","howe")),
    "inverse reaction": Task("inverse",2,("cantilever","warren")),
    "inverse member": Task("inverse",4,("tower","pratt")),
}
LEVEL = {"easy":1,"medium":2,"hard":4}


def compatible(level, category):
    pool=[key for key,t in TASKS.items() if category=="mixed" or t.category==category]
    distance=min(abs(TASKS[k].demand-LEVEL[level]) for k in pool)
    return [k for k in pool if abs(TASKS[k].demand-LEVEL[level])<=max(1,distance)]


def frame(rng, family, panels):
    if family not in ("portal","tower"):
        return advanced.geometry(rng,family,panels)
    run, rise = rng.choice((2,3,4)), rng.choice((3,4))
    if family=="portal":
        coords=[(0,0),(0,rise),(run,rise+1),(2*run,rise),(2*run,0)]
        edges=[(0,1),(1,2),(0,2),(2,3),(3,4),(2,4)]
    else:
        coords,edges=[],[(0,1)]
        for i in range(panels+1):
            radius=run-i*0.5
            coords.extend([(-radius,i*rise),(radius,i*rise)])
            if i:
                a=2*i
                edges.extend([(a-2,a),(a-1,a+1),(a,a+1),(a-2,a+1) if i%2 else (a-1,a)])
    js=tuple(Joint(chr(65+i),x,y) for i,(x,y) in enumerate(coords))
    bars=tuple(Member(f"M{i}",js[a].id,js[b].id) for i,(a,b) in enumerate(edges,1))
    return Truss(js,bars,(),(),family.title()+(" crane" if family=="portal" else " truss"))


def configure(rng, key, family, level):
    if key=="successive zero":
        # An unloaded triangular extension first releases its two tip bars,
        # leaving a two-bar joint at the upper end of the loaded bay.
        w,h=rng.choice((3,4)),rng.choice((3,4))
        coords=((0,0),(0,h),(w,0),(w,h),(w+rng.choice((2,3)),h/2))
        joints=tuple(Joint(chr(65+i),x,y) for i,(x,y) in enumerate(coords))
        edges=("AB","AC","BC","BD","CD","CE","DE")
        return Truss(joints,tuple(Member(e,*e) for e in edges),
                     (Support("A","pin",-90),Support("B","rocker",-90)),
                     (Load("C",0,rng.choice((6,8,12))),),"Cantilever with tip extension"),None
    panels=rng.choice((2,3)) if family not in ("diamond","crossing","tower") else 3
    t=frame(rng,family,panels)
    if family=="portal":
        supports=(Support("A","pin",0),Support("E","pin",0))
    elif family=="tower":
        supports=(Support("A","pin",0),Support("B","roller",0))
    elif key=="incline":
        supports=advanced.supports(rng,t,family,"hard")
        if supports[1].surface_deg % 90 == 0:
            raise InvalidTruss("Inclined bearing required")
    else:
        conventional=key in ("beam","beam and sizing","balance","elastic")
        if conventional:
            feet=sorted(advanced.contacts(t,0),key=lambda j:j.x)
            supports=(Support(feet[0].id,"pin",0),Support(feet[-1].id,"roller",0))
        else:
            supports=advanced.supports(rng,t,family,level)
    t=replace(t,supports=supports)
    beam=None
    if key.startswith("beam"):
        options=advanced.exterior_options(t)
        seats=sorted((j for j in t.joints if (0,-1) in options.get(j.id,())),key=lambda j:j.x)
        pairs=[(a,b) for a,b in combinations(seats,2) if a.y==b.y and b.x-a.x>=2]
        if not pairs:
            raise InvalidTruss("No clear beam seats")
        a,b=rng.choice(pairs)
        span=b.x-a.x
        kind=rng.choice(("uniform","point","combined"))
        beam=Beam(a.id,b.id,span,rng.choice((2,4,6)) if kind!="point" else 0,
                  rng.choice((8,12,16)) if kind!="uniform" else 0,span*rng.choice((.25,.5,.75)))
        loads=tuple(Load(j.id,0,-v) for j,v in zip((a,b),beam.reactions()))
    elif family=="portal":
        loads=(Load("C",0,-rng.choice((8,12,16))),Load("B",rng.choice((4,6)),0))
    else:
        loads=advanced.exterior_loads(rng,t,"medium" if key=="equal loads" else level)
        if key=="equal loads":
            if len(loads)<2:
                raise InvalidTruss("Two distinct load sites required")
            p=rng.choice((6,8,12))
            loads=tuple(Load(l.joint,p*(l.fx>0)-p*(l.fx<0),p*(l.fy>0)-p*(l.fy<0)) for l in loads)
        if key.startswith("inverse"):
            loads=loads[:1]
    return replace(t,loads=loads),beam


def invert(t, key, rng):
    load=t.loads[0]
    magnitude=abs(load.fx)+abs(load.fy)
    unit=replace(load,fx=load.fx/magnitude,fy=load.fy/magnitude)
    unit_result=solve_truss(replace(t,loads=(unit,)))
    field="reactions" if key=="inverse reaction" else "member_forces"
    eligible=[(k,v) for k,v in unit_result[field].items() if .3<abs(v)<2.5 and abs(abs(v)-1)>.03]
    if not eligible:
        raise InvalidTruss("No useful load influence coefficient")
    target,c=rng.choice(eligible)
    measured=rng.choice((8,12,16))*(1 if c>0 else -1)
    p=measured/c
    return replace(t,loads=(replace(unit,fx=unit.fx*p,fy=unit.fy*p),)),(target,c,measured,p,unit_result)


def material_part(rng,t,result,key,targets,parts,steps):
    elastic=key=="elastic"
    choices=("rectangle","square","circle","tube","square tube","rectangular tube","built-up box","I-section")
    shape=rng.choice(choices)
    b=rng.choice((60,80,100))
    h=b if shape=="square tube" else rng.choice((80,100,120))
    section=Section(shape,b,h,4)
    material,E,limit=rng.choice((("steel",200000,250),("aluminium",70000,150),("timber",11000,16))
                                  if shape in ("rectangle","square","built-up box") else
                                  (("steel",200000,250),("aluminium",70000,150)))
    variable=section.variable
    increment=1 if variable.endswith("thickness") else 5
    given=increment*(rng.choice((2,3,4)) if variable.endswith("thickness") else rng.choice((5,6,7)))
    forces={m:result["member_forces"][m] for m in targets}
    names={m.id:m.start+m.end for m in t.members}
    if elastic:
        area=section.area(given)
        size=given
        design_data=None
    else:
        factor=rng.choice((1.25,1.5,2))
        try:
            gov,required,size,area,previous=tensile_design(forces,factor,limit,section,increment)
        except ValueError as e:
            raise InvalidTruss("No feasible tensile section") from e
        criterion="allowable tensile stress" if material=="timber" else "tensile yield stress"
        parts.append(f"Use {'a common' if len(targets)>1 else 'a'} {material} {shape} for "+", ".join(names[m] for m in targets)+
                     f". With load factor {factor:g} and {criterion} {limit} MPa, find the minimum area and smallest {variable} in {increment} mm increments. Check the factored tensile stress.")
        detail=(f"{names[gov]} governs at {forces[gov]:.4g} kN. A required = {factor:g} × {forces[gov]:.5g} × 1000 / {limit} = {required:.3f} mm². "
                f"A = {section.formula}. Select {size:g} mm, giving {area:.3f} mm². "
                f"Factored stress = {factor*forces[gov]*1000/area:.3f} MPa ≤ {limit} MPa. ")
        detail+= f"The preceding {size-increment:g} mm size provides only {previous:.3f} mm²." if previous else "This is the first positive permitted size."
        steps.append({"title":"Tensile section design","detail":detail})
        design_data=dict(governing=gov,factor=factor,limit_mpa=limit,required_mm2=required,
                         increment_mm=increment,previous_mm2=previous)
    m=next(m for m in t.members if m.id==targets[0])
    js={j.id:j for j in t.joints}
    length=hypot(js[m.start].x-js[m.end].x,js[m.start].y-js[m.end].y)
    service=.75 if key=="shared size" else 1.0
    force=forces[m.id]*service
    stress,strain,delta=axial(force,length,area,E)
    if elastic and abs(stress)>limit:
        raise InvalidTruss("Stress exceeds elastic example range")
    case=" Reduce every applied load to 75% for this part." if service!=1 else ""
    parts.append(f"{material.capitalize()} has E = {E/1000:g} GPa.{case} Determine the axial stress, strain and change in length of {names[m.id]} using the "+("given" if elastic else "selected")+" section.")
    steps.append({"title":"Axial deformation","detail":
        f"Area = {section.formula} = {area:.3f} mm². The member length is {length:.5g} m. "
        f"Service force = {service:g} × {forces[m.id]:.5g} = {force:.5g} kN. "
        f"σ = 1000 × ({force:.5g}) / {area:.5g} = {stress:.4g} MPa. "
        f"ε = σ/E = {strain:.5g}. ΔL = ε × {length*1000:.5g} = {delta:.5g} mm "
        f"({'elongation' if delta>0 else 'contraction'})."})
    result["axial_result"]=dict(member=m.id,service_ratio=service,length_m=length,area_mm2=area,size_mm=size,
                                modulus_mpa=E,stress_mpa=stress,strain=strain,delta_mm=delta,design=design_data)
    return {**asdict(section),"variable":variable,"size":size if elastic else None}


def generate(seed,level,category="mixed",rejected=None):
    rng=Random(seed)
    key=rng.choice(compatible(level,category))
    family=rng.choice(TASKS[key].families)
    for _ in range(60):
        try:
            return build_item(rng,key,family,level)
        except InvalidTruss as exc:
            if rejected is not None:
                rejected[str(exc)]+=1
    raise RuntimeError(f"No suitable {key} item in candidate budget")


def build_item(rng,key,family,level):
    t,beam=configure(rng,key,family,level)
    inverse=None
    if key.startswith("inverse"):
        t,inverse=invert(t,key,rng)
    method="sections" if key in ("cut","two cuts") else "joints"
    result=solve_truss(t,method)
    names={m.id:m.start+m.end for m in t.members}
    parts,extra=[],[]
    steps=result["steps"]
    targets=[]
    sketch=None
    if beam:
        a,b=beam.reactions()
        parts.append(f"Find both vertical reactions of the separate beam seated at {beam.left} and {beam.right}. Apply its bearing loads to the truss.")
        steps.insert(0,{"title":"Beam equilibrium and transfer","detail":
            f"ΣM about {beam.left}: R × {beam.span:g} = ({beam.udl:g} × {beam.span:g}) × {beam.span/2:g} + {beam.point:g} × {beam.station:g}. "
            f"Thus the right reaction is {b:g} kN and the left reaction is {beam.udl*beam.span+beam.point:g} − {b:g} = {a:g} kN. "
            f"The truss receives {a:g} and {b:g} kN downward at the respective seats."})
    if inverse:
        mid,c,response,p,trial=inverse
        name=names.get(mid,mid)
        if abs(result["member_forces"].get(mid,result["reactions"].get(mid,0))-response)>1e-8:
            raise InvalidTruss("Inverse substitution failed")
        parts.append(f"The signed {'axial force' if mid in names else 'reaction'} {name} is {response:g} kN. Find the magnitude P of the arrow shown.")
        steps.insert(0,{"title":"Unit-load calibration","detail":
            f"Apply 1 kN in the indicated direction. The equilibrium equations scale linearly. "
            f"The verified sensitivity is {c:.6g} kN per kN, so {response:g} = ({c:.6g})P and P = {p:.5g} kN."})
        # Derive the sensitivity with unit-load equations before computing P.
        unit_steps=trial["steps"]
        if mid in names:
            unit_steps=through_targets(unit_steps,[mid])
        else:
            unit_steps=unit_steps[:1]
        # Carry an explicit load case through equations, diagrams and audit.
        derivation = [{**s, "trial_scale":1/p, "title":"1 kN trial · "+s["title"],
                       "detail":"Use a 1 kN trial load in the given direction. "+s["detail"]}
                      for s in unit_steps]
        steps[:]=derivation+[steps[0]]
        if mid in names: targets=[mid]
    elif TASKS[key].category=="reactions":
        parts.append("Find the signed support reactions. State each reaction direction and justify your choice of moment equations.")
        steps[:]=steps[:1]
    elif "zero" in key:
        rules=advanced.zero_rules(t)
        if len(rules)<(2 if key=="successive zero" else 1):
            raise InvalidTruss("Insufficient local deductions")
        parts.append("Identify members that can be proved unloaded using local zero-force rules. Give the joint and justification for each deduction.")
        steps[:]=rules
        targets=[m for step in rules for m in step["values"]]
    elif method=="sections":
        if key=="two cuts":
            known=set(steps[1]["section"]["member_ids"])
            second=_section_solution_steps(t,result["member_forces"],result["reactions"],steps[0],known)[1]
            steps.insert(-1,second)
        exposed=set()
        for s in steps:
            if "section" in s:
                new=[m for m in s["section"]["member_ids"] if m not in exposed and abs(result["member_forces"][m])>1e-7]
                if not new: raise InvalidTruss("Cut supplies no new nonzero target")
                targets.append(max(new,key=lambda m:abs(result["member_forces"][m])))
                exposed.update(s["section"]["member_ids"])
        parts.append("Use sections to determine "+", ".join(names[m] for m in targets)+". Identify your retained free body and classify each force.")
    else:
        design=key in ("size","shared size","beam and sizing")
        targets=select_targets(rng,t,result,key)
        parts.append("Determine the signed axial force in "+", ".join(names[m] for m in targets)+" and classify each member.")
        steps[:]=through_targets(steps,targets)
        if key=="elastic" or design:
            sketch=material_part(rng,t,result,key,targets,parts,extra)
    steps.extend(extra)
    qualifier=" The crossing bars lie in adjacent planes and have no connection at their crossing." if t.non_joint_crossings else ""
    if key=="equal loads": qualifier+=f" Each indicated load has the common magnitude P = {abs(t.loads[0].fx)+abs(t.loads[0].fy):g} kN."
    contexts={"portal":"Portal crane","tower":"Tapered tower","cantilever":"Wall-mounted jib","inverted":"Suspended truss",
              "gable":"Roof truss","polygonal":"Polygonal roof","diamond":"Subdivided truss","bowstring":"Bowstring bridge"}
    title=contexts.get(family,"Bridge truss")
    normal=t.supports[1].surface_deg or 0
    orientation="inclined" if normal%90 else "wall" if normal%180 else "horizontal"
    axes="".join(sorted({"x" if l.fx else "y" for l in t.loads}))
    mechanism=("combined beam" if beam and beam.udl and beam.point else "UDL" if beam and beam.udl else "point beam" if beam else axes)
    levels={j.id:j.y for j in t.joints}
    position="offset" if len({levels[s.joint] for s in t.supports})>1 else "level"
    joints_solved=sum(bool(s.get("joint")) for s in steps)
    strategy=("coupled" if any(s["title"]=="Coupled remaining members" for s in steps)
              else "joint chain" if joints_solved>1 else method)
    fingerprint="|".join([key,family,orientation,position,mechanism,sketch["kind"] if sketch else strategy])
    geometry_key=sha256(repr(advanced.signature(t)).encode()).hexdigest()[:24]
    item={"title":title,"intro":"Assume ideal pins and axial two-force members."+qualifier,"parts":parts,
          "objective":key,"fingerprint":fingerprint,"geometry_key":geometry_key,
          "beam":asdict(beam) if beam else None,"section":sketch,
          "unknown_load":bool(inverse),"targets":targets,"family":family}
    return t,result,item


def select_targets(rng,t,result,key):
    """Choose targets using their derivation, connectivity or design role."""
    force=result["member_forces"]
    design=key in ("size","shared size","beam and sizing")
    eligible={m for m,f in force.items() if (f if design else abs(f))>1}
    order=[m for step in result["steps"] for m in step.get("values",{}) if m in eligible]
    if not order:
        raise InvalidTruss("No useful force on the worked path")
    if key=="shared size":
        governing=max(order,key=force.get)
        lesser=[m for m in order if force[m]<.95*force[governing]]
        if not lesser:
            raise InvalidTruss("No distinct governing tensile member")
        return [rng.choice(lesser),governing]
    if key=="crossing":
        crossing={m for pair in t.non_joint_crossings for m in pair}
        selected=[m for m in order if m in crossing]
        if not selected:
            raise InvalidTruss("Crossed bars do not carry a meaningful force")
        return selected
    if key=="joint":
        ends={m.id:{m.start,m.end} for m in t.members}
        # A later adjacent joint can use the force already found in the first bar.
        for i,m in enumerate(order):
            for next_step in result["steps"]:
                if next_step.get("joint") in ends[m] and m not in next_step.get("values",{}):
                    later=[n for n in next_step.get("values",{}) if n in order[i+1:]]
                    if later:
                        return [m,rng.choice(later)]
    if key.startswith("beam"):
        seats={l.joint for l in t.loads}
        near={m.id for m in t.members if seats & {m.start,m.end}}
        order=[m for m in order if m in near] or order
    return [rng.choice(order[:3])]


def through_targets(steps,targets):
    remaining=set(targets)
    for i,s in enumerate(steps):
        remaining.difference_update(s.get("values",{}))
        if not remaining:
            return steps[:i+1]
    raise InvalidTruss("No worked path to target")
