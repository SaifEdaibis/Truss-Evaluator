from fastapi.testclient import TestClient
import pytest

from backend.generator import generate_truss
from backend.main import app
from backend.schemas import LoadResponse
from backend.truss import solve_truss


client = TestClient(app)


def test_load_response_schema_rejects_diagonal_and_zero_loads():
    with pytest.raises(ValueError, match="horizontal or vertical"):
        LoadResponse(joint="A", fx=3, fy=-4)
    with pytest.raises(ValueError, match="nonzero"):
        LoadResponse(joint="A", fx=0, fy=0)
    assert LoadResponse(joint="A", fx=8, fy=0).fx == 8
    assert LoadResponse(joint="A", fx=0, fy=-12).fy == -12


def test_problem_endpoint_returns_structural_data_without_solution():
    response = client.get("/api/problem", params={"seed": 123, "difficulty": "medium", "family": "pratt"})
    assert response.status_code == 200
    body = response.json()
    assert body["family"] == "pratt"
    assert body["problem_type"] == "joints"
    assert len(body["problem"]["joints"]) >= 5
    assert "solution" not in body


def test_crossing_family_api_preserves_unconnected_bar_metadata():
    response = client.get("/api/problem", params={"seed": 19, "difficulty": "medium", "family": "crossing"})
    assert response.status_code == 200
    problem = response.json()["problem"]
    assert len(problem["non_joint_crossings"]) == 1
    assert all(len(pair) == 2 for pair in problem["non_joint_crossings"])


def test_random_family_solution_recreates_the_exact_displayed_problem():
    seed = 8761
    problem = client.get("/api/problem", params={"seed": seed, "difficulty": "hard"}).json()
    same_problem = generate_truss(seed, "hard", problem["family"], include_zero_force=False)
    assert same_problem.to_dict() == problem["problem"]
    expected = solve_truss(same_problem)
    revealed = client.get(f"/api/problem/{seed}/solution", params={
        "difficulty": "hard", "family": problem["family"], "problem_type": "joints", "method": "joints"}).json()
    assert revealed["solution"]["member_forces"] == pytest.approx(expected["member_forces"])


def test_zero_force_problem_and_solution_are_deterministic_and_hidden_until_requested():
    params = {"seed": 773, "difficulty": "medium", "family": "howe", "problem_type": "zero_force"}
    problem = client.get("/api/problem", params=params)
    assert problem.status_code == 200
    assert "solution" not in problem.json()
    solution = client.get("/api/problem/773/solution", params={**params, "method": "joints"})
    assert solution.status_code == 200
    assert solution.headers["cache-control"] == "no-store"
    assert "zero" in solution.json()["solution"]["force_type"].values()


def test_sections_endpoint_returns_a_free_body_section():
    problem = client.get("/api/problem", params={"seed": 44, "difficulty": "hard", "family": "warren", "problem_type": "sections"}).json()
    assert len(problem["target_members"]) == 3
    response = client.get(f"/api/problem/{problem['seed']}/solution", params={
        "difficulty": problem["difficulty"], "family": problem["family"],
        "problem_type": problem["problem_type"], "method": "sections"})
    assert response.status_code == 200
    assert response.json()["solution"]["method"] == "sections"
    assert any("section" in step for step in response.json()["solution"]["steps"])


def test_api_rejects_unknown_family_difficulty_and_problem_type():
    assert client.get("/api/problem", params={"family": "kingpost"}).status_code == 422
    assert client.get("/api/problem", params={"difficulty": "expert"}).status_code == 422
    assert client.get("/api/problem", params={"problem_type": "bending"}).status_code == 422


@pytest.mark.parametrize("task", ["mixed", "sections", "reactions", "joints", "zero_force"])
def test_versioned_practice_replay(task):
    params = dict(seed=412, difficulty="hard", family="diamond", problem_type=task, version="v1")
    body = client.get("/api/problem", params=params).json()
    assert body["problem_id"] == f"v1.412.hard.diamond.{task}"
    assert body == client.get("/api/problem", params=params).json()
    method = "sections" if task in ("mixed", "sections") else "joints"
    result = client.get("/api/problem/412/solution", params={**params, "method": method}).json()["solution"]
    if task == "reactions":
        assert len(result["steps"]) == 1
    if method == "sections":
        cut = next(step["section"] for step in result["steps"] if step["section"])
        assert body["target_members"] == cut["member_ids"]
    if task in ("mixed", "zero_force"):
        assert any("Zero-force member at" in step["title"] for step in result["steps"])


def test_unknown_generator_version_rejected():
    assert client.get("/api/problem", params={"version":"v999"}).status_code == 422


def test_v2_section_targets_and_replay():
    params=dict(seed=42,family="inverted",difficulty="hard",problem_type="mixed",version="v2")
    problem=client.get("/api/problem",params=params).json()
    assert problem==client.get("/api/problem",params=params).json()
    assert problem["problem_id"]=="v2.42.hard.inverted.mixed"
    response=client.get("/api/problem/42/solution",params={**params,"method":"sections"})
    assert response.headers["cache-control"]=="no-store"
    cuts=[s["section"] for s in response.json()["solution"]["steps"] if s["section"]]
    assert len(cuts)==2
    assert set(problem["target_members"])==set(cuts[0]["member_ids"]+cuts[1]["member_ids"])
    assert client.get("/api/problem",params={**params,"version":"v1"}).status_code==422


def test_v1_mixed_problem_geometry_and_loads_fixture():
    import hashlib
    import json
    truss = generate_truss(412, "hard", "diamond", True, "sections")
    payload = json.dumps(truss.to_dict(), sort_keys=True).encode()
    assert hashlib.sha256(payload).hexdigest() == "8a398ca74446e8677d3599a591f2de307bd2d26471b5858ba8807d8220be99de"
