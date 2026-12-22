"""Regression checks for public fields, signed answers and deterministic concept selection."""
import pytest
from fastapi.testclient import TestClient
from .main import app
from .practice import grade
from . import exam

client = TestClient(app)

def test_grading_preserves_sign_and_strain_scale():
    fields = {k: (dict(kind="number",unit=unit), value) for k,unit,value in
              [("signed","kN",-12),("tiny","mm/mm",.000023),("size","mm",250)]}
    assert grade(fields, {"signed":"12","tiny":"0","size":"249"}) == dict(signed=False,tiny=False,size=False)
    assert grade(fields, {"signed":"-1.201e1","tiny":"2.30e-5","size":"250"}) == dict(signed=True,tiny=True,size=True)
    for raw in ("Infinity","NaN","2 kN"):
        with pytest.raises(ValueError):
            grade(fields,{"signed":raw})

@pytest.mark.parametrize("category",["mixed","reactions","sections","joints","zero_force","transfer","inverse","materials"])
def test_practice_contract(category):
    params=dict(difficulty="hard",category=category,seed=19)
    data=client.get("/api/v3/exam",params=params).json()
    t,r,item=exam.generate(19,"hard",category)
    fields=data["answer_fields"]
    assert fields and all(set(f)=={"key","label","unit","kind"} for f in fields)
    url="/api/check/"+data["problem_id"]
    expect={}
    for f in fields:
        k=f["key"]
        if k.startswith("member:"): expect[k]=str(abs(r["member_forces"][k.split(":")[1]]))
        if k.startswith("state:"): expect[k]=r["force_type"][k.split(":")[1]]
        if k.startswith("reaction:"): expect[k]=str(r["reactions"][k.split(":")[1]])
        if k=="zeros":
            assert data["exam"]["targets"]==[] and data["target_members"]==[]
            expect[k]=" ".join(m.end+m.start for m in t.members if m.id in item["targets"])
        if k=="P":expect[k]=str(abs(t.loads[0].fx)+abs(t.loads[0].fy))
    assert expect
    assert client.post(url,json={"answers":expect}).json()=={"correct":dict.fromkeys(expect,True)}
    assert client.post(url,json={"answers":{"unknown":"1"}}).status_code==422

def test_filtered_seed_replays_without_filter():
    params=dict(difficulty="hard",category="mixed",concept="hinge")
    data=client.get("/api/v3/exam",params=params).json()
    assert data["exam"]["objective"]=="hinge"
    params.pop("concept")
    assert client.get("/api/v3/exam",params={**params,"seed":data["seed"]}).json()==data
    assert client.get("/api/v3/exam",params={**params,"concept":"invented"}).status_code==422


def test_beam_and_sizing_all_answer_fields():
    data = client.get("/api/v3/exam", params=dict(seed=9, difficulty="hard", category="mixed")).json()
    beam = data["exam"]["beam"]
    result = client.get("/api/v3/exam/9/solution?difficulty=hard&category=mixed").json()["solution"]
    axial = result["axial_result"]
    design = axial["design"]
    span = beam["span"]
    total = beam["udl"] * span + beam["point"]
    right = beam["udl"] * span / 2 + beam["point"] * beam["station"] / span
    forces = result["member_forces"]
    n = forces[design["governing"]] * 1000 * design["factor"]
    service = forces[axial["member"]] * 1000 * axial["service_ratio"]
    stress = service / axial["area_mm2"]
    strain = stress / axial["modulus_mpa"]
    answers = {
        "beam:" + beam["left"]: total - right, "beam:" + beam["right"]: right,
        "size": axial["size_mm"], "area": n / design["limit_mpa"],
        "factored": n / axial["area_mm2"], "stress_mpa": stress, "strain": strain,
        "delta_mm": strain * axial["length_m"] * 1000,
    }
    for member in data["target_members"]:
        answers["member:" + member] = abs(forces[member])
        answers["state:" + member] = "tension" if forces[member] > 0 else "compression"
    assert set(answers) == {field["key"] for field in data["answer_fields"]}
    url = "/api/check/" + data["problem_id"]
    payload = {"answers": {k: str(v) for k, v in answers.items()}}
    for key, value in answers.items():
        expected = pytest.approx(value) if isinstance(value, (int,float)) else value
        assert result["requested_answers"][key] == expected
    for _ in range(2):
        assert client.post(url, json=payload).json() == {"correct": dict.fromkeys(answers, True)}
    assert client.post(url, json={"answers":{"size":str(axial["size_mm"]+.001)}}).json() == {"correct":{"size":False}}


@pytest.mark.parametrize("version", ["v1","v2"])
def test_legacy_grading(version):
    params = dict(version=version, seed=42, difficulty="easy", family="warren", problem_type="joints")
    question = client.get("/api/problem", params=params).json()
    solution = client.get("/api/problem/42/solution", params={**params,"method":"joints"}).json()["solution"]
    payload = {}
    for m, force in solution["member_forces"].items():
        payload["member:" + m] = str(abs(force))
        payload["state:" + m] = solution["force_type"][m]
    assert client.post("/api/check/"+question["problem_id"], json={"answers":payload}).json() == {"correct":dict.fromkeys(payload, True)}


def test_grading_zero_and_invalid_inputs():
    field = {"N": (dict(kind="number", unit="kN"), 0)}
    assert grade(field, {"N":"0.00000001"}) == {"N":True}
    assert grade(field, {"N":"-0.8"}) == {"N":False}
    for payload in ({}, {"answers":{}}, {"answers":{"N":"nan"}}, {"answers":{"zeros":"CB invalid"}}):
        assert client.post("/api/check/v3.0.hard.zero_force",json=payload).status_code==422
