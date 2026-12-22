"""Assemble the signed joint equilibrium system."""
from math import hypot

import numpy as np

from .model import Truss, InvalidTruss


def hinge_partition(truss: Truss):
    """Find an internal joint separating the two supports, if one exists."""
    left,right = (s.joint for s in truss.supports)
    neighbours = {j.id:set() for j in truss.joints}
    for m in truss.members:
        neighbours[m.start].add(m.end)
        neighbours[m.end].add(m.start)
    for hinge in neighbours:
        if hinge in (left,right):
            continue
        side, todo = {left}, [left]
        while todo:
            for jid in neighbours[todo.pop()] - side - {hinge}:
                side.add(jid)
                todo.append(jid)
        if right not in side:
            return hinge,side
    return None


def _assemble(truss: Truss) -> tuple[np.ndarray, np.ndarray, list[str]]:
    joints = {j.id: j for j in truss.joints}
    unknowns = [m.id for m in truss.members]
    for s in truss.supports:
        unknowns.extend(key for key, _, _ in s.basis())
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
        for key, nx, ny in s.basis():
            A[row[s.joint]:row[s.joint]+2, idx[key]] = (nx, ny)
    for load in truss.loads:
        if load.joint not in joints:
            raise InvalidTruss("Load references an unknown joint")
        b[row[load.joint]] -= load.fx
        b[row[load.joint] + 1] -= load.fy
    return A, b, unknowns


