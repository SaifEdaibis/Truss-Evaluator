import os
import secrets
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from .schemas import Difficulty, Family, ProblemResponse, ProblemType, SolutionResponse
from .generator import family_for_seed, generate_truss
from .truss import solve_truss

app = FastAPI(title="Truss Evaluator API", version="0.1.0")
allowed_origins = [origin.strip() for origin in os.getenv("TRUSS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
allowed_origins = allowed_origins or ["http://localhost:5173"]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_methods=["GET"], allow_headers=["Accept"])


@app.get("/api/problem")
def problem(response: Response, seed: int | None = None, difficulty: Difficulty = Query("easy"),
            family: Family | None = Query(None), problem_type: ProblemType = Query("joints")) -> ProblemResponse:
    try:
        response.headers["Cache-Control"] = "no-store"
        chosen_seed = seed if seed is not None else secrets.randbits(32)
        chosen_family = family or family_for_seed(chosen_seed)
        truss = generate_truss(chosen_seed, difficulty, chosen_family, problem_type == "zero_force",
                               "sections" if problem_type == "sections" else "joints")
        target_members = None
        if problem_type == "sections":
            sectioned = solve_truss(truss, method="sections")
            target_members = next(step["section"]["member_ids"] for step in sectioned["steps"]
                                  if "section" in step)
        return ProblemResponse(problem=truss.to_dict(), seed=chosen_seed, difficulty=difficulty,
                               family=chosen_family, problem_type=problem_type, target_members=target_members)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate a stable truss; please try again") from exc


@app.get("/api/problem/{seed}/solution")
def solution(seed: int, response: Response,
             difficulty: Difficulty = Query("easy"), method: Literal["joints", "sections"] = Query("joints"),
             family: Family = Query(...), problem_type: ProblemType = Query("joints")) -> SolutionResponse:
    try:
        if (problem_type == "sections") != (method == "sections"):
            raise HTTPException(422, "Choose the solution method that matches the generated problem type")
        truss = generate_truss(seed, difficulty, family, problem_type == "zero_force", method)
        response.headers["Cache-Control"] = "no-store"
        return SolutionResponse(solution=solve_truss(truss, method=method))
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate a stable truss; please try again") from exc
