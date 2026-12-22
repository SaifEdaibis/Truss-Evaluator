"""Static equilibrium of independent planar rigid bodies. Positive axes: right, up, CCW."""
from dataclasses import dataclass

import numpy as np

from .model import Frame, actions


@dataclass(frozen=True)
class Result:
    values: dict[str, float]
    condition: float
    residual: float


def solve(frame: Frame) -> Result:
    frame.validate()
    terms = list(actions(frame))
    names = list(dict.fromkeys(t.unknown for t in terms if t.unknown))
    blocks = {body: 3*i for i, body in enumerate(frame.bodies)}
    # Divide moment rows by a characteristic length and express moment unknowns in force units.
    xy = np.array(list(frame.points.values()))
    length = float(np.ptp(xy, axis=0).max())
    matrix = np.zeros((3*len(blocks), len(names)))
    known = np.zeros(len(matrix))
    couples = {t.unknown for t in terms if t.unknown and t.moment}
    scales = {name: length if name in couples else 1. for name in names}
    for t in terms:
        origin = frame.points[frame.bodies[t.body][0]]
        row = blocks[t.body]
        vector = np.array([t.fx, t.fy, t.about(origin)/length])
        if t.unknown:
            matrix[row:row+3, names.index(t.unknown)] += vector*scales[t.unknown]
        else:
            known[row:row+3] += vector
    rank = np.linalg.matrix_rank(matrix) if names else 0
    if rank < len(matrix):
        raise ValueError("Unstable rigid-body system")
    if rank < len(names):
        raise ValueError("Statically indeterminate reactions")
    condition = float(np.linalg.cond(matrix))
    if not np.isfinite(condition) or condition > 1e8:
        raise ValueError("Ill-conditioned equilibrium equations")
    result = np.linalg.solve(matrix, -known)
    residual = float(np.max(np.abs(matrix @ result + known)))
    if not np.isfinite(result).all() or residual > 1e-9 * max(1., np.linalg.norm(known, np.inf)):
        raise ValueError("Equilibrium residual exceeds tolerance")
    values = {key: float(v * scales[key]) for key, v in zip(names, result)}
    for s in frame.supports:
        if s.kind in ("roller", "rocker") and values[f"R{s.joint}n"] < -1e-9:
            raise ValueError("Tensile bearing contact")
    return Result(values, condition, residual)
