"""Construct exam-style derivations from a validated numerical solution."""
from itertools import combinations
from math import hypot
from typing import Any

import numpy as np

from .model import Truss, InvalidTruss
from .equilibrium import _assemble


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
    sides = (ids for size in range(2, len(joints)//2 + 1) for ids in combinations(coords, size))
    for ids in sides:
        if candidates and len(ids) > candidates[0][0][0]:
            break
        side = set(ids)
        cut = [member for member in t.members
               if (member.start in side) != (member.end in side)]
        if len(cut) != 3:
            continue
        pivot = coords[next(joint.id for joint in joints if joint.id in side)]
        matrix = np.zeros((3, 3))
        resultant = np.zeros(3)
        for joint_id in ids:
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
            {"title": "Method of sections", "detail": "Isolate the joints shown in the section diagram. Include its applied loads and support reactions, then apply force balance in x and y and moment balance about the marked joint.",
             "equations": equations, "members": terms, "section": section},
            {"title": "Check", "detail": "Section forces match the complete joint-equilibrium solution; every joint and the whole truss balance within tolerance."}]


def _solution_steps(t: Truss, forces: dict[str, float], reactions: dict[str, float], reactions_only: bool = False) -> list[dict[str, Any]]:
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

    if reactions_only:
        return steps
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
            steps.append({"title": f"Joint {joint.id}", "joint": joint.id,
                          "detail": "Use the applied loads, reactions, and member forces found in earlier steps. Assume unknown member forces act in tension; a negative answer indicates compression.",
                          "equations": equations, "members": components, "values": values})
            solved.update(member.id for member in unknowns)
            remaining.difference_update(member.id for member in unknowns)
            progress = True
            break
        if not progress:
            break
    if len(solved) != len(t.members):
        A, b, names = _assemble(t)
        known = {**reactions, **{mid: forces[mid] for mid in solved}}
        rhs = b - sum(A[:, names.index(key)] * value for key, value in known.items())
        equations = []
        for row, target in enumerate(rhs):
            terms = [{"unknown": mid, "coefficient": float(A[row, names.index(mid)])}
                     for mid in sorted(remaining) if A[row, names.index(mid)] != 0]
            if terms:
                equations.append({"axis": ("x", "y")[row % 2], "joint": t.joints[row//2].id,
                                  "terms": terms, "rhs": float(target)})
        steps.append({"title": "Coupled remaining members", "equations": equations,
                      "detail": "The remaining joints cannot be solved one at a time from two-force equilibrium. Solve the remaining simultaneous joint-equilibrium equations as a linear system; the values below are checked against the complete truss solution.",
                      "values": {member_id: forces[member_id] for member_id in sorted(remaining)}})
    steps.append({"title": "Check", "detail": "The computed forces satisfy equilibrium at every joint and for the complete truss."})
    return steps


