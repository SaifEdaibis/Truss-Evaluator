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


app = FastAPI(title="Truss Evaluator API", version="0.1.0")
allowed_origins = [origin.strip() for origin in os.getenv("TRUSS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
allowed_origins = allowed_origins or ["http://localhost:5173"]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_methods=["GET"], allow_headers=["Accept"])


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
        target_members = None
        if problem_type in ("sections", "mixed"):
            target_members = list(dict.fromkeys(mid for step in result["steps"] if "section" in step
                                               for mid in step["section"]["member_ids"]))
        geometry_key=sha256(repr(advanced.signature(truss)).encode()).hexdigest()[:24] if version=="v2" else None
        return ProblemResponse(geometry_key=geometry_key,problem_id=f"{version}.{chosen_seed}.{difficulty}.{chosen_family}.{problem_type}", problem=truss.to_dict(), seed=chosen_seed, difficulty=difficulty,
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
            _, result=advanced.generate(seed,difficulty,family,problem_type)
            return SolutionResponse(solution=result)
        truss, result = generate_solved(seed, difficulty, family, problem_type in ("zero_force", "mixed"), method)
        if problem_type == "reactions":
            result["steps"] = result["steps"][:1]
        if problem_type in ("zero_force", "mixed"):
            tip = truss.joints[-1]
            inclined = truss.members[-1]
            result["steps"].insert(1, {
                "title": f"Zero-force member at {tip.id}",
                "detail": f"The applied load and lower chord at {tip.id} are horizontal. "
                          f"Only {inclined.start}{inclined.end} contributes a vertical component. "
                          "Vertical equilibrium requires its axial force to be zero.",
                "values": {inclined.id: result["member_forces"][inclined.id]}})
        return SolutionResponse(solution=result)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate a stable truss; please try again") from exc
