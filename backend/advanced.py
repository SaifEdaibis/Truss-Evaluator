"""Version 2 generation. Coordinates and clearance distances are in metres."""
from collections import Counter, defaultdict
from dataclasses import replace
from math import pi, cos, radians, sin
from random import Random

from .generator import FAMILIES, _base_truss
from .model import InvalidTruss, Joint, Member, Load, Support, Truss
from .truss import solve_truss
from .worked import _section_solution_steps

NEW = ("cantilever", "overhang", "inverted", "bowstring", "hybrid", "irregular")
FAMILIES_V2 = FAMILIES + NEW
DIRECTIONS = ((1,0),(-1,0),(0,1),(0,-1))


def geometry(rng: Random, family: str, panels: int) -> Truss:
    if family in FAMILIES:
        return _base_truss(rng, family, panels, False)[0]
    joints, bars = [], []
    def joint(x,y):
        j = Joint(chr(65+len(joints)),x,y)
        joints.append(j)
        return j.id
    def bar(a,b):
        bars.append(Member(f"M{len(bars)+1}",a,b))
    def triangle(x,y,a,b):
        j = joint(x,y)
        bar(a,j)
        bar(b,j)
        return j
    x = 0
    depth = rng.choice((3,4))
    pointed = family=="inverted" and rng.choice((True, False))
    peak = rng.randint(1, panels-1) if pointed else 0
    bottom = joint(x,0)
    # A triangular suspended profile starts at a single joint on the support chord.
    top = bottom if pointed else joint(x,depth)
    if top != bottom:
        bar(bottom,top)
    for i in range(1,panels+1):
        x += rng.choice((2,2.5,3,4))
        y = rng.choice((-1,-0.5,0,0.5)) if family in ("irregular","hybrid") else 0
        h = depth
        if pointed:
            if i==panels:
                triangle(x,0,bottom,top)
                break
            h=round(2*depth*min(i/peak,(panels-i)/(panels-peak)))/2
            if i==1:
                top=joint(x,h)
                bar(bottom,top)
                bottom=triangle(x,0,bottom,top)
                continue
        if family=="cantilever":
            h = depth + (1-i)*0.5
            if i==panels:
                triangle(x,0.5,bottom,top)
                break
        elif family=="bowstring":
            h = 1.5 + round(2*depth*sin(i*pi/panels))/2
            if i==1:
                joints[1]=replace(joints[1],y=1.5)
        elif family in ("irregular","hybrid","inverted") and not pointed:
            h += rng.choice((-1,0,0.5,1))
        if rng.choice((True,False)):
            new_bottom = triangle(x,y,bottom,top)
            new_top = triangle(x,y+h,new_bottom,top)
        else:
            new_top = triangle(x,y+h,bottom,top)
            new_bottom = triangle(x,y,new_top,bottom)
        if family=="hybrid" and i%2==0:
            # Split the new post and triangulate its two halves from the
            # opposite corners. Replace the old diagonal to preserve m=2j-3.
            opposite = {bottom,new_top} if any({m.start,m.end}=={bottom,new_top} for m in bars) else {top,new_bottom}
            bars[:] = [m for m in bars if {m.start,m.end} not in (opposite,{new_bottom,new_top})]
            middle=joint(x,y+h/2)
            for corner in (top,bottom,new_top,new_bottom):
                bar(middle,corner)
        bottom,top = new_bottom,new_top
    mirror=rng.choice((-1,1))
    joints=[replace(j,x=mirror*j.x,y=-j.y if family=="inverted" else j.y) for j in joints]
    bars=[replace(m,id=f"M{i}") for i,m in enumerate(bars,1)]
    return Truss(tuple(joints),tuple(bars),(),(),family.title()+" truss")


def contacts(t: Truss, angle: float) -> list[Joint]:
    """A tangent supporting plane leaves all joints in its closed inner half-plane."""
    nx,ny=-sin(radians(angle)),cos(radians(angle))
    offsets=[j.x*nx+j.y*ny for j in t.joints]
    low=min(offsets)
    return [j for j,d in zip(t.joints,offsets) if d-low<1e-8]


def supports(rng: Random, t: Truss, family: str, level: str) -> tuple[Support, Support]:
    if family=="cantilever":
        angle=90 if t.joints[0].x>t.joints[-1].x else -90
        pa=ra=angle
    elif family=="inverted":
        pa=ra=180
    else:
        pa=0
        ra=rng.choice((0,30,-30,45,-45,60,-60,90,-90)) if level!="easy" else 0
    # Try other tangent planes when the preferred plane has no stable pair.
    alternatives=[ra]+([0,-90,90,-30,30] if family not in ("inverted","cantilever") else [])
    for ra in alternatives:
        pairs=[(a,b) for a in contacts(t,pa) for b in contacts(t,ra)
               if abs((b.x-a.x)*cos(radians(ra))+(b.y-a.y)*sin(radians(ra)))>=1.5]
        if family=="overhang":
            left,right=min(j.x for j in t.joints),max(j.x for j in t.joints)
            pairs=[(a,b) for a,b in pairs if min(a.x,b.x)>left or max(a.x,b.x)<right]
        if pairs:
            break
    else:
        raise InvalidTruss("No compatible bearing pair")
    a,b=rng.choice(pairs)
    return (Support(a.id,"pin",pa),Support(b.id,rng.choice(("roller","rocker")),ra))


def exterior_options(t: Truss) -> dict[str, list[tuple[int, int]]]:
    """Project bars into coordinates along/across the incoming open ray.

    A ray connected to infinity without crossing a bar is in the unbounded
    face. Test its near portion as a strip to allow for the arrowhead.
    """
    coords={j.id:j for j in t.joints}
    result=defaultdict(list)
    for j in t.joints:
        if any(s.joint==j.id for s in t.supports):
            continue
        for fx,fy in DIRECTIONS:
            blocked=False
            for m in t.members:
                a,b=coords[m.start],coords[m.end]
                def project(p):
                    x,y=p.x-j.x,p.y-j.y
                    return -fx*x-fy*y, fx*y-fy*x
                u,v=project(a)
                w,z=project(b)
                if j.id in (m.start,m.end):
                    far,side=(u,v) if b.id==j.id else (w,z)
                    if far>0 and abs(side)<0.65*far:
                        blocked=True
                elif max(u,w)>0:
                    if min(v,z)<=0<=max(v,z):
                        hit=max(u,w) if v==z else u+(w-u)*v/(v-z)
                        blocked |= hit>0
                    blocked |= min(u,w)<2.3 and min(v,z)<0.45 and max(v,z)>-0.45
                if blocked:
                    break
            if any(-2.2 < -(coords[s.joint].x-j.x)*fx-(coords[s.joint].y-j.y)*fy < 4 and
                   abs((coords[s.joint].x-j.x)*fy-(coords[s.joint].y-j.y)*fx)<1.9 for s in t.supports):
                blocked=True
            if not blocked:
                result[j.id].append((fx,fy))
    return result


def zero_rules(t: Truss) -> list[dict]:
    """Peel unloaded two-bar joints and the odd bar at a collinear three-bar joint."""
    coords={j.id:j for j in t.joints}
    active=list(t.members)
    excluded={s.joint for s in t.supports}|{l.joint for l in t.loads}
    steps=[]
    for _ in t.members:
        for j in t.joints:
            if j.id in excluded:
                continue
            bars=[m for m in active if j.id in (m.start,m.end)]
            def vector(m):
                p=coords[m.end if m.start==j.id else m.start]
                return p.x-j.x,p.y-j.y
            def parallel(a,b):
                x,y=vector(a)
                u,v=vector(b)
                return abs(x*v-y*u)<1e-10
            zeros=[]
            if len(bars)==1 or len(bars)==2 and not parallel(*bars):
                zeros=bars
            if len(bars)==3:
                zeros=[m for i,m in enumerate(bars) if parallel(bars[(i+1)%3],bars[(i+2)%3])]
            if zeros:
                detail=("One remaining force cannot balance." if len(bars)==1 else
                        "Two noncollinear forces cannot balance." if len(bars)==2 else
                        "Resolve perpendicular to the two collinear bars.")
                steps.append({"title":f"Zero-force rule at {j.id}", "joint":j.id, "detail":
                    f"Joint {j.id} is unloaded and unsupported. Omit previously established zero forces. "+detail,
                    "values":{m.id:0.0 for m in zeros}})
                active=[m for m in active if m not in zeros]
                break
        else:
            break
    return steps


def reasoning_score(t,result,rules):
    coords={j.id:j for j in t.joints}
    pin,contact=t.supports
    angles={round(abs((coords[m.start].y-coords[m.end].y)/(coords[m.start].x-coords[m.end].x)),3)
            for m in t.members if coords[m.start].x!=coords[m.end].x and coords[m.start].y!=coords[m.end].y}
    return (len(t.loads) + int(len(angles)>2) + int(coords[pin.joint].y!=coords[contact.joint].y)
            + int(contact.surface_deg % 90 != 0)*2 + int(any(l.fx and coords[l.joint].y!=coords[pin.joint].y for l in t.loads))
            + min(len(rules),2) + sum("section" in step for step in result["steps"])
            + int(any(step["title"]=="Coupled remaining members" for step in result["steps"])))


def exterior_loads(rng: Random, t: Truss, level: str) -> tuple[Load, ...]:
    """Sample distinct clear exterior rays compatible with unilateral contact."""
    options=exterior_options(t)
    count=min(len(options),{"easy":1,"medium":2,"hard":3}[level])
    if not count:
        raise InvalidTruss("No exterior load sites")
    coords={j.id:j for j in t.joints}
    pin,bearing=t.supports
    pivot,contact=coords[pin.joint],coords[bearing.joint]
    _,nx,ny=bearing.basis()[0]
    arm=(contact.x-pivot.x)*ny-(contact.y-pivot.y)*nx
    sites=sorted(options)
    rng.shuffle(sites)
    loads=[]
    corridors=[]
    for site in sites:
        p=coords[site]
        choices=[]
        for fx,fy in options[site]:
            # Prefer loads which individually keep the bearing seated.
            if ((p.x-pivot.x)*fy-(p.y-pivot.y)*fx)*arm>1e-8:
                continue
            tip=(p.x-2.1*fx,p.y-2.1*fy)
            box=(min(p.x,tip[0])-.4,max(p.x,tip[0])+.4,
                 min(p.y,tip[1])-.4,max(p.y,tip[1])+.4)
            if any(box[0]<b[1] and b[0]<box[1] and box[2]<b[3] and b[2]<box[3] for b in corridors):
                continue
            choices.append((fx,fy,box))
        if choices:
            fx,fy,box=rng.choice(choices)
            mag=rng.choice((5,8,10,12,16,20))
            loads.append(Load(site,fx*mag,fy*mag))
            corridors.append(box)
        if len(loads)==count:
            break
    if not loads:
        raise InvalidTruss("No loads seating the selected bearing")
    return tuple(loads)


def generate(seed: int, level: str, family: str, task: str, rejections: Counter | None = None) -> tuple[Truss, dict]:
    rng=Random(seed)
    for _ in range(60):
        try:
            panels=rng.randint(*{"easy":(2,3),"medium":(3,4),"hard":(4,5)}[level])
            t=geometry(rng,family,panels)
            t=replace(t,supports=supports(rng,t,family,level))
            t=replace(t, loads=exterior_loads(rng, t, level))
            rules=zero_rules(t) if task in ("mixed","zero_force") else []
            if task in ("mixed","zero_force") and not rules:
                raise InvalidTruss("No local zero-force deduction")
            section=task in ("mixed","sections")
            result=solve_truss(t,"sections" if section else "joints")
            if section and level=="hard":
                first=result["steps"][1]["section"]["member_ids"]
                second=_section_solution_steps(t,result["member_forces"],result["reactions"],result["steps"][0],set(first))
                result["steps"].insert(-1,second[1])
            if task=="reactions":
                result["steps"]=result["steps"][:1]
            result["steps"][1:1]=rules
            score=reasoning_score(t,result,rules)
            if level=="hard" and score<3 or level=="easy" and score>8:
                raise InvalidTruss("Outside reasoning band")
            return t,result
        except InvalidTruss as exc:
            if rejections is not None:
                rejections[str(exc)]+=1
    raise RuntimeError("Version 2 generation exhausted its candidate budget")


def signature(t: Truss) -> tuple:
    """Undirected edges in normalized space, independent of labels, scale and mirror."""
    xs=[j.x for j in t.joints]
    ys=[j.y for j in t.joints]
    left,right,base=min(xs),max(xs),min(ys)
    span=max(right-left,max(ys)-base)
    signatures=[]
    for mirror in (1,-1):
        points={j.id:(round((j.x-left if mirror==1 else right-j.x)/span,3),
                      round((j.y-base)/span,3)) for j in t.joints}
        signatures.append(tuple(sorted(tuple(sorted((points[m.start],points[m.end]))) for m in t.members)))
    return min(signatures)
