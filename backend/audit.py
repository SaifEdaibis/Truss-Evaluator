"""Reproducible independent mechanics audit. Run python -m backend.audit."""
from collections import Counter
from math import isclose

import numpy as np

from .generator import FAMILIES, generate_solved


def stiffness_forces(truss):
    """Unit EA displacement method. Determinate bar forces are independent of EA."""
    offsets = {j.id: 2*i for i, j in enumerate(truss.joints)}
    coordinates = {j.id: np.array([j.x, j.y]) for j in truss.joints}
    count = 2 * len(offsets)
    stiffness = np.zeros((count, count))
    loads = np.zeros(count)
    bars = []
    for bar in truss.members:
        delta = coordinates[bar.end] - coordinates[bar.start]
        length = np.linalg.norm(delta)
        extension = np.r_[-delta, delta] / length
        a, b = offsets[bar.start], offsets[bar.end]
        dofs = [a, a+1, b, b+1]
        stiffness[np.ix_(dofs, dofs)] += np.outer(extension, extension) / length
        bars.append((bar.id, dofs, extension / length))
    for load in truss.loads:
        i = offsets[load.joint]
        loads[i:i+2] += (load.fx, load.fy)
    # Lagrange multipliers for prescribed normal displacement. Assemble these
    # constraints independently of the production force-equilibrium columns.
    constraints = {}
    for s in truss.supports:
        i = offsets[s.joint]
        for axis in ("xy" if s.kind=="pin" else ("y" if s.surface_deg is None else "n")):
            row = np.zeros(count)
            angle = np.deg2rad(s.surface_deg or 0)
            row[i:i+2] = ((1,0) if axis=="x" else (0,1) if axis=="y" else (-np.sin(angle), np.cos(angle)))
            constraints[f"R{s.joint}{axis}"] = row
    C = np.array(list(constraints.values()))
    system = np.block([[stiffness,-C.T],[C,np.zeros((len(C),len(C)))]])
    answer = np.linalg.solve(system, np.r_[loads,np.zeros(len(C))])
    u = answer[:count]
    return {**{key: row @ u[dofs] for key,dofs,row in bars}, **dict(zip(constraints,answer[count:]))}


def verify(truss, result):
    expected = stiffness_forces(truss)
    actual = {**result["member_forces"], **result["reactions"]}
    assert expected.keys() == actual.keys()
    for key in actual:
        assert isclose(expected[key], actual[key], rel_tol=1e-8, abs_tol=1e-8), key
    cutoff = max(1e-12, max(abs(expected[key]) for key in result["member_forces"]) * 1e-9)
    for key, label in result["force_type"].items():
        assert label == ("zero" if abs(expected[key]) <= cutoff else
                         "tension" if expected[key] > 0 else "compression"), key
    for step in result["steps"]:
        for eq in step.get("equations", []):
            lhs = step.get("trial_scale", 1) * sum(t["coefficient"] * expected[t["unknown"]] for t in eq["terms"])
            assert isclose(lhs, eq["rhs"], rel_tol=1e-8, abs_tol=1e-8), step["title"]
    return max(abs(actual[key]-expected[key]) for key in actual)


def main():
    for family in FAMILIES:
        for level in ("easy", "medium", "hard"):
            rejected = Counter()
            worst = 0
            for seed in range(210):
                try:
                    truss, result = generate_solved(seed, level, family, seed % 3 == 0,
                                                    "sections" if seed % 4 == 0 else "joints", rejected)
                    worst = max(worst, verify(truss, result))
                except Exception as exc:
                    raise RuntimeError((family, level, seed)) from exc
            print(f"{family:10} {level:6} 210 accepted, {sum(rejected.values())} rejected, "
                  f"max difference {worst:.3g} kN, {dict(rejected)}")


if __name__ == "__main__":
    main()
