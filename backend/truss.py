"""Planar truss generation, validation, and equilibrium solver."""
from __future__ import annotations

from math import sin, cos, radians, hypot, isfinite
from typing import Any

import numpy as np


from .model import InvalidTruss, Joint, Load, Member, Support, Truss
from .equilibrium import _assemble
from .worked import _section_solution_steps, _solution_steps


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


def _validated_system(truss: Truss) -> tuple[np.ndarray, np.ndarray, list[str]]:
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
    if any(support.joint not in joint_set or support.kind not in ("pin", "roller", "rocker") for support in truss.supports):
        raise InvalidTruss("Each support must be a pin, roller or rocker attached to an existing joint")
    if any(member.start not in joint_set or member.end not in joint_set for member in truss.members):
        raise InvalidTruss("Every member endpoint must reference an existing joint")
    if any(s.surface_deg is not None and not _is_finite_number(s.surface_deg) for s in truss.supports):
        raise InvalidTruss("Support orientation must be finite")
    reaction_names = {key for s in truss.supports for key, _, _ in s.basis()}
    if set(member_ids) & reaction_names:
        raise InvalidTruss("Member IDs may not collide with support reaction IDs")
    if any(member.start == member.end for member in truss.members):
        raise InvalidTruss("A member must connect two distinct joints")
    edge_keys = [frozenset((member.start, member.end)) for member in truss.members]
    if len(set(edge_keys)) != len(edge_keys):
        raise InvalidTruss("Duplicate members connect the same pair of joints")
    if any(not _is_finite_number(load.fx) or not _is_finite_number(load.fy) for load in truss.loads):
        raise InvalidTruss("Applied loads must be finite numbers")
    if len(truss.supports) != 2 or sum(s.kind == "pin" for s in truss.supports) != 1:
        raise InvalidTruss("Expected one pin and one roller or rocker")
    if any((load.fx == 0) == (load.fy == 0) for load in truss.loads):
        raise InvalidTruss("Applied loads must be nonzero and axis aligned")
    if m + r != 2 * j:
        raise InvalidTruss(f"Truss is not statically determinate: m+r={m+r}, 2j={2*j}")
    system = _assemble(truss)
    A = system[0]
    coordinate_scale = max(1.0, max(joint.x for joint in truss.joints)-min(joint.x for joint in truss.joints),
                           max(joint.y for joint in truss.joints)-min(joint.y for joint in truss.joints))
    coordinate_tolerance = 1e-10 * coordinate_scale
    for i, first in enumerate(truss.joints):
        for second in truss.joints[i+1:]:
            if hypot(first.x-second.x, first.y-second.y) <= coordinate_tolerance:
                raise InvalidTruss("Distinct joints may not occupy the same coordinates")
    joint_map = {joint.id: joint for joint in truss.joints}
    for support in truss.supports:
        if support.surface_deg is None:
            continue
        angle = radians(support.surface_deg)
        anchor = joint_map[support.joint]
        if any(-(point.x-anchor.x)*sin(angle)+(point.y-anchor.y)*cos(angle) < -coordinate_tolerance
               for point in truss.joints):
            raise InvalidTruss("Supporting surface intersects the structure")
    member_by_id = {member.id: member for member in truss.members}
    declared_crossings = {frozenset(pair) for pair in truss.non_joint_crossings}
    if any(len(pair) != 2 or pair[0] == pair[1] or any(mid not in member_by_id for mid in pair)
           for pair in truss.non_joint_crossings):
        raise InvalidTruss("A non-joint crossing must identify two distinct existing members")
    if len(declared_crossings) != len(truss.non_joint_crossings):
        raise InvalidTruss("Non-joint crossings must be unique")
    # A crossing exemption permits only a proper interior crossing. A bar
    # passing through another joint (including overlapping adjacent bars)
    # would make the pin connectivity in the drawing ambiguous.
    for member in truss.members:
        start, end = joint_map[member.start], joint_map[member.end]
        dx, dy = end.x - start.x, end.y - start.y
        length = hypot(dx, dy)
        for point in truss.joints:
            if point.id in (start.id, end.id):
                continue
            px, py = point.x-start.x, point.y-start.y
            if (0 < dx*px + dy*py < length*length
                    and abs(dx*py - dy*px) <= coordinate_tolerance * length):
                raise InvalidTruss("Member passes through an unconnected joint")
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
    if singular_values[0] / singular_values[-1] > 1e8:
        raise InvalidTruss("Truss geometry is too ill-conditioned for a reliable solution")

    return system


def validate_truss(truss: Truss) -> None:
    _validated_system(truss)


def solve_truss(truss: Truss, method: str = "joints") -> dict[str, Any]:
    if method not in ("joints", "sections"):
        raise ValueError("method must be joints or sections")
    A, b, unknowns = _validated_system(truss)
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
    basis = {key: (s.joint, nx, ny) for s in truss.supports for key, nx, ny in s.basis()}
    reactions = {key: result[key] for key in basis}
    if any(result[key] < -force_tolerance for key in basis if key.endswith("n")):
        raise InvalidTruss("Contact would require tension")
    fx = sum(l.fx for l in truss.loads) + sum(v*basis[k][1] for k,v in reactions.items())
    fy = sum(l.fy for l in truss.loads) + sum(v*basis[k][2] for k,v in reactions.items())
    coords = {j.id: j for j in truss.joints}
    moment_pivot = coords[truss.supports[0].joint]
    moment = sum((coords[l.joint].x-moment_pivot.x) * l.fy -
                 (coords[l.joint].y-moment_pivot.y) * l.fx for l in truss.loads)
    for k, v in reactions.items():
        joint, nx, ny = basis[k]
        pos = coords[joint]
        moment += ((pos.x-moment_pivot.x)*ny - (pos.y-moment_pivot.y)*nx)*v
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
    steps = _solution_steps(truss, forces, reactions, reactions_only=method == "sections")
    if method == "sections":
        steps = _section_solution_steps(truss, forces, reactions, steps[0])
    return {"member_forces": forces, "reactions": reactions,
            "force_type": {k: ("zero" if abs(v) <= zero_force_tolerance else "tension" if v > 0 else "compression") for k, v in forces.items()},
            "steps": steps, "method": method,
            "checks": {"max_joint_residual": float(np.max(np.abs(residual))),
                                        "global_fx": fx, "global_fy": fy, "global_moment": moment}}


