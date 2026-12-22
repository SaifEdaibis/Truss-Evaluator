from dataclasses import replace

import pytest

from .frames.model import Frame, Load, Pin, actions
from .frames.solver import solve
from .model import Support


def split_frame():
    # About B on BC: 4 Cn - 12(2) - 8 = 0. Transfer the remaining load to AB.
    return Frame({"A": (0,0), "B": (4,0), "C": (8,0)}, {"AB": ("A","B"), "BC": ("B","C")},
                 (Pin("B","AB","BC"),), (Support("A","fixed",-90), Support("C","roller",0)),
                 (Load("BC","B","udl",-3,"y","C"), Load("BC","C","couple",-8,"m"),
                  Load("BC","C","force",5,"x")))


def test_fixed_and_contact():
    f = split_frame()
    assert solve(f).values == pytest.approx(dict(RAx=-5, RAy=4, MA=16, RCn=8, Bx=5, By=-4))
    assert not f.two_force("BC")
    resultant = next(t for t in actions(f) if t.fy == -12)
    assert resultant.point == (6,0)


def test_wall_bracket():
    # 4 By = 6(8), Bx/By = 4/3 for the unloaded strut.
    f = Frame({"A":(0,3),"B":(4,3),"D":(6,3),"C":(0,0)},
              {"ABD":("A","B","D"),"CB":("C","B")}, (Pin("B","ABD","CB"),),
              (Support("A","pin",-90),Support("C","pin",-90)), (Load("ABD","D","force",-8,"y"),))
    assert f.two_force("CB") == ("B","C")
    assert solve(f).values == pytest.approx(dict(RAx=-16, RAy=-4, RCx=16, RCy=12, Bx=16, By=12))


def test_three_body_transfer():
    # F takes half the 6 kN load. D takes (4*1 + 3*4)/2. The first hinge lifts the cantilever.
    f = Frame({k:(x,0) for k,x in zip("ABDCEF",(0,3,5,7,10,13))},
              {"AB":("A","B"),"BDC":("B","D","C"),"CEF":("C","E","F")},
              (Pin("B","AB","BDC"), Pin("C","BDC","CEF")),
              (Support("A","fixed",-90), Support("D","rocker",0), Support("F","roller",0)),
              (Load("BDC","B","udl",-2,"y","D"), Load("CEF","E","force",-6,"y")))
    assert solve(f).values == pytest.approx(dict(RAx=0, RAy=-1, MA=-3, RDn=8, RFn=3,
                                                  Bx=0, By=1, Cx=0, Cy=-3))


def test_vertical_udl_wall_rocker():
    # Rn points left. About the hinge: 4 Rn - (2*4)*2 + 4 = 0.
    f = Frame({"A":(0,0),"B":(3,0),"C":(3,4)}, {"AB":("A","B"),"BC":("B","C")},
              (Pin("B","AB","BC"),), (Support("A","fixed",-90), Support("C","rocker",90)),
              (Load("BC","B","udl",2,"x","C"), Load("BC","C","couple",4,"m")))
    assert solve(f).values == pytest.approx(dict(RAx=-5, RAy=0, MA=0, RCn=3, Bx=5, By=0))


def test_invalid_constraints_and_lift_off():
    f = split_frame()
    for support, reason in [(Support("C","pin",0),"indeterminate"), (Support("C","roller",90),"Unstable")]:
        with pytest.raises(ValueError, match=reason):
            solve(replace(f, supports=(f.supports[0],support)))
    with pytest.raises(ValueError, match="Tensile"):
        solve(replace(f, loads=(Load("BC","C","force",2,"y"),)))


def test_versioned_hard_example_and_requested_directions():
    from .frames.generator import Target, generate
    from .frames.worked import answer, lesson
    e = generate(0,"hard")
    assert e.frame.points == {"A":(0,0),"E":(0,2),"B":(3,2),"C":(7,2),"F":(10,2),"D":(10,1)}
    # The suspended beam has an 8 kN upward reaction at each end. Moments about A
    # give 3*(-8) - 2*Bx - 6*1 = 0; moments about D give MD + 24 - 15 + 9 = 0.
    assert e.result.values == pytest.approx(dict(RAx=9, RAy=8, RDx=-15, RDy=8, MD=-18,
                                                  Bx=-15, By=-8, Cx=-15, Cy=8))
    l = lesson(e)
    assert l["answers"] == ["RAx = 9 kN right, RAy = 8 kN up",
                             "On AEB at B: √[(-15)² + (-8)²] = 17 kN. atan2(-8, -15) gives 208.07° counterclockwise from +x."]
    assert answer(Target("components","B","BC"),e.frame,e.result.values) == "On BC at B: Fx = 15 kN right, Fy = 8 kN up"
    assert "18 kN·m clockwise" in answer(Target("support","D"),e.frame,e.result.values)
    assert len(l["global_check"]) == 3


def test_link_answer_and_unseated_wall():
    from .frames.generator import Target
    from .frames.worked import answer
    f = Frame({"A":(0,3),"B":(4,3),"C":(0,0)}, {"AB":("A","B"),"CB":("C","B")},
              (Pin("B","AB","CB"),), (Support("A","pin",-90),Support("C","pin",-90)),
              (Load("AB","B","force",-15,"y"),))
    assert "25 kN, compression" in answer(Target("link","B","CB"),f,solve(f).values)
    assert "25 kN, tension" in answer(Target("link","B","CB"),f,solve(replace(f,loads=(Load("AB","B","force",15,"y"),))).values)


def test_ill_conditioning_and_invalid_load_ownership():
    f = split_frame()
    almost_horizontal = replace(f, points={**f.points, "C":(8,1e-10)},
                               supports=(f.supports[0],Support("C","roller",90)),
                               loads=(Load("BC","C","force",-1,"y"),))
    with pytest.raises(ValueError,match="Ill-conditioned"):
        solve(almost_horizontal)
    with pytest.raises(ValueError,match="applied load"):
        solve(replace(f, loads=(Load("AB","C","force",10,"x"),)))
    with pytest.raises(ValueError,match="UDL"):
        solve(replace(f, loads=(Load("BC","B","udl",-1,"x","C"),)))


def test_stratified_cut_body_reference():
    from .frames.verify import audit
    report = audit()
    assert report["successful"] == 612
    assert min(report["counts"].values()) >= 68


def test_frame_api_replay_validation_and_solution_separation():
    from fastapi.testclient import TestClient
    from .main import app
    client = TestClient(app)
    path = "/api/f1/frames"
    params = dict(seed=0,difficulty="hard")
    q = client.get(path,params=params)
    assert q.status_code == 200 and q.headers["cache-control"] == "no-store"
    assert client.get(path,params=params).json() == q.json()
    assert q.json()["problem_id"] == "f1.0.hard"
    assert not {"answers","answer_fields","result","solution","steps"}.intersection(q.json())
    l = client.get(path+"/0/solution",params={"difficulty":"hard"})
    assert l.status_code == 200 and l.json()["problem_id"] == q.json()["problem_id"]
    assert client.get(path,params={"difficulty":"advanced"}).status_code == 422
    for seed in [-1,2**32]:
        assert client.get(path,params={"seed":seed}).status_code == 422
        assert client.get(path+f"/{seed}/solution").status_code == 422


def test_pin_and_two_simple_bearings():
    # The end span takes its central point force equally through B and C.
    # About A on APB, 2 RPn = 4(4). The pin at A can hold down the left end.
    f = Frame({"A":(0,0),"P":(2,0),"B":(4,0),"E":(6,0),"C":(8,0)},
              {"APB":("A","P","B"),"BEC":("B","E","C")}, (Pin("B","APB","BEC"),),
              (Support("A","pin",0),Support("P","roller",0),Support("C","rocker",0)),
              (Load("BEC","E","force",-8,"y"),))
    assert solve(f).values == pytest.approx(dict(RAx=0, RAy=-4, RPn=8, RCn=4, Bx=0, By=-4))
