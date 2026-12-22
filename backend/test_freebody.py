"""Rebuild the force ledger from a displacement solution, including unit-load cases."""
from math import hypot
from itertools import product

import pytest

from . import advanced, exam
from .audit import stiffness_forces
from .freebody import prepare_lesson


def check_lesson(t, result):
    reference = stiffness_forces(t)
    coords = {j.id:j for j in t.joints}
    lesson = prepare_lesson(t, result)
    assert lesson["strategy"]
    for original, step in zip(result["steps"], lesson["steps"]):
        factor = original.get("trial_scale", 1)
        for body in step["bodies"]:
            side = set(body["joints"])
            fs = body["forces"]
            expected = {f"F{i}" for i,l in enumerate(t.loads,1) if l.joint in side}
            expected.update(k for s in t.supports if s.joint in side for k,_,_ in s.basis())
            expected.update(m.id for m in t.members if (m.start in side) != (m.end in side))
            assert {f["symbol"] for f in fs} == expected
            actual = {}
            for f in fs:
                k = f["symbol"]
                if f["kind"] == "applied":
                    l = t.loads[int(k[1:])-1]
                    assert (f["ux"]*f["known_kN"],f["uy"]*f["known_kN"]) == pytest.approx((l.fx*factor,l.fy*factor))
                    actual[k] = hypot(l.fx,l.fy)*factor
                else:
                    actual[k] = reference[k]*factor
                    if f["known_kN"] is not None:
                        assert f["known_kN"] == pytest.approx(actual[k], abs=1e-8)
                    if f["kind"] == "member":
                        m = next(m for m in t.members if m.id==k)
                        a = coords[f["joint"]]
                        b = coords[m.end if m.start==a.id else m.start]
                        assert f["delta"] == (b.x-a.x,b.y-a.y)
                        assert (f["ux"],f["uy"]) == pytest.approx(((b.x-a.x)/hypot(*f["delta"]),(b.y-a.y)/hypot(*f["delta"])))
            for eq in body["balances"]:
                total = 0
                for p,f in zip(eq["terms"],fs,strict=True):
                    if eq["pivot"]:
                        a,c = coords[f["joint"]],coords[eq["pivot"]]
                        assert p["coefficient"] == pytest.approx((a.x-c.x)*f["uy"]-(a.y-c.y)*f["ux"])
                    total += p["coefficient"]*actual[p["symbol"]]
                assert abs(total)<1e-7
        if step.get("equations"):
            assert step["bodies"] and step["algebra"]
            for eq in step["equations"]:
                assert sum(p["coefficient"]*reference[p["unknown"]]*factor for p in eq["terms"]) == pytest.approx(eq["rhs"],abs=1e-7)


@pytest.mark.parametrize("family,level", list(product(advanced.FAMILIES_V2, ("easy","medium","hard"))))
def test_family_free_bodies(family,level):
    for seed,category in enumerate(("sections","joints","mixed")):
        t,result = advanced.generate(seed,level,family,category)
        check_lesson(t,result)


@pytest.mark.parametrize("objective", exam.TASKS)
def test_exam_free_bodies(objective):
    from random import Random
    from .model import InvalidTruss
    spec = exam.TASKS[objective]
    for seed in range(6):
        rng = Random(seed)
        family = rng.choice(spec.families)
        for _ in range(60):
            try:
                t,result,_ = exam.build_item(rng,objective,family,"hard")
                break
            except InvalidTruss:
                continue
        else:
            pytest.fail(f"No {objective} fixture for {family}, seed {seed}")
        check_lesson(t,result)
