"""Validated API response contracts."""
from typing import Literal

from pydantic import BaseModel, Field, root_validator


Difficulty = Literal["easy", "medium", "hard"]
Family = Literal["warren", "pratt", "howe", "gable", "polygonal", "crossing", "diamond", "k_braced"]
ProblemType = Literal["reactions", "joints", "sections", "zero_force"]


class JointResponse(BaseModel):
    id: str
    x: float
    y: float


class MemberResponse(BaseModel):
    id: str
    start: str
    end: str


class SupportResponse(BaseModel):
    joint: str
    kind: Literal["pin", "roller"]


class LoadResponse(BaseModel):
    joint: str
    fx: float
    fy: float

    @root_validator(skip_on_failure=True)
    def require_nonzero_axis_aligned_load(cls, values):
        fx, fy = values.get("fx"), values.get("fy")
        if fx == 0 and fy == 0:
            raise ValueError("Applied loads must be nonzero")
        if fx != 0 and fy != 0:
            raise ValueError("Applied loads must be horizontal or vertical")
        return values


class TrussResponse(BaseModel):
    name: str
    joints: list[JointResponse]
    members: list[MemberResponse]
    supports: list[SupportResponse]
    loads: list[LoadResponse]
    non_joint_crossings: list[list[str]] = Field(default_factory=list)


class ProblemResponse(BaseModel):
    problem: TrussResponse
    seed: int
    difficulty: Difficulty
    family: Family
    problem_type: ProblemType
    target_members: list[str] | None = None


class EquationTerm(BaseModel):
    unknown: str
    coefficient: float


class EquilibriumEquation(BaseModel):
    axis: Literal["x", "y", "moment"]
    terms: list[EquationTerm]
    rhs: float


class MemberContribution(BaseModel):
    member: str
    fx_coefficient: float
    fy_coefficient: float
    force: float
    moment_coefficient: float | None = None


class SectionData(BaseModel):
    joint_ids: list[str]
    member_ids: list[str]
    pivot_joint: str


class SolutionStep(BaseModel):
    title: str
    detail: str
    values: dict[str, float] | None = None
    equations: list[EquilibriumEquation] | None = None
    members: list[MemberContribution] | None = None
    section: SectionData | None = None
    show_reactions: bool = False


class SolutionResult(BaseModel):
    member_forces: dict[str, float]
    reactions: dict[str, float]
    force_type: dict[str, Literal["tension", "compression", "zero"]]
    steps: list[SolutionStep]
    checks: dict[str, float]
    method: Literal["joints", "sections"]


class SolutionResponse(BaseModel):
    solution: SolutionResult
