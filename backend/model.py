"""Immutable plane-truss model. Lengths in metres, forces in kN."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any
from math import cos, sin, radians


@dataclass(frozen=True)
class Joint:
    id: str
    x: float
    y: float


@dataclass(frozen=True)
class Member:
    id: str
    start: str
    end: str


@dataclass(frozen=True)
class Support:
    joint: str
    kind: str
    surface_deg: float | None = None  # None identifies the historical bilateral constraint.

    def __post_init__(self):
        if self.kind == "rocker" and self.surface_deg is None:
            object.__setattr__(self, "surface_deg", 0.0)

    def basis(self) -> list[tuple[str, float, float]]:
        prefix = f"R{self.joint}"
        if self.kind == "pin":
            return [(prefix+"x", 1., 0.), (prefix+"y", 0., 1.)]
        if self.surface_deg is None:
            return [(prefix+"y", 0., 1.)]
        angle = radians(self.surface_deg)
        return [(prefix+"n", -sin(angle), cos(angle))]


@dataclass(frozen=True)
class Load:
    joint: str
    fx: float = 0.0
    fy: float = 0.0


@dataclass(frozen=True)
class Truss:
    joints: tuple[Joint, ...]
    members: tuple[Member, ...]
    supports: tuple[Support, ...]
    loads: tuple[Load, ...]
    name: str = "Triangular truss"
    non_joint_crossings: tuple[tuple[str, str], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "joints": [asdict(x) for x in self.joints],
                "members": [asdict(x) for x in self.members],
                "supports": [{k: v for k, v in asdict(x).items() if v is not None} for x in self.supports], "loads": [asdict(x) for x in self.loads],
                "non_joint_crossings": [list(pair) for pair in self.non_joint_crossings]}


class InvalidTruss(ValueError):
    pass


