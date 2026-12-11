"""Immutable plane-truss model. Lengths in metres, forces in kN."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any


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
    kind: str  # pin or roller; roller constrains vertical motion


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
                "supports": [asdict(x) for x in self.supports], "loads": [asdict(x) for x in self.loads],
                "non_joint_crossings": [list(pair) for pair in self.non_joint_crossings]}


class InvalidTruss(ValueError):
    pass


