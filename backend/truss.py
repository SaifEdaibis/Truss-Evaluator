"""Planar truss generation, validation, and equilibrium solver."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import hypot, isfinite
from typing import Any

import numpy as np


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


def _is_finite_number(value: Any) -> bool:
    try:
        return isfinite(value)
    except (TypeError, ValueError, OverflowError):
        return False


def _segments_cross(a: Joint, b: Joint, c: Joint, d: Joint, length_tolerance: float) -> bool:
    cross_tolerance = length_tolerance * max(hypot(b.x-a.x, b.y-a.y), hypot(d.x-c.x, d.y-c.y), 1.0)

    def orientation(p: Joint, q: Joint, r: Joint) -> float:
        return (q.x-p.x)*(r.y-p.y) - (q.y-p.y)*(r.x-p.x)

    def on_segment(p: Joint, q: Joint, r: Joint) -> bool:
        return (min(p.x, q.x)-length_tolerance <= r.x <= max(p.x, q.x)+length_tolerance
                and min(p.y, q.y)-length_tolerance <= r.y <= max(p.y, q.y)+length_tolerance)

    o1, o2, o3, o4 = orientation(a, b, c), orientation(a, b, d), orientation(c, d, a), orientation(c, d, b)
    if ((o1 > cross_tolerance and o2 < -cross_tolerance or o1 < -cross_tolerance and o2 > cross_tolerance)
            and (o3 > cross_tolerance and o4 < -cross_tolerance or o3 < -cross_tolerance and o4 > cross_tolerance)):
        return True
    return ((abs(o1) <= cross_tolerance and on_segment(a, b, c))
            or (abs(o2) <= cross_tolerance and on_segment(a, b, d))
            or (abs(o3) <= cross_tolerance and on_segment(c, d, a))
            or (abs(o4) <= cross_tolerance and on_segment(c, d, b)))


def _assemble(truss: Truss) -> tuple[np.ndarray, np.ndarray, list[str]]:
    joints = {j.id: j for j in truss.joints}
    unknowns = [m.id for m in truss.members]
    for s in truss.supports:
        unknowns.extend([f"R{s.joint}x", f"R{s.joint}y"] if s.kind == "pin" else [f"R{s.joint}y"])
    row = {j.id: 2 * i for i, j in enumerate(truss.joints)}
    A = np.zeros((2 * len(truss.joints), len(unknowns)), dtype=float)
    b = np.zeros(2 * len(truss.joints), dtype=float)
    idx = {name: i for i, name in enumerate(unknowns)}
    for m in truss.members:
        if m.start not in joints or m.end not in joints:
            raise InvalidTruss(f"Member {m.id} references an unknown joint")
        a, z = joints[m.start], joints[m.end]
        length = hypot(z.x - a.x, z.y - a.y)
        if length < 1e-9:
            raise InvalidTruss(f"Member {m.id} has zero length")
        cx, cy = (z.x - a.x) / length, (z.y - a.y) / length
        A[row[m.start], idx[m.id]] += cx
        A[row[m.start] + 1, idx[m.id]] += cy
        A[row[m.end], idx[m.id]] -= cx
        A[row[m.end] + 1, idx[m.id]] -= cy
    for s in truss.supports:
        if s.joint not in joints or s.kind not in ("pin", "roller"):
            raise InvalidTruss("Support must be a pin or vertical roller at an existing joint")
        if s.kind == "pin":
            A[row[s.joint], idx[f"R{s.joint}x"]] = 1
        A[row[s.joint] + 1, idx[f"R{s.joint}y"]] = 1
    for load in truss.loads:
        if load.joint not in joints:
            raise InvalidTruss("Load references an unknown joint")
        b[row[load.joint]] -= load.fx
        b[row[load.joint] + 1] -= load.fy
    return A, b, unknowns


def validate_truss(truss: Truss) -> None:
    if not truss.joints or not truss.members:
        raise InvalidTruss("A truss must contain at least one joint and one member")
    j, m, r = len(truss.joints), len(truss.members), sum(2 if s.kind == "pin" else 1 for s in truss.supports)
    joint_ids = [x.id for x in truss.joints]
    member_ids = [x.id for x in truss.members]
    if any(not isinstance(key, str) or not key.strip() for key in joint_ids + member_ids):
        raise InvalidTruss("Joint and member IDs must be non-empty strings")
    if len(set(joint_ids)) != j or len(set(member_ids)) != m:
        raise InvalidTruss("Joint and member IDs must be unique")
    if any(not _is_finite_number(value) for joint in truss.joints for value in (joint.x, joint.y)):
        raise InvalidTruss("Joint coordinates must be finite numbers")
    if not isinstance(truss.name, str) or not truss.name.strip():
        raise InvalidTruss("Truss name must be a non-empty string")
    if len({support.joint for support in truss.supports}) != len(truss.supports):
        raise InvalidTruss("A joint may have only one support definition")
    joint_set = set(joint_ids)
    if any(support.joint not in joint_set or support.kind not in ("pin", "roller") for support in truss.supports):
        raise InvalidTruss("Each support must be a pin or roller attached to an existing joint")
    if any(member.start not in joint_set or member.end not in joint_set for member in truss.members):
        raise InvalidTruss("Every member endpoint must reference an existing joint")
    reaction_names = {f"R{support.joint}{axis}" for support in truss.supports
                      for axis in (("x", "y") if support.kind == "pin" else ("y",))}
    if set(member_ids) & reaction_names:
        raise InvalidTruss("Member IDs may not collide with support reaction IDs")
    if any(member.start == member.end for member in truss.members):
        raise InvalidTruss("A member must connect two distinct joints")
    edge_keys = [frozenset((member.start, member.end)) for member in truss.members]
    if len(set(edge_keys)) != len(edge_keys):
        raise InvalidTruss("Duplicate members connect the same pair of joints")
    if any(not _is_finite_number(load.fx) or not _is_finite_number(load.fy) for load in truss.loads):
        raise InvalidTruss("Applied loads must be finite numbers")
    if m + r != 2 * j:
        raise InvalidTruss(f"Truss is not statically determinate: m+r={m+r}, 2j={2*j}")
    A, _, _ = _assemble(truss)
    coordinate_scale = max(1.0, max(joint.x for joint in truss.joints)-min(joint.x for joint in truss.joints),
                           max(joint.y for joint in truss.joints)-min(joint.y for joint in truss.joints))
    coordinate_tolerance = 1e-10 * coordinate_scale
    for i, first in enumerate(truss.joints):
        for second in truss.joints[i+1:]:
            if hypot(first.x-second.x, first.y-second.y) <= coordinate_tolerance:
                raise InvalidTruss("Distinct joints may not occupy the same coordinates")
    joint_map = {joint.id: joint for joint in truss.joints}
    member_by_id = {member.id: member for member in truss.members}
    declared_crossings = {frozenset(pair) for pair in truss.non_joint_crossings}
    if any(len(pair) != 2 or pair[0] == pair[1] or any(mid not in member_by_id for mid in pair)
           for pair in truss.non_joint_crossings):
        raise InvalidTruss("A non-joint crossing must identify two distinct existing members")
    if len(declared_crossings) != len(truss.non_joint_crossings):
        raise InvalidTruss("Non-joint crossings must be unique")
    actual_crossings: set[frozenset[str]] = set()
    for i, first in enumerate(truss.members):
        for second in truss.members[i+1:]:
            if {first.start, first.end} & {second.start, second.end}:
                continue
            if _segments_cross(joint_map[first.start], joint_map[first.end],
                               joint_map[second.start], joint_map[second.end], coordinate_tolerance):
                pair = frozenset((first.id, second.id))
                # Shared-joint pairs have already been skipped; this is a true interior crossing.
                actual_crossings.add(pair)
                if pair not in declared_crossings:
                    raise InvalidTruss(f"Members {first.id} and {second.id} cross without a joint")
    if declared_crossings != actual_crossings:
        raise InvalidTruss("Declared non-joint crossings must match actual member intersections")
    if not np.isfinite(A).all():
        raise InvalidTruss("Equilibrium matrix contains non-finite values")
    singular_values = np.linalg.svd(A, compute_uv=False)
    if A.shape[0] != A.shape[1] or not singular_values.size:
        raise InvalidTruss("Truss equilibrium system is not square")
    # Relative singular-value threshold prevents units and coordinate scale from
    # changing rank decisions. A separate condition check avoids unstable solves.
    rank_tolerance = np.finfo(float).eps * max(A.shape) * singular_values[0]
    if singular_values[-1] <= rank_tolerance:
        raise InvalidTruss("Truss is unstable or its equilibrium equations are singular")
    if singular_values[0] / singular_values[-1] > 1e10:
        raise InvalidTruss("Truss geometry is too ill-conditioned for a reliable solution")


def solve_truss(truss: Truss, method: str = "joints") -> dict[str, Any]:
    if method not in ("joints", "sections"):
        raise ValueError("method must be joints or sections")
    validate_truss(truss)
    A, b, unknowns = _assemble(truss)
    try:
        x = np.linalg.solve(A, b)
    except np.linalg.LinAlgError as exc:
        raise InvalidTruss("Equilibrium system cannot be solved") from exc
    residual = A @ x - b
    force_scale = max(1.0, float(np.linalg.norm(b, ord=np.inf)), float(np.linalg.norm(x, ord=np.inf)))
    force_tolerance = 1e-9 * force_scale
    if not np.isfinite(x).all() or float(np.linalg.norm(residual, ord=np.inf)) > force_tolerance:
        raise InvalidTruss("Solution failed joint equilibrium check")
    result = dict(zip(unknowns, map(float, x)))
    forces = {m.id: result[m.id] for m in truss.members}
    reaction_ids = [f"R{s.joint}{axis}" for s in truss.supports
                    for axis in (("x", "y") if s.kind == "pin" else ("y",))]
    reactions = {key: result[key] for key in reaction_ids}
    # Independently check global force and moment equilibrium.
    fx = sum(l.fx for l in truss.loads) + sum(v for k, v in reactions.items() if k.endswith("x"))
    fy = sum(l.fy for l in truss.loads) + sum(v for k, v in reactions.items() if k.endswith("y"))
    coords = {j.id: j for j in truss.joints}
    moment_pivot = coords[truss.supports[0].joint]
    moment = sum((coords[l.joint].x-moment_pivot.x) * l.fy -
                 (coords[l.joint].y-moment_pivot.y) * l.fx for l in truss.loads)
    for k, v in reactions.items():
        joint, axis = k[1:-1], k[-1]
        pos = coords[joint]
        moment += (pos.x-moment_pivot.x) * v if axis == "y" else -(pos.y-moment_pivot.y) * v
    global_force_scale = max(1.0, sum(abs(l.fx) + abs(l.fy) for l in truss.loads),
                             sum(abs(value) for value in reactions.values()))
    global_moment_scale = max(1.0,
        sum(abs((coords[l.joint].x-moment_pivot.x) * l.fy) + abs((coords[l.joint].y-moment_pivot.y) * l.fx) for l in truss.loads),
        sum(abs((coords[k[1:-1]].x-moment_pivot.x) * value) + abs((coords[k[1:-1]].y-moment_pivot.y) * value)
            for k, value in reactions.items()))
    if abs(fx) > 1e-9 * global_force_scale or abs(fy) > 1e-9 * global_force_scale:
        raise InvalidTruss("Solution failed whole-truss force equilibrium check")
    if abs(moment) > 1e-9 * global_moment_scale:
        raise InvalidTruss("Solution failed whole-truss equilibrium check")
    force_classification_scale = max((abs(value) for value in forces.values()), default=0.0)
    zero_force_tolerance = max(1e-12, force_classification_scale * 1e-9)
    steps = _solution_steps(truss, forces, reactions)
    if method == "sections":
        steps = _section_solution_steps(truss, forces, reactions, steps[0])
    return {"member_forces": forces, "reactions": reactions,
            "force_type": {k: ("zero" if abs(v) <= zero_force_tolerance else "tension" if v > 0 else "compression") for k, v in forces.items()},
            "steps": steps, "method": method,
            "checks": {"max_joint_residual": float(np.max(np.abs(residual))),
                                        "global_fx": fx, "global_fy": fy, "global_moment": moment}}


def _section_solution_steps(t: Truss, forces: dict[str, float], reactions: dict[str, float],
                            reaction_step: dict[str, Any]) -> list[dict[str, Any]]:
    """Find and solve a three-member section using equilibrium of one side."""
    joints = list(t.joints)
    index = {joint.id: i for i, joint in enumerate(joints)}
    coords = {joint.id: joint for joint in joints}
    reaction_map: dict[str, tuple[str, str]] = {}
    for support in t.supports:
        if support.kind == "pin":
            reaction_map[f"R{support.joint}x"] = (support.joint, "x")
        reaction_map[f"R{support.joint}y"] = (support.joint, "y")
    nodal_external = {joint.id: [0.0, 0.0] for joint in joints}
    for load in t.loads:
        nodal_external[load.joint][0] += load.fx
        nodal_external[load.joint][1] += load.fy
    for key, value in reactions.items():
        joint_id, axis = reaction_map[key]
        nodal_external[joint_id][0 if axis == "x" else 1] += value

    candidates = []
    for mask in range(1, (1 << len(joints)) - 1):
        side = {joint.id for i, joint in enumerate(joints) if mask & (1 << i)}
        if len(side) < 2 or len(side) > len(joints) // 2:
            continue
        cut = [member for member in t.members
               if (member.start in side) != (member.end in side)]
        if len(cut) != 3:
            continue
        pivot = coords[next(joint.id for joint in joints if joint.id in side)]
        matrix = np.zeros((3, 3))
        resultant = np.zeros(3)
        for joint_id in side:
            point = coords[joint_id]
            fx, fy = nodal_external[joint_id]
            resultant[0] += fx
            resultant[1] += fy
            resultant[2] += (point.x-pivot.x)*fy - (point.y-pivot.y)*fx
        cut_terms = []
        for col, member in enumerate(cut):
            start, end = coords[member.start], coords[member.end]
            length = hypot(end.x-start.x, end.y-start.y)
            included_endpoint = start if member.start in side else end
            direction = 1.0 if included_endpoint.id == member.start else -1.0
            cx, cy = direction*(end.x-start.x)/length, direction*(end.y-start.y)/length
            moment_coefficient = (included_endpoint.x-pivot.x)*cy - (included_endpoint.y-pivot.y)*cx
            matrix[:, col] = (cx, cy, moment_coefficient)
            cut_terms.append({"member": member.id, "fx_coefficient": cx, "fy_coefficient": cy,
                              "moment_coefficient": moment_coefficient, "force": forces[member.id]})
        singular = np.linalg.svd(matrix, compute_uv=False)
        if singular[-1] <= np.finfo(float).eps * 100 * singular[0]:
            continue
        calculated = np.linalg.solve(matrix, -resultant)
        if not np.allclose(calculated, [forces[member.id] for member in cut], rtol=1e-7, atol=1e-8):
            continue
        score = (len(side), -sum(abs(forces[member.id]) for member in cut))
        candidates.append((score, side, cut_terms, -resultant, pivot.id))
    if not candidates:
        raise InvalidTruss("Could not find a stable three-member section for this truss")
    _, side, terms, rhs, pivot_id = min(candidates, key=lambda item: item[0])
    equations = []
    for row, axis in enumerate(("x", "y", "moment")):
        equations.append({"axis": axis,
                          "terms": [{"unknown": term["member"], "coefficient": float((term["fx_coefficient"], term["fy_coefficient"], term["moment_coefficient"])[row])}
                                    for term in terms],
                          "rhs": float(rhs[row])})
    section = {"joint_ids": sorted(side, key=index.get), "member_ids": [term["member"] for term in terms],
               "pivot_joint": pivot_id}
    return [reaction_step,
            {"title": "Method of sections", "detail": "Isolate the shaded side. Include its applied loads and support reactions, then apply force balance in x and y and moment balance about the marked joint.",
             "equations": equations, "members": terms, "section": section},
            {"title": "Check", "detail": "Section forces match the complete joint-equilibrium solution; every joint and the whole truss balance within tolerance."}]


def _solution_steps(t: Truss, forces: dict[str, float], reactions: dict[str, float]) -> list[dict[str, Any]]:
    """Build a reproducible joint-by-joint derivation where the topology allows it.

    Joint forces are calculated from the equations exposed in each step. The
    simultaneous solver is used only as an explicitly labelled fallback for a
    coupled remainder, never to pretend that an unsolvable joint was solved.
    """
    coords = {joint.id: joint for joint in t.joints}
    external = {joint.id: [0.0, 0.0] for joint in t.joints}
    for load in t.loads:
        external[load.joint][0] += load.fx
        external[load.joint][1] += load.fy
    for key, value in reactions.items():
        joint_id, axis = key[1:-1], key[-1]
        external[joint_id][0 if axis == "x" else 1] += value

    reaction_ids = list(reactions)
    if len(reaction_ids) != 3:
        raise InvalidTruss("A determinate planar truss must have exactly three reaction components")
    pivot = coords[t.supports[0].joint]
    rhs = [-sum(load.fx for load in t.loads), -sum(load.fy for load in t.loads), 0.0]
    for load in t.loads:
        point = coords[load.joint]
        rhs[2] -= (point.x-pivot.x)*load.fy - (point.y-pivot.y)*load.fx
    matrix = np.zeros((3, 3))
    for col, key in enumerate(reaction_ids):
        point = coords[key[1:-1]]
        if key[-1] == "x":
            matrix[0, col] = 1.0
            matrix[2, col] = -(point.y-pivot.y)
        else:
            matrix[1, col] = 1.0
            matrix[2, col] = point.x-pivot.x
    reaction_equations = [{"axis": axis,
                           "terms": [{"unknown": key, "coefficient": float(matrix[row, col])}
                                     for col, key in enumerate(reaction_ids)],
                           "rhs": rhs[row]}
                          for row, axis in enumerate(("x", "y", "moment"))]
    steps: list[dict[str, Any]] = [{
        "title": "Support reactions",
        "detail": f"Apply whole-truss equilibrium. Take moments about support {t.supports[0].joint}, then solve the three reaction equations.",
        "equations": reaction_equations, "values": reactions, "show_reactions": True}]

    solved: set[str] = set()
    remaining = set(forces)
    force_tolerance = max(1e-8, max((abs(value) for value in forces.values()), default=0.0) * 1e-8)
    while remaining:
        progress = False
        for joint in t.joints:
            incident = [member for member in t.members if joint.id in (member.start, member.end)]
            unknowns = [member for member in incident if member.id in remaining]
            if not 1 <= len(unknowns) <= 2:
                continue
            known = external[joint.id].copy()
            for member in incident:
                if member.id not in solved:
                    continue
                start, end = coords[member.start], coords[member.end]
                length = hypot(end.x-start.x, end.y-start.y)
                direction = 1.0 if joint.id == member.start else -1.0
                known[0] += direction*(end.x-start.x)/length*forces[member.id]
                known[1] += direction*(end.y-start.y)/length*forces[member.id]
            components = []
            coefficients = []
            for member in unknowns:
                start, end = coords[member.start], coords[member.end]
                length = hypot(end.x-start.x, end.y-start.y)
                direction = 1.0 if joint.id == member.start else -1.0
                cx, cy = direction*(end.x-start.x)/length, direction*(end.y-start.y)/length
                coefficients.append((cx, cy))
                components.append({"member": member.id, "fx_coefficient": cx,
                                   "fy_coefficient": cy, "force": forces[member.id]})
            matrix = np.asarray(coefficients, dtype=float).T
            if np.linalg.matrix_rank(matrix) != len(unknowns):
                continue
            calculated, *_ = np.linalg.lstsq(matrix, -np.asarray(known), rcond=None)
            if np.linalg.norm(matrix @ calculated + known, ord=np.inf) > force_tolerance:
                continue
            # Refuse to show a sequential derivation if its arithmetic does not
            # reproduce the independent full-system result.
            if any(abs(value-forces[member.id]) > force_tolerance
                   for member, value in zip(unknowns, calculated)):
                continue
            equations = [
                {"axis": axis,
                 "terms": [{"unknown": member.id, "coefficient": components[index][f"f{axis}_coefficient"]}
                           for index, member in enumerate(unknowns)],
                 "rhs": -known[row]}
                for row, (axis, _) in enumerate((("x", 0), ("y", 1)))
            ]
            values = {member.id: float(value) for member, value in zip(unknowns, calculated)}
            steps.append({"title": f"Joint {joint.id}",
                          "detail": "Use the applied loads, reactions, and member forces found in earlier steps. Assume unknown member forces act in tension; a negative answer indicates compression.",
                          "equations": equations, "members": components, "values": values})
            solved.update(member.id for member in unknowns)
            remaining.difference_update(member.id for member in unknowns)
            progress = True
            break
        if not progress:
            break
    if len(solved) != len(t.members):
        steps.append({"title": "Coupled remaining members",
                      "detail": "The remaining joints cannot be solved one at a time from two-force equilibrium. Solve the remaining simultaneous joint-equilibrium equations as a linear system; the values below are checked against the complete truss solution.",
                      "values": {member_id: forces[member_id] for member_id in sorted(remaining)}})
    steps.append({"title": "Check", "detail": "The computed forces satisfy equilibrium at every joint and for the complete truss."})
    return steps


