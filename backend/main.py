import os
from hashlib import sha256
import secrets
from random import Random
from . import advanced
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from .schemas import Difficulty, Family, ProblemResponse, ProblemType, SolutionResponse
from .generator import family_for_seed, generate_solved
from .practice import answer_key, grade, Submission
from . import exam
from .freebody import prepare_lesson
from .frames.routes import router as frame_router
from .schemas import ExamCategory, ExamResponse


app = FastAPI(title="Truss Evaluator API", version="0.1.0")
app.include_router(frame_router)
allowed_origins = [origin.strip() for origin in os.getenv("TRUSS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
allowed_origins = allowed_origins or ["http://localhost:5173"]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_methods=["GET","POST"], allow_headers=["Accept","Content-Type"])


def section_targets(result, category):
    if category not in ("sections", "mixed"):
        return None
    return list(dict.fromkeys(member for step in result["steps"] if "section" in step
                              for member in step["section"]["member_ids"]))


def worked_response(truss, result, category, item=None):
    targets = item["targets"] if item else section_targets(result, category)
    fields = answer_key(truss, result, category, targets, item)
    result["requested_answers"] = {
        key: ", ".join(sorted(value)) if isinstance(value, set) else value
        for key, (_, value) in fields.items()
    }
    return SolutionResponse(solution=prepare_lesson(truss, result))


def exam_item(seed, difficulty, category):
    try:
        return exam.generate(seed,difficulty,category)
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate this exercise. Try another seed.") from exc


@app.get("/api/v3/exam")
def exam_problem(response: Response, seed: int | None = Query(None, ge=0, le=2**32-1),
                 difficulty: Difficulty = "medium", category: ExamCategory = "mixed", concept: str | None = None) -> ExamResponse:
    if concept:
        pool = exam.compatible(difficulty, category)
        if concept not in pool:
            raise HTTPException(422, "Concept unavailable for this difficulty and category")
        # Select an existing versioned seed without changing replay semantics.
        for _ in range(512):
            candidate = secrets.randbits(32) if seed is None else seed
            if Random(candidate).choice(pool) == concept:
                seed = candidate
                break
            if seed is not None:
                raise HTTPException(422, "Concept conflicts with this problem ID")
        else:
            raise HTTPException(503, "Could not select this concept. Try again.")
    seed = secrets.randbits(32) if seed is None else seed
    truss, result, item = exam_item(seed,difficulty,category)
    drawing = truss.to_dict()
    if item["beam"]:
        drawing["loads"] = []
    elif item["unknown_load"]:
        l = drawing["loads"][0]
        magnitude = abs(l["fx"])+abs(l["fy"])
        l["fx"],l["fy"] = l["fx"]/magnitude,l["fy"]/magnitude
    response.headers["Cache-Control"] = "no-store"
    fields = answer_key(truss,result,category,item["targets"],item)
    if "zero" in item["objective"]:
        item = {**item, "targets":[]}
    return ExamResponse(answer_fields=[f for f,_ in fields.values()],problem_id=f"v3.{seed}.{difficulty}.{category}",problem=drawing,exam=item,
                        seed=seed,difficulty=difficulty,problem_type=category,
                        family=item["family"],target_members=item["targets"])


@app.get("/api/v3/exam/{seed}/solution")
def exam_solution(response: Response, seed: Annotated[int, Path(ge=0, le=2**32-1)],
                  difficulty: Difficulty = "medium", category: ExamCategory = "mixed") -> SolutionResponse:
    t,result,item = exam_item(seed,difficulty,category)
    result["applied_loads"]=t.to_dict()["loads"]
    response.headers["Cache-Control"] = "no-store"
    return worked_response(t, result, category, item)


@app.get("/api/problem",response_model_exclude_unset=True)
def problem(response: Response, seed: int | None = Query(None, ge=0, le=2**32-1), difficulty: Difficulty = Query("easy"),
            version: Literal["v1","v2"] | None = Query(None), family: Family | None = Query(None), problem_type: ProblemType = Query("joints")) -> ProblemResponse:
    try:
        response.headers["Cache-Control"] = "no-store"
        version = version or ("v1" if seed is not None and family not in advanced.NEW else "v2")
        chosen_seed = seed if seed is not None else secrets.randbits(32)
        chosen_family = family or (Random(chosen_seed).choice(advanced.FAMILIES_V2) if version=="v2" else family_for_seed(chosen_seed))
        truss, result = advanced.generate(chosen_seed,difficulty,chosen_family,problem_type) if version=="v2" else generate_solved(chosen_seed, difficulty, chosen_family, problem_type in ("zero_force", "mixed"),
                               "sections" if problem_type in ("sections", "mixed") else "joints")
        target_members = section_targets(result, problem_type)
        geometry_key=sha256(repr(advanced.signature(truss)).encode()).hexdigest()[:24] if version=="v2" else None
        fields = answer_key(truss,result,problem_type,target_members)
        return ProblemResponse(answer_fields=[f for f,_ in fields.values()],geometry_key=geometry_key,problem_id=f"{version}.{chosen_seed}.{difficulty}.{chosen_family}.{problem_type}", problem=truss.to_dict(), seed=chosen_seed, difficulty=difficulty,
                               family=chosen_family, problem_type=problem_type, target_members=target_members)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate a stable truss; please try again") from exc


@app.get("/api/problem/{seed}/solution")
def solution(seed: Annotated[int, Path(ge=0, le=2**32-1)], response: Response,
             version: Literal["v1","v2"] = Query("v1"),
             difficulty: Difficulty = Query("easy"), method: Literal["joints", "sections"] = Query("joints"),
             family: Family = Query(...), problem_type: ProblemType = Query("joints")) -> SolutionResponse:
    try:
        response.headers["Cache-Control"] = "no-store"
        if (problem_type in ("sections", "mixed")) != (method == "sections"):
            raise HTTPException(422, "Choose the solution method that matches the generated problem type")
        if version=="v2":
            truss, result=advanced.generate(seed,difficulty,family,problem_type)
            return worked_response(truss, result, problem_type)
        truss, result = generate_solved(seed, difficulty, family, problem_type in ("zero_force", "mixed"), method)
        if problem_type == "reactions":
            result["steps"] = result["steps"][:1]
        if problem_type in ("zero_force", "mixed"):
            tip = truss.joints[-1]
            inclined = truss.members[-1]
            result["steps"].insert(1, {
                "title": f"Zero-force member at {tip.id}", "joint": tip.id,
                "detail": f"The applied load and lower chord at {tip.id} are horizontal. "
                          f"Only {inclined.start}{inclined.end} contributes a vertical component. "
                          "Vertical equilibrium requires its axial force to be zero.",
                "values": {inclined.id: result["member_forces"][inclined.id]}})
        return worked_response(truss, result, problem_type)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate a stable truss; please try again") from exc

@app.get("/api/concepts")
def concepts(difficulty: Difficulty, category: ExamCategory):
    return exam.compatible(difficulty, category)


@app.post("/api/check/{problem_id}")
def check(problem_id: str, submission: Submission):
    import re
    from typing import get_args
    parts = problem_id.split(".")
    if len(parts) not in (4, 5) or not re.fullmatch(r"[0-9]{1,10}",parts[1]):
        raise HTTPException(422, "Invalid problem identifier")
    version, seed, level, *tail = parts
    seed = int(seed)
    if seed >= 2**32 or level not in get_args(Difficulty):
        raise HTTPException(422, "Invalid problem identifier")
    try:
        if version == "v3" and len(tail)==1 and tail[0] in get_args(ExamCategory):
            category = tail[0]
            t,result,item = exam_item(seed,level,category)
            fields = answer_key(t,result,category,item["targets"],item)
        elif version in ("v1","v2") and len(tail)==2 and tail[0] in get_args(Family) and tail[1] in get_args(ProblemType):
            family,category = tail
            cuts = category in ("sections","mixed")
            t,result = (advanced.generate(seed,level,family,category) if version=="v2" else
                        generate_solved(seed,level,family,category in ("mixed","zero_force"),"sections" if cuts else "joints"))
            targets = section_targets(result, category)
            fields = answer_key(t,result,category,targets)
        else:
            raise ValueError("Unsupported problem identifier")
        return {"correct": grade(fields, submission.answers)}
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, "Check the identifier, numerical values and member names") from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not reconstruct this exercise") from exc
