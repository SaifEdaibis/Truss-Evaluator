"""Assemble the signed joint equilibrium system."""
from math import hypot

import numpy as np

from .model import Truss, InvalidTruss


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


