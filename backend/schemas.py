"""Validated API response contracts."""
from typing import Literal

from pydantic import BaseModel, Field, FiniteFloat, model_validator


Difficulty = Literal["easy", "medium", "hard"]
Family = Literal["warren", "pratt", "howe", "gable", "polygonal", "crossing", "diamond", "k_braced", "cantilever", "overhang", "inverted", "bowstring", "hybrid", "irregular"]
ProblemType = Literal["reactions", "joints", "sections", "zero_force", "mixed"]
ExamCategory = Literal["mixed","reactions","joints","sections","zero_force","transfer","materials","inverse"]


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
    kind: Literal["pin", "roller", "rocker"]
    surface_deg: float | None = None


class LoadResponse(BaseModel):
    joint: str
    fx: FiniteFloat
    fy: FiniteFloat

    @model_validator(mode="after")
    def require_nonzero_axis_aligned_load(self):
        fx, fy = self.fx, self.fy
        if fx == 0 and fy == 0:
            raise ValueError("Applied loads must be nonzero")
        if fx != 0 and fy != 0:
            raise ValueError("Applied loads must be horizontal or vertical")
        return self


class TrussResponse(BaseModel):
    name: str
    joints: list[JointResponse]
    members: list[MemberResponse]
    supports: list[SupportResponse]
    loads: list[LoadResponse]
    non_joint_crossings: list[list[str]] = Field(default_factory=list)


class AnswerField(BaseModel):
    key: str
    label: str
    unit: str
    kind: Literal["number", "classification", "members"]


class ProblemResponse(BaseModel):
    answer_fields: list[AnswerField] = Field(default_factory=list)
    geometry_key: str | None = None
    problem_id: str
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
    joint: str | None = None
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


class BodyForce(BaseModel):
    symbol: str
    joint: str
    kind: Literal["applied", "reaction", "member"]
    ux: float
    uy: float
    known_kN: float | None
    # Signed geometric differences to the other endpoint for a member.
    delta: tuple[float, float] | None = None


class Projection(BaseModel):
    symbol: str
    coefficient: float
    offset: tuple[float, float] | None = None


class Balance(BaseModel):
    rhs: float
    axis: Literal["x", "y", "moment", "normal"]
    direction: tuple[float, float] | None = None
    pivot: str | None = None
    terms: list[Projection]


class FreeBody(BaseModel):
    kind: Literal["global", "section", "joint", "hinge"]
    joints: list[str]
    forces: list[BodyForce]
    balances: list[Balance]


class SolutionStep(BaseModel):
    bodies: list[FreeBody] = Field(default_factory=list)
    algebra: list[str] = Field(default_factory=list)
    joint: str | None = None
    title: str
    detail: str
    values: dict[str, float] | None = None
    equations: list[EquilibriumEquation] | None = None
    members: list[MemberContribution] | None = None
    section: SectionData | None = None
    show_reactions: bool = False


class TensileResult(BaseModel):
    governing: str
    factor: float
    limit_mpa: float
    required_mm2: float
    increment_mm: float
    previous_mm2: float


class AxialResult(BaseModel):
    member: str
    service_ratio: float
    length_m: float
    area_mm2: float
    size_mm: float
    modulus_mpa: float
    stress_mpa: float
    strain: float
    delta_mm: float
    design: TensileResult | None


class SolutionResult(BaseModel):
    strategy: str = ""
    requested_answers: dict[str, float | str] = Field(default_factory=dict)
    axial_result: AxialResult | None = None
    applied_loads: list[LoadResponse] | None = None
    member_forces: dict[str, float]
    reactions: dict[str, float]
    force_type: dict[str, Literal["tension", "compression", "zero"]]
    steps: list[SolutionStep]
    checks: dict[str, float]
    method: Literal["joints", "sections"]


class SolutionResponse(BaseModel):
    solution: SolutionResult


class BeamDiagram(BaseModel):
    left: str
    right: str
    span: float
    udl: float
    point: float
    station: float


class SectionDiagram(BaseModel):
    kind: str
    variable: str
    width: float
    depth: float
    flange: float
    size: float | None


class ExamItem(BaseModel):
    title: str
    intro: str
    parts: list[str]
    objective: str
    fingerprint: str
    geometry_key: str
    beam: BeamDiagram | None
    section: SectionDiagram | None
    unknown_load: bool
    targets: list[str]
    family: str


class ExamResponse(BaseModel):
    answer_fields: list[AnswerField] = Field(default_factory=list)
    problem_id: str
    problem: TrussResponse
    exam: ExamItem
    seed: int
    difficulty: Difficulty
    problem_type: ExamCategory
    family: str
    target_members: list[str]
