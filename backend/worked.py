"""Construct exam-style derivations from a validated numerical solution."""
from itertools import combinations
from math import hypot
from typing import Any

import numpy as np

from .model import Truss, InvalidTruss
from .equilibrium import _assemble


def _section_solution_steps(t: Truss, forces: dict[str, float], reactions: dict[str, float],
                            reaction_step: dict[str, Any], previous: set[str] | None = None) -> list[dict[str, Any]]:
    """Find and solve a three-member section using equilibrium of one side."""
    joints = list(t.joints)
    index = {joint.id: i for i, joint in enumerate(joints)}
    coords = {joint.id: joint for joint in joints}
    nodal_external = {joint.id: [0.0, 0.0] for joint in joints}
    for load in t.loads:
        nodal_external[load.joint][0] += load.fx
        nodal_external[load.joint][1] += load.fy
    for support in t.supports:
        for key, nx, ny in support.basis():
            nodal_external[support.joint][0] += nx*reactions[key]
            nodal_external[support.joint][1] += ny*reactions[key]

    candidates = []
    sides = (ids for size in range(2, len(joints)//2 + 1) for ids in combinations(coords, size))
    for ids in sides:
        if candidates and len(ids) > candidates[0][0][0]:
            break
        side = set(ids)
        cut = [member for member in t.members
               if (member.start in side) != (member.end in side)]
        if len(cut) != 3 or (previous and all(m.id in previous for m in cut)):
            continue
        if any(s.surface_deg is not None for s in t.supports):
            if not any(abs(forces[m.id])>1e-7 and (not previous or m.id not in previous) for m in cut):
                continue
        pivot = coords[next(joint.id for joint in joints if joint.id in side)]
        if any(s.surface_deg is not None for s in t.supports):
            # Moments at a retained joint incident to two cut bars eliminate both.
            pivot=max((coords[jid] for jid in ids),
                      key=lambda j:sum(j.id in (m.start,m.end) for m in cut))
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
    known = previous or set()
    for row, axis in enumerate(("x", "y", "moment")):
        column = ("fx_coefficient", "fy_coefficient", "moment_coefficient")[row]
        equations.append({"axis": axis,
                          "terms": [{"unknown": term["member"], "coefficient": float(term[column])}
                                    for term in terms if term["member"] not in known],
                          "rhs": float(rhs[row] - sum(term[column]*term["force"] for term in terms if term["member"] in known))})
    section = {"joint_ids": sorted(side, key=index.get), "member_ids": [term["member"] for term in terms],
               "pivot_joint": pivot_id}
    detail = (f"Retain joints {', '.join(section['joint_ids'])} and assume tension along the cut bars. "
              f"Take moments about {pivot_id}. A force whose line passes through {pivot_id} has zero moment arm. "
              "Use the horizontal and vertical force balances for the remaining unknowns.")
    if any(term["member"] in known for term in terms):
        detail += " Substitute shared member forces from the first cut on the right-hand side."
    return [reaction_step,
            {"title": "Second section" if previous else "Method of sections", "detail": detail,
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
    basis = {key: (s.joint, nx, ny) for s in t.supports for key, nx, ny in s.basis()}
    for key, value in reactions.items():
        jid, nx, ny = basis[key]
        external[jid][0] += nx*value
        external[jid][1] += ny*value

    reaction_ids = list(reactions)
    pivot = coords[t.supports[0].joint]
    rhs = [-sum(load.fx for load in t.loads), -sum(load.fy for load in t.loads), 0.0]
    for load in t.loads:
        point = coords[load.joint]
        rhs[2] -= (point.x-pivot.x)*load.fy - (point.y-pivot.y)*load.fx
    matrix = np.zeros((3, len(reaction_ids)))
    for col, key in enumerate(reaction_ids):
        jid, nx, ny = basis[key]
        point = coords[jid]
        matrix[:,col] = (nx, ny, (point.x-pivot.x)*ny - (point.y-pivot.y)*nx)
    reaction_equations = [{"axis": axis,
                           "terms": [{"unknown": key, "coefficient": float(matrix[row, col])}
                                     for col, key in enumerate(reaction_ids)],
                           "rhs": rhs[row]}
                          for row, axis in enumerate(("x", "y", "moment"))]
    steps: list[dict[str, Any]] = [{
        "title": "Support reactions",
        "detail": f"Apply whole-truss equilibrium. Take moments about support {t.supports[0].joint}, then solve the three reaction equations.",
        "equations": reaction_equations, "values": reactions, "show_reactions": True}]

    if len(reaction_ids) == 4:
        # At an articulation, the pin transmits force but no couple. Taking
        # moments of one half about that joint eliminates both hinge components.
        from .equilibrium import hinge_partition
        partition = hinge_partition(t)
        if partition:
            hinge, side = partition
            center = coords[hinge]
            def arm(jid, fx, fy):
                p = coords[jid]
                return (p.x-center.x)*fy - (p.y-center.y)*fx
            terms = [{"unknown": key, "coefficient": arm(jid,nx,ny)}
                     for key,(jid,nx,ny) in basis.items() if jid in side]
            target = -sum(arm(l.joint,l.fx,l.fy) for l in t.loads if l.joint in side)
            reaction_equations.append({"axis":"moment","joint":hinge,"terms":terms,"rhs":target})
            steps[0]["detail"] = (f"Each base pin has two reaction components. Balance the whole structure in x and y "
                f"and take moments about {pivot.id}. Isolate joints {', '.join(sorted(side))} with hinge {hinge}. "
                f"Take moments of this half about {hinge} for the fourth equation.")
        else:
            A,b,names = _assemble(t)
            steps[0].update(detail="Use simultaneous joint equilibrium to determine the four pin reactions and axial forces.",
                equations=[{"joint":t.joints[i//2].id,"axis":("x","y")[i%2],"rhs":float(b[i]),
                            "terms":[{"unknown":k,"coefficient":float(c)} for k,c in zip(names,row) if c]}
                           for i,row in enumerate(A)],values={**forces,**reactions})

    for support in t.supports:
        if support.kind != "pin" and support.surface_deg is not None:
            key, nx, ny = support.basis()[0]
            steps[0]["detail"] += (f" At {support.joint}, the surface angle is {support.surface_deg} degrees "
                                  f"from +x. Its inward unit normal is (-sin a, cos a), "
                                  f"so ({key}x, {key}y) = ({nx:.4f}, {ny:.4f}) times {key}.")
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


