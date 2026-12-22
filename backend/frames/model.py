"""Planar rigid bodies. Stations on a polyline locate actions, bends and pins (m, kN, kN·m)."""
from dataclasses import dataclass
from math import dist, isfinite
from typing import Literal

from ..model import Support

Point = tuple[float, float]


@dataclass(frozen=True)
class Pin:
    at: str
    first: str
    second: str


@dataclass(frozen=True)
class Load:
    body: str
    at: str
    kind: Literal["force", "udl", "couple"]
    value: float  # signed kN, kN/m or kN·m
    axis: Literal["x", "y", "m"]
    end: str | None = None


@dataclass(frozen=True)
class Frame:
    points: dict[str, Point]
    bodies: dict[str, tuple[str, ...]]
    pins: tuple[Pin, ...]
    supports: tuple[Support, ...]
    loads: tuple[Load, ...]

    def owners(self, at):
        return [body for body, path in self.bodies.items() if at in path]

    def validate(self):
        if not self.bodies or not self.points or any(len(p) != 2 or not all(map(isfinite, p))
                                                      for p in self.points.values()):
            raise ValueError("Invalid station coordinates")
        if len(set(self.points.values())) != len(self.points):
            raise ValueError("Coincident stations")
        for path in self.bodies.values():
            if len(set(path)) != len(path) or len(path) < 2 or not set(path) <= self.points.keys():
                raise ValueError("Invalid member path")
        if set(self.points) != {at for path in self.bodies.values() for at in path}:
            raise ValueError("Unused station")
        pinned = {p.at for p in self.pins}
        if len(pinned) != len(self.pins) or pinned != {p for p in self.points if len(self.owners(p)) > 1}:
            raise ValueError("Shared stations require one internal pin")
        for p in self.pins:
            if p.first == p.second or set(self.owners(p.at)) != {p.first, p.second}:
                raise ValueError("Invalid pin ownership")
        connected = {next(iter(self.bodies))}
        for _ in self.pins:
            for p in self.pins:
                if connected.intersection((p.first,p.second)):
                    connected.update((p.first,p.second))
        if connected != set(self.bodies):
            raise ValueError("Disconnected frame bodies")
        if len({s.joint for s in self.supports}) != len(self.supports):
            raise ValueError("Duplicate support")
        for s in self.supports:
            if len(self.owners(s.joint)) != 1 or s.kind not in {"pin", "fixed", "rocker", "roller"}:
                raise ValueError("Invalid support")
            if s.surface_deg not in (0, 90, -90, 180):
                raise ValueError("Specify a horizontal or vertical support surface")
        for load in self.loads:
            path = self.bodies.get(load.body, ())
            if load.at not in path or not isfinite(load.value) or load.value == 0:
                raise ValueError("Invalid applied load")
            if (load.kind, load.axis) not in {("force","x"), ("force","y"), ("couple","m"),
                                             ("udl","x"), ("udl","y")}:
                raise ValueError("Invalid load direction")
            if load.kind == "udl":
                if load.end not in path or abs(path.index(load.end) - path.index(load.at)) != 1:
                    raise ValueError("UDL requires a single member segment")
                a, b = self.points[load.at], self.points[load.end]
                if (load.axis == "y" and a[1] != b[1]) or (load.axis == "x" and a[0] != b[0]):
                    raise ValueError("UDL requires a transverse axis-aligned segment")
            elif load.end is not None:
                raise ValueError("Unexpected loaded length")

    def two_force(self, body):
        """An unloaded body with two distinct force-only attachments."""
        sites = [p.at for p in self.pins if body in (p.first, p.second)]
        supports = [s for s in self.supports if body in self.owners(s.joint)]
        if any(l.body == body for l in self.loads) or any(s.kind == "fixed" for s in supports):
            return None
        sites.extend(s.joint for s in supports)
        return tuple(sites) if len(sites) == 2 else None


@dataclass(frozen=True)
class Action:
    body: str
    point: Point
    fx: float = 0
    fy: float = 0
    moment: float = 0
    unknown: str | None = None

    def about(self, origin):
        return (self.point[0]-origin[0])*self.fy - (self.point[1]-origin[1])*self.fx + self.moment


def actions(frame):
    for s in frame.supports:
        at = frame.points[s.joint]
        body, = frame.owners(s.joint)
        basis = Support(s.joint, "pin").basis() if s.kind == "fixed" else s.basis()
        for name, fx, fy in basis:
            yield Action(body, at, round(fx, 15), round(fy, 15), unknown=name)
        if s.kind == "fixed":
            yield Action(body, at, moment=1, unknown=f"M{s.joint}")
    for p in frame.pins:
        for body, sign in ((p.first, 1), (p.second, -1)):
            for axis in ("x", "y"):
                yield Action(body, frame.points[p.at], sign if axis == "x" else 0,
                             sign if axis == "y" else 0, unknown=p.at+axis)
    for load in frame.loads:
        at = frame.points[load.at]
        value = load.value
        if load.kind == "udl":
            end = frame.points[load.end]
            value *= dist(at, end)
            at = ((at[0]+end[0])/2, (at[1]+end[1])/2)
        yield Action(load.body, at, value if load.axis == "x" else 0,
                     value if load.axis == "y" else 0, value if load.axis == "m" else 0)
