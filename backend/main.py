import os
import secrets
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from .schemas import Difficulty, Family, ProblemResponse, ProblemType, SolutionResponse
from .generator import family_for_seed, generate_solved


app = FastAPI(title="Truss Evaluator API", version="0.1.0")
allowed_origins = [origin.strip() for origin in os.getenv("TRUSS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
allowed_origins = allowed_origins or ["http://localhost:5173"]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_methods=["GET"], allow_headers=["Accept"])


@app.get("/api/problem")
def problem(response: Response, seed: int | None = Query(None, ge=0, le=2**32-1), difficulty: Difficulty = Query("easy"),
            version: Literal["v1"] = Query("v1"), family: Family | None = Query(None), problem_type: ProblemType = Query("joints")) -> ProblemResponse:
    try:
        response.headers["Cache-Control"] = "no-store"
        chosen_seed = seed if seed is not None else secrets.randbits(32)
        chosen_family = family or family_for_seed(chosen_seed)
        truss, result = generate_solved(chosen_seed, difficulty, chosen_family, problem_type in ("zero_force", "mixed"),
                               "sections" if problem_type in ("sections", "mixed") else "joints")
        target_members = None
        if problem_type in ("sections", "mixed"):
            target_members = next(step["section"]["member_ids"] for step in result["steps"]
                                  if "section" in step)
        return ProblemResponse(problem_id=f"{version}.{chosen_seed}.{difficulty}.{chosen_family}.{problem_type}", problem=truss.to_dict(), seed=chosen_seed, difficulty=difficulty,
                               family=chosen_family, problem_type=problem_type, target_members=target_members)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate a stable truss; please try again") from exc


@app.get("/api/problem/{seed}/solution")
def solution(seed: Annotated[int, Path(ge=0, le=2**32-1)], response: Response,
             version: Literal["v1"] = Query("v1"),
             difficulty: Difficulty = Query("easy"), method: Literal["joints", "sections"] = Query("joints"),
             family: Family = Query(...), problem_type: ProblemType = Query("joints")) -> SolutionResponse:
    try:
        if (problem_type in ("sections", "mixed")) != (method == "sections"):
            raise HTTPException(422, "Choose the solution method that matches the generated problem type")
        truss, result = generate_solved(seed, difficulty, family, problem_type in ("zero_force", "mixed"), method)
        response.headers["Cache-Control"] = "no-store"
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
