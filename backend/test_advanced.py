from dataclasses import replace
from math import sqrt
import pytest
from .truss import Truss, Joint, Support, Load, Member, solve_truss, InvalidTruss
from .audit import verify


@pytest.mark.parametrize("kind", ["roller","rocker"])
def test_inclined_contact(kind):
    t = Truss((Joint("A",0,0),Joint("B",4,0),Joint("C",2,2)),
              (Member("AB","A","B"),Member("AC","A","C"),Member("BC","B","C")),
              (Support("A","pin",0),Support("B",kind,45)),(Load("C",0,-10),))
    result=solve_truss(t)
    assert result["reactions"] == pytest.approx({"RAx":5,"RAy":5,"RBn":5*sqrt(2)})
    assert result["member_forces"] == pytest.approx({"AB":0,"AC":-5*sqrt(2),"BC":-5*sqrt(2)})
    verify(t,result)
    with pytest.raises(InvalidTruss,match="tension"):
        solve_truss(replace(t,loads=(Load("C",0,10),)))


def test_wall_triangle():
    # Vertical tip load at x=3. Wall pin at y=4 and lower contact at y=0.
    t=Truss((Joint("A",0,4),Joint("B",0,0),Joint("C",3,0)),
            (Member("AB","A","B"),Member("AC","A","C"),Member("BC","B","C")),
            (Support("A","pin",-90),Support("B","rocker",-90)),(Load("C",0,-4),))
    result=solve_truss(t)
    assert result["reactions"]==pytest.approx({"RAx":-3,"RAy":4,"RBn":3})
    assert result["member_forces"]==pytest.approx({"AB":0,"AC":5,"BC":-3})
    verify(t,result)
    with pytest.raises(InvalidTruss,match="intersects"):
        solve_truss(replace(t,supports=(Support("A","pin",90),t.supports[1])))


def test_default_rocker_is_a_unilateral_floor_contact():
    bearing=Support("B","rocker")
    assert bearing.basis()==[("RBn",0,1)]
    t=Truss((Joint("A",0,0),Joint("B",4,0),Joint("C",2,2)),
            tuple(Member(e,*e) for e in ("AB","AC","BC")),
            (Support("A","pin",0),bearing),(Load("C",0,10),))
    with pytest.raises(InvalidTruss,match="tension"):
        solve_truss(t)


def test_concave_ray_and_interior_joint():
    from .advanced import exterior_options
    # An open notch at E lies below the highest joints. Its incoming ray is clear.
    joints=(Joint("A",0,0),Joint("B",8,0),Joint("C",8,6),Joint("D",7,6),
            Joint("E",4,3),Joint("F",1,6),Joint("G",0,6),Joint("H",4,1))
    edges=("AB","BC","CD","DE","EF","FG","GA","AH","BH","EH")
    t=Truss(joints,tuple(Member(e,*e) for e in edges),(),())
    opts=exterior_options(t)
    assert (0,-1) in opts["E"]
    assert "H" not in opts
    assert (1,0) not in opts["E"]


def test_sequential_zero_rules():
    from .advanced import zero_rules
    joints=(Joint("A",0,0),Joint("B",0,3),Joint("C",4,0),Joint("D",4,3),Joint("E",7,1.5))
    edges=("AB","BC","AC","BD","CD","CE","DE")
    t=Truss(joints,tuple(Member(e,*e) for e in edges),
            (Support("A","pin",-90),Support("B","roller",-90)),(Load("C",-5,0),))
    deductions=zero_rules(t)
    assert [set(step["values"]) for step in deductions]==[{"CE","DE"},{"BD","CD"}]
    result=solve_truss(t)
    assert result["member_forces"]==pytest.approx({e:-5 if e=="AC" else 0 for e in edges})
    verify(t,result)


def test_two_sections_on_wall_cantilever():
    from .worked import _section_solution_steps
    # Three 3 m bays, depth 4 m. Each diagonal carries 5 kN for 4 kN of
    # shear. Horizontal chord forces increase by 3 kN per bay toward the wall.
    joints=tuple(Joint(chr(65+i),3*(i//2),4*(i%2)) for i in range(8))
    expected={"AB":0,"AC":-9,"BC":5,"BD":6,"CD":-4,"CE":-6,"DE":5,
              "DF":3,"EF":-4,"EG":-3,"FG":5,"FH":0,"GH":0}
    t=Truss(joints,tuple(Member(e,*e) for e in expected),
            (Support("B","pin",-90),Support("A","rocker",-90)),(Load("G",0,-4),))
    result=solve_truss(t,"sections")
    assert result["reactions"]==pytest.approx({"RBx":-9,"RBy":4,"RAn":9})
    assert result["member_forces"]==pytest.approx(expected)
    first=set(result["steps"][1]["section"]["member_ids"])
    second=_section_solution_steps(t,expected,result["reactions"],result["steps"][0],first)[1]
    assert any(expected[mid]!=0 for mid in set(second["section"]["member_ids"])-first)
    result["steps"].append(second)
    verify(t,result)


@pytest.mark.parametrize("family",["cantilever","inverted","bowstring","irregular","hybrid","overhang"])
def test_v2_mixed_replay(family):
    from .advanced import generate
    a,result=generate(42,"hard",family,"mixed")
    assert (a,result)==generate(42,"hard",family,"mixed")
    cuts=[s["section"]["member_ids"] for s in result["steps"] if "section" in s]
    assert len(cuts)==2
    assert set(cuts[1])-set(cuts[0])
    verify(a,result)


@pytest.mark.parametrize("case,digest", [
    ((12,"easy","warren",False,"joints"),"d4fe90b6201824007dcd580adbae054fc1974359a60248562ec64ed9fc14cace"),
    ((33,"medium","crossing",False,"sections"),"fe19fd471b0bfc0c868c29a455462f312dfef0ef6d69dfb3825a1fc3c3627acf"),
    ((77,"hard","k_braced",True,"sections"),"72f4da8f9d0dc73594e51b2fb5046ec2b984715813f5fcf0e48a245c630c52d9"),
    ((91,"medium","polygonal",True,"joints"),"8ce0f986ab6519114c9b23e9abcca9a124dabe9f6307aca6f4daa4aa1498d3d9"),
])
def test_historical_engineering_replay(case,digest):
    """Golden values obtained from the committed, pre-v2 generator."""
    import hashlib
    import json
    from .generator import generate_solved
    t,result=generate_solved(*case)
    cuts=[s["section"]["member_ids"] for s in result["steps"] if "section" in s]
    forces={k:round(v,7) if abs(v)>1e-8 else 0 for k,v in
            {**result["member_forces"],**result["reactions"]}.items()}
    payload=json.dumps([t.to_dict(),cuts,forces],sort_keys=True).encode()
    assert hashlib.sha256(payload).hexdigest()==digest


@pytest.mark.parametrize("family",["overhang","bowstring","inverted","irregular"])
def test_horizontal_chord_reference(family):
    """An axial end load is transmitted along one bar into the pin."""
    from random import Random
    from .advanced import geometry, contacts
    t=geometry(Random(4 if family=="irregular" else 12),family,4)
    ground=180 if family=="inverted" else 0
    bottom=contacts(t,ground)
    pin=bottom[0]
    bar=next(m for m in t.members if pin.id in (m.start,m.end) and
             all(next(j.y for j in t.joints if j.id==key)==pin.y for key in (m.start,m.end)))
    tip=next(j for j in t.joints if j.id in (bar.start,bar.end) and j!=pin)
    # A wall contact also accommodates an irregular lower chord with one low point.
    wall=-90 if tip.x>pin.x else 90
    bearing=next(j for j in contacts(t,wall) if j.y!=pin.y)
    load=5 if tip.x>pin.x else -5
    t=replace(t,supports=(Support(pin.id,"pin",ground),Support(bearing.id,"rocker",wall)),
              loads=(Load(tip.id,load,0),))
    r=solve_truss(t)
    assert r["reactions"]==pytest.approx({f"R{pin.id}x":-load,f"R{pin.id}y":0,f"R{bearing.id}n":0})
    assert r["member_forces"]==pytest.approx({m.id:5 if m==bar else 0 for m in t.members})
    verify(t,r)
