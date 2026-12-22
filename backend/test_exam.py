from dataclasses import replace
from math import pi
from random import Random

import pytest
from fastapi.testclient import TestClient

from .audit import verify
from .beam import Beam
from .exam import generate
from .main import app
from .materials import Section, axial, tensile_design
from .model import Joint, Load, Member, Support, Truss, InvalidTruss
from .truss import solve_truss


@pytest.mark.parametrize("objective",["inverse member","inverse reaction"])
def test_inverse_45_degree_triangle(objective):
    from .exam import invert
    t=Truss((Joint("A",0,0),Joint("B",4,0),Joint("C",2,2)),
            tuple(Member(e,*e) for e in ("AB","AC","BC")),
            (Support("A","pin",0),Support("B","rocker",0)),(Load("C",0,-10),))
    solved,(target,coefficient,measured,p,_)=invert(t,objective,Random(3))
    expected={"AB":.5,"AC":-2**-.5,"BC":-2**-.5,"RAy":.5,"RBn":.5}[target]
    assert coefficient==pytest.approx(expected)
    assert -solved.loads[0].fy==pytest.approx(measured/expected)
    assert p>0


@pytest.mark.parametrize("section,size,expected",[
    (Section("rectangle",depth=10),3,30),(Section("square"),4,16),(Section("circle"),10,25*pi),
    (Section("tube",10),1,9*pi),(Section("square tube",10,10),1,36),
    (Section("rectangular tube",20,10),2,104),(Section("built-up box",20,10,2),1,92),
    (Section("I-section",20,10,2),1,86)])
def test_catalogue_area(section,size,expected):
    assert section.area(size)==pytest.approx(expected)


def test_axial_and_tensile_design():
    assert axial(-10,2,200,200000)==pytest.approx((-50,-.00025,-.5))
    gov,required,size,area,previous=tensile_design({"a":10,"b":30},1.5,200,Section("square"),5)
    assert (gov,required,size,area,previous)==("b",225,15,225,100)
    with pytest.raises(ValueError): Section("tube",10).area(5)
    with pytest.raises(ValueError): Section("built-up box",20,10,5).area(1)
    with pytest.raises(ValueError): tensile_design({"a":-1},1,200,Section("square"),5)


@pytest.mark.parametrize("w,p,x,expected",[(3,0,0,(9,9)),(0,12,2,(8,4)),(3,12,2,(17,13))])
def test_beam_reference(w,p,x,expected):
    assert Beam("A","B",6,w,p,x).reactions()==pytest.approx(expected)


def test_two_pin_portal():
    pts=((0,0),(0,3),(3,4),(6,3),(6,0))
    t=Truss(tuple(Joint(chr(65+i),*p) for i,p in enumerate(pts)),
            tuple(Member(e,*e) for e in ("AB","BC","AC","CD","DE","CE")),
            (Support("A","pin",0),Support("E","pin",0)),(Load("C",0,-16),))
    r=solve_truss(t)
    assert r["reactions"]==pytest.approx(dict(RAx=6,RAy=8,REx=-6,REy=8))
    assert r["member_forces"]==pytest.approx(dict(AB=0,BC=0,AC=-10,CE=-10,CD=0,DE=0))
    assert len(r["steps"][0]["equations"])==4
    verify(t,r)
    with pytest.raises(InvalidTruss):
        solve_truss(replace(t,joints=tuple(replace(j,y=0) if j.id=="C" else j for j in t.joints)))


@pytest.mark.parametrize("category",["materials","inverse","transfer","mixed","reactions","sections","joints","zero_force"])
def test_exam_replay_and_public_question(category):
    c=TestClient(app)
    params={"category":category,"seed":19,"difficulty":"hard"}
    q=c.get("/api/v3/exam",params=params)
    assert q.status_code==200 and q.json()==c.get("/api/v3/exam",params=params).json()
    body=q.json()
    assert body["exam"]["parts"] and "solution" not in body
    response=c.get("/api/v3/exam/19/solution",params=params)
    assert response.status_code==200
    if category=="transfer":
        assert body["problem"]["loads"]==[] and len(response.json()["solution"]["applied_loads"])==2
    if category=="inverse":
        l=body["problem"]["loads"][0]
        assert abs(l["fx"])+abs(l["fy"])==pytest.approx(1)
    t,result,item=generate(19,"hard",category)
    verify(t,result)
