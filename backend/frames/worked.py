"""Produce a hand elimination from whole-frame and member free-body equations."""
from dataclasses import asdict, dataclass
from itertools import combinations
from math import atan2, degrees, dist, hypot
from .model import actions


def number(x):
    return f"{0 if abs(x) < 1e-10 else x:.5g}"


def expression(terms):
    parts = []
    for coefficient, label in terms:
        if abs(coefficient) < 1e-12:
            continue
        value = ("" if abs(coefficient) == 1 and label else number(abs(coefficient))) + label
        parts.append((" − " if coefficient < 0 else " + " if parts else "") + value)
    return "".join(parts).strip() or "0"


@dataclass
class Balance:
    scope: str
    name: str
    coefficients: dict
    given: float
    applied: list

    def reduce(self, known):
        remaining = {k:v for k,v in self.coefficients.items() if k not in known}
        constant = self.given + sum(v*known[k] for k,v in self.coefficients.items() if k in known)
        return remaining, constant

    def line(self, known=None):
        known = known or {}
        terms = [(v, f"({number(known[k])})" if k in known else k) for k,v in self.coefficients.items()] + self.applied
        return f"{self.name} = {expression(terms)} = 0"


def balances(frame, terms, scopes):
    equations = []
    for scope in scopes:
        selected = [t for t in terms if scope == "Whole frame" or t.body == scope]
        path = frame.points if scope == "Whole frame" else frame.bodies[scope]
        pivots = [p for p in path if any(t.unknown and t.point == frame.points[p] for t in selected)]
        for axis, pivot in [("M",p) for p in pivots] + [("Fx",None),("Fy",None)]:
            origin = frame.points[pivot] if pivot else (0,0)
            coefficients, applied, given = {}, [], 0.
            for t in selected:
                v = t.about(origin) if pivot else t.fx if axis == "Fx" else t.fy
                if t.unknown:
                    coefficients[t.unknown] = coefficients.get(t.unknown,0) + v
                elif v:
                    given += v
                    # Show each transverse load times its actual perpendicular arm.
                    arm = (t.point[0]-origin[0]) if t.fy else (origin[1]-t.point[1])
                    if pivot and not t.moment:
                        applied.append((1 if v > 0 else -1, f"({number(abs(t.fx or t.fy))} × {number(abs(arm))})"))
                    else:
                        applied.append((v,""))
            coefficients = {k:v for k,v in coefficients.items() if abs(v)>1e-12}
            equations.append(Balance(scope, "ΣM("+pivot+")" if pivot else "Σ"+axis, coefficients,given,applied))
    return equations


def elimination(exercise, equations):
    known, steps = {}, []
    dependencies = {}
    while len(known) < len(exercise.result.values):
        candidates = [(e,*e.reduce(known)) for e in equations]
        single = next(((e,c,b) for e,c,b in candidates if len(c)==1), None)
        if single:
            e,c,b = single
            (key,a), = c.items()
            value = -b/a
            rows = [e.line(), e.line(known), f"{expression([(a,key),(b,'')])} = 0",
                    f"{key} = {number(-b)} / ({number(a)}) = {number(value)} {unit(key)}"]
            steps.append({"scope":e.scope, "lines":list(dict.fromkeys(rows))})
            dependencies[key] = set(e.coefficients).intersection(known)
            known[key] = value
        else:
            pairs = [p for p in candidates if len(p[1]) == 2]
            for (e,c,b),(f,d,g) in combinations(pairs,2):
                if c.keys() != d.keys():
                    continue
                x,y = c
                factor = d[y]/c[y]
                a, k = d[x]-factor*c[x], g-factor*b
                if abs(a)<1e-12:
                    continue
                value = -k/a
                steps.append({"scope":e.scope, "lines":[f"{e.scope}: {e.line(known)}",f"{f.scope}: {f.line(known)}",
                    f"Subtract ({number(factor)}) times the first reduced equation from the second to eliminate {y}.",
                    f"{expression([(a,x),(k,'')])} = 0", f"{x} = {number(value)} {unit(x)}"]})
                dependencies[x] = (e.coefficients.keys() | f.coefficients.keys()).intersection(known)
                known[x] = value
                break
            else:
                raise ValueError("No hand elimination path")
    if any(abs(v-exercise.result.values[k]) > 1e-7 for k,v in known.items()):
        raise ArithmeticError("Hand elimination disagrees with equilibrium solver")
    needed = set()
    for target in exercise.targets:
        if target.kind == "support":
            needed.update(k for k in known if k.startswith("R"+target.at) or k == "M"+target.at)
        else:
            needed.update((target.at+"x",target.at+"y"))
    # Walk back from the question to retain just the equations it depends on.
    for key in reversed(known):
        if key in needed:
            needed.update(dependencies[key])
    return [step for key,step in zip(known,steps) if key in needed], {k:known[k] for k in needed}


def unit(key):
    return "kN·m" if key.startswith("M") else "kN"


def directed(key, v, positive, negative):
    if abs(v)<1e-10:
        return f"{key} = 0 {unit(key)}"
    return f"{key} = {number(abs(v))} {unit(key)} {positive if v>0 else negative}"


def answer(target, frame, values):
    at, body = target.at, target.body
    if target.kind == "support":
        s = next(s for s in frame.supports if s.joint == at)
        if s.kind in ("roller","rocker"):
            key, fx, fy = s.basis()[0]
            pos, neg = ("right","left") if abs(fx)>0.5 else ("up","down")
            return directed(key, values[key]*(round(fx) or round(fy)), pos, neg)
        keys = ["R"+at+"x","R"+at+"y"]
        parts = [directed(keys[0], values[keys[0]], "right","left"),
                 directed(keys[1], values[keys[1]], "up","down")]
        if s.kind == "fixed":
            parts.append(directed("M"+at,values["M"+at],"counterclockwise","clockwise"))
        return ", ".join(parts)
    pin = next(p for p in frame.pins if p.at == at)
    sign = 1 if body == pin.first else -1
    x, y = sign*values[at+"x"], sign*values[at+"y"]
    if target.kind == "components":
        return f"On {body} at {at}: " + ", ".join([directed("Fx",x,"right","left"),directed("Fy",y,"up","down")])
    magnitude = hypot(x,y)
    if target.kind == "link":
        other = next(p for p in frame.two_force(body) if p != at)
        a,b = frame.points[at],frame.points[other]
        axial = (x*(a[0]-b[0])+y*(a[1]-b[1]))/dist(a,b)
        return f"Link {body}: √[({number(x)})² + ({number(y)})²] = {number(magnitude)} kN, " + (
            "tension (end forces pull outward)." if axial>0 else "compression (end forces push inward).")
    angle = degrees(atan2(y,x)) % 360
    return (f"On {body} at {at}: √[({number(x)})² + ({number(y)})²] = {number(magnitude)} kN. "
            f"atan2({number(y)}, {number(x)}) gives {number(angle)}° counterclockwise from +x.")


def lesson(exercise):
    frame = exercise.frame
    terms = list(actions(frame))
    whole = "Whole frame"
    scopes = list(frame.bodies)
    if exercise.family in ("cantilever","girder"):
        scopes.reverse()  # release the end span first, then carry hinge forces inward
    order = [whole,*scopes] if exercise.family == "bracket" else [*scopes,whole]
    notes = []
    for s in frame.supports:
        keys = [t.unknown for t in terms if t.unknown and t.point == frame.points[s.joint]]
        notes.append(f"The {s.kind} at {s.joint} supplies " + ", ".join(keys) + ".")
    for p in frame.pins:
        notes.append(f"{p.at}x and {p.at}y act right and up on {p.first}. Their opposites act on {p.second}.")
    for l in frame.loads:
        if l.kind == "udl":
            length = dist(frame.points[l.at],frame.points[l.end])
            direction = ("up" if l.value>0 else "down") if l.axis=="y" else ("right" if l.value>0 else "left")
            notes.append(f"Replace the load on {l.at}{l.end} by {number(abs(l.value))} kN/m × {number(length)} m "
                         f"= {number(abs(l.value)*length)} kN {direction}, {number(length/2)} m from {l.at} along the segment.")
    for body in frame.bodies:
        if ends := frame.two_force(body):
            notes.append(f"{body} has forces only at {' and '.join(ends)}. They must be equal, opposite and collinear.")
    equations = balances(frame,terms,order)
    steps, derived = elimination(exercise,equations)
    global_rows = []
    for eq in (e for e in equations if e.scope == whole):
        if eq.name.startswith("ΣM") and global_rows:
            continue
        global_rows.append(eq.line(derived))
    return {"notes":notes, "actions":[asdict(t) for t in terms],
            "steps":steps,
            "global_check":global_rows,
            "answers":[answer(t,frame,exercise.result.values) for t in exercise.targets]}
