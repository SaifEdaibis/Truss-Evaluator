from secrets import randbits
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response

from ..schemas import Difficulty
from .generator import generate
from .worked import lesson

router = APIRouter(prefix="/api/f1/frames", tags=["Frames"])
Seed = Annotated[int, Path(ge=0, le=2**32-1)]


def exercise(response, seed, difficulty):
    response.headers["Cache-Control"] = "no-store"
    try:
        return generate(seed,difficulty)
    except RuntimeError as exc:
        raise HTTPException(503, "Could not generate this frame. Try another problem.") from exc


@router.get("")
def question(response: Response, difficulty: Difficulty = "easy",
             seed: int | None = Query(None, ge=0, le=2**32-1)):
    return exercise(response, randbits(32) if seed is None else seed, difficulty).question()


@router.get("/{seed}/solution")
def solution(response: Response, seed: Seed, difficulty: Difficulty = "easy"):
    e = exercise(response,seed,difficulty)
    return {"problem_id":f"f1.{seed}.{difficulty}", **lesson(e)}
