"""Build revealed free bodies by cutting the graph at the boundary of a retained set.

A positive member scalar points out of the body (tension). Each support uses
its model basis. The plot, force ledger and balance projections share these axes.
"""
from math import hypot, isclose

from .equilibrium import hinge_partition
from .model import InvalidTruss

EPS = 1e-10


def number(value):
    return f"{value:.5g}" if abs(value) > EPS else "0"


def _forces(t, coords, retained, known, scale):
    rows = []

    def add(symbol, joint, kind, ux, uy, value=None, delta=None):
        rows.append(dict(symbol=symbol, joint=joint, kind=kind, ux=ux, uy=uy,
                         known_kN=value, delta=delta))

    for i, load in enumerate(t.loads, 1):
        if load.joint in retained:
            mag = hypot(load.fx, load.fy)
            add(f"F{i}", load.joint, "applied", load.fx/mag, load.fy/mag, mag*scale)
    for support in t.supports:
        if support.joint in retained:
            for key, ux, uy in support.basis():
                add(key, support.joint, "reaction", ux, uy, known.get(key))
    for m in t.members:
        if (m.start in retained) == (m.end in retained):
            continue
        a, b = (coords[m.start], coords[m.end]) if m.start in retained else (coords[m.end], coords[m.start])
        dx, dy = b.x-a.x, b.y-a.y
        length = hypot(dx, dy)
        add(m.id, a.id, "member", dx/length, dy/length, known.get(m.id), (dx, dy))
    return rows


def _balance(forces, coords, axis, pivot=None, direction=None):
    projections = []
    for f in forces:
        ux, uy = f["ux"], f["uy"]
        offset = None
        if axis == "moment":
            p, c = coords[f["joint"]], coords[pivot]
            dx, dy = offset = (p.x-c.x, p.y-c.y)
            coefficient = dx*uy-dy*ux
        elif axis == "normal":
            coefficient = direction[0]*ux+direction[1]*uy
        else:
            coefficient = ux if axis == "x" else uy
        projections.append(dict(symbol=f["symbol"], coefficient=coefficient, offset=offset))
    return dict(axis=axis, pivot=pivot, direction=direction, terms=projections,
                rhs=-sum(p["coefficient"]*(f["known_kN"] or 0) for p,f in zip(projections,forces)))


def _algebra(equations, names, expected):
    """Show substitution when possible, otherwise eliminate an unknown from two rows."""
    rows = []
    for i, eq in enumerate(equations, 1):
        terms = {t["unknown"]: t["coefficient"] for t in eq["terms"] if abs(t["coefficient"]) > EPS}
        rows.append([terms, eq["rhs"], f"({i})"])
    steps = []
    deferred = []
    solved = {}
    while rows or deferred:
        # Prefer equations with only one unknown. For a genuinely coupled
        # system, save a pivot equation for later back-substitution.
        if not rows:
            rows.append(deferred.pop())
        row = min(rows, key=lambda r: len(r[0]))
        rows.remove(row)
        terms, rhs, label = row
        if not terms:
            if abs(rhs) > 1e-7:
                raise InvalidTruss("Inconsistent worked equations")
            continue
        if len(terms) == 1:
            key, coeff = next(iter(terms.items()))
            value = rhs/coeff
            if not isclose(value, expected[key], abs_tol=1e-7, rel_tol=1e-8):
                raise InvalidTruss("Worked elimination disagrees with equilibrium")
            steps.append(f"From {label}, {names.get(key,key)} = {number(rhs)} / ({number(coeff)}) "
                         f"= {number(value)} kN.")
            solved[key] = value
            for other in rows + deferred:
                if key in other[0]:
                    coefficient = other[0].pop(key)
                    updated = other[1] - coefficient*value
                    if other[0]:
                        steps.append(f"Substitute in {other[2]}. Its right side becomes "
                                     f"{number(other[1])} − ({number(coefficient)})({number(value)}) = {number(updated)}.")
                    other[1] = updated
            continue
        if not rows:
            raise InvalidTruss("Worked equations lack independent information")
        key = max(terms, key=lambda k: abs(terms[k]))
        for other in rows:
            if key not in other[0]:
                continue
            ratio = other[0][key]/terms[key]
            steps.append(f"Eliminate {names.get(key,key)} from {other[2]} by subtracting "
                         f"({number(ratio)}) × {label}.")
            other[1] -= ratio*rhs
            for k,v in terms.items():
                new = other[0].get(k,0)-ratio*v
                if abs(new) <= EPS:
                    other[0].pop(k,None)
                else:
                    other[0][k] = new
            other[0].pop(key,None)
        deferred.append(row)
    if set(expected) != set(solved):
        raise InvalidTruss("Worked equations do not resolve every requested unknown")
    if len(equations) > len(expected):
        steps.append("After substitution the remaining equation reduces to 0 = 0 and checks the result.")
    return steps


def _step_bodies(t, coords, s, known, scale):
    section = s.get("section")
    bodies = {}
    equations = s.get("equations", [])
    zero = s["title"].startswith("Zero-force") and s.get("joint")
    for eq in equations or ([{"axis":"x"}, {"axis":"y"}] if zero else []):
        axis, jid = eq["axis"], eq.get("joint") or s.get("joint")
        pivot = None
        if section:
            kind, ids = "section", section["joint_ids"]
            pivot = section["pivot_joint"]
        elif jid and axis == "moment":
            kind, ids = "hinge", sorted(hinge_partition(t)[1])
            pivot = jid
        elif jid:
            kind, ids = "joint", [jid]
        else:
            kind, ids = "global", list(coords)
            pivot = t.supports[0].joint
        key = kind, tuple(ids)
        if key not in bodies:
            bodies[key] = dict(kind=kind, joints=ids, forces=_forces(t, coords, set(ids), known, scale), balances=[])
        body = bodies[key]
        balance = _balance(body["forces"], coords, axis, pivot if axis=="moment" else None)
        if "terms" in eq:
            reduced = {term["unknown"]:term["coefficient"] for term in eq["terms"]}
            for projection, force in zip(balance["terms"], body["forces"]):
                if force["known_kN"] is None and not isclose(
                    projection["coefficient"], reduced.get(force["symbol"],0), abs_tol=1e-9
                ):
                    raise InvalidTruss("Force projection disagrees with worked equation")
            if not isclose(balance["rhs"], eq["rhs"], abs_tol=1e-7, rel_tol=1e-9):
                raise InvalidTruss("Known forces disagree with worked equation")
        body["balances"].append(balance)
    if zero:
        body = next(iter(bodies.values()))
        # Project perpendicular to the remaining common line, including a load
        # collinear with a chord in the historical loaded-tip example.
        others = [f for f in body["forces"] if f["symbol"] not in s["values"] and f["known_kN"] != 0]
        if others:
            normal = (-others[0]["uy"], others[0]["ux"])
            if all(abs(f["ux"]*normal[0]+f["uy"]*normal[1]) < EPS for f in others):
                body["balances"] = [_balance(body["forces"], coords, "normal", direction=normal)]
    return list(bodies.values())


def _section_pivot(t, coords, step, known, scale):
    """Reuse the verified cut, selecting its pivot for the remaining unknowns."""
    section = step["section"]
    ids = section["joint_ids"]
    forces = _forces(t, coords, set(ids), known, scale)
    unknowns = {v["symbol"] for v in forces if v["known_kN"] is None}

    def score(balance):
        active = [abs(p["coefficient"]) for p in balance["terms"]
                  if p["symbol"] in unknowns and abs(p["coefficient"]) > EPS]
        return (len(active) if active else 100, balance["pivot"]!=section["pivot_joint"],
                -max(active,default=0))

    best = min((_balance(forces,coords,"moment",j) for j in ids),key=score)
    pivot = best["pivot"]
    equations = [eq if eq["axis"]!="moment" else
                 dict(axis="moment",terms=[dict(unknown=p["symbol"],coefficient=p["coefficient"])
                                           for p in best["terms"] if p["symbol"] in unknowns],rhs=best["rhs"])
                 for eq in step["equations"]]
    arms = {p["symbol"]:p["coefficient"] for p in best["terms"]}
    members = [{**m, "moment_coefficient":arms[m["member"]]} for m in step["members"]]
    text = f"Take moments about {pivot}. Use the force balances to resolve the other cut forces."
    if any(m["member"] in known for m in members):
        text += " Substitute the signed forces already found on the earlier cut."
    return {**step,"detail":text,"equations":equations,"members":members,"section":{**section,"pivot_joint":pivot}}


def prepare_lesson(t, result):
    coords = {j.id:j for j in t.joints}
    names = {m.id:m.start+m.end for m in t.members}
    answers = {**result["reactions"], **result["member_forces"]}
    known, enriched = {}, []
    for s in result["steps"]:
        scale = s.get("trial_scale", 1)
        if s.get("section"):
            retained_unknowns = {term["unknown"] for eq in s["equations"] for term in eq["terms"]}
            s = _section_pivot(t, coords, s, {k:v for k,v in known.items() if k not in retained_unknowns}, scale)
        equations = s.get("equations", [])
        # Historical sequences sometimes solve a previously identified zero again.
        # Keep that derivation's own unknown set consistent with its reduced rows.
        unknown = {term["unknown"] for eq in equations for term in eq["terms"]}
        bodies = _step_bodies(t, coords, s, {k:v for k,v in known.items() if k not in unknown}, scale)
        if s["title"].startswith("Zero-force") and bodies:
            body = bodies[0]
            proof = []
            for eq in body["balances"]:
                terms = [dict(unknown=p["symbol"], coefficient=p["coefficient"])
                         for p,f in zip(eq["terms"],body["forces"])
                         if f["known_kN"] is None and abs(p["coefficient"])>EPS]
                rhs = -sum(p["coefficient"]*(f["known_kN"] or 0) for p,f in zip(eq["terms"],body["forces"]))
                if terms and all(term["unknown"] in s["values"] for term in terms):
                    proof.append(dict(terms=terms, rhs=rhs))
            equations = proof
            unknown = set(s["values"])
        algebra = _algebra(equations, names, {k:answers[k]*scale for k in unknown}) if equations else []
        step = {**s, "bodies":bodies, "algebra":algebra}
        for body in bodies:
            for eq in body["balances"]:
                total = sum(p["coefficient"]*(f["known_kN"] if f["known_kN"] is not None else answers[f["symbol"]]*scale)
                            for p,f in zip(eq["terms"],body["forces"]))
                if abs(total) > 1e-7:
                    raise InvalidTruss("Free-body diagram does not balance")
        known.update(s.get("values", {}))
        known.update({m["member"]:m["force"] for m in s.get("members", [])})
        enriched.append(step)
    return {**result, "steps":enriched, "strategy":_strategy(enriched)}


def _strategy(steps):
    lines = []
    if any(s["title"].startswith("Beam equilibrium") for s in steps):
        lines.append("Isolate the beam first. Its bearing reactions give equal and opposite loads on the truss.")
    if any(s["title"].startswith("1 kN trial") for s in steps):
        lines.append("The load magnitude is unknown. Use a unit load to obtain the response per kN, then scale to the specified response.")
    bodies = [b for s in steps for b in s["bodies"]]
    if any(b["kind"]=="global" for b in bodies):
        lines.append("Start with the external loads and support directions. The complete truss eliminates all internal forces.")
    if any(b["kind"]=="hinge" for b in bodies):
        lines.append("The two pins supply four unknowns. A moment balance on one side of the internal hinge supplies the fourth equation.")
    if any(s["title"].startswith("Zero-force") for s in steps):
        lines.append("Use the local zero-force rules in the order shown. Carry each deduction into the next joint.")
    cuts = [b for b in bodies if b["kind"]=="section"]
    if cuts:
        lines.append("Cut through the requested members and balance the smaller retained portion. This avoids solving every joint.")
    joints = [s["joint"] for s in steps if s.get("joint") and s.get("members")]
    if joints:
        lines.append("Work through joints "+" → ".join(joints)+". Each has at most two independent unknowns once earlier forces are substituted.")
    if any(s["title"]=="Axial deformation" for s in steps):
        lines.append("Use the signed axial force and the specified service load case for stress, strain and length change.")
    return " ".join(lines)
