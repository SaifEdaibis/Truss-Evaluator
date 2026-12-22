"""Answer descriptors are public. Expected values stay in the grading request."""
from math import isclose, isfinite
import re

from pydantic import BaseModel, Field


class Submission(BaseModel):
    answers: dict[str, str] = Field(min_length=1, max_length=160)


def answer_key(t, result, category, targets, item=None):
    fields = {}
    names = {m.id: m.start + m.end for m in t.members}

    def add(key, label, expected, unit="", kind="number"):
        fields[key] = (dict(key=key, label=label, unit=unit, kind=kind), expected)

    objective = item["objective"] if item else ""
    if item and item["beam"]:
        for load in t.loads:
            add("beam:" + load.joint, "Beam reaction at " + load.joint, -load.fy, "kN")
    if item and item["unknown_load"]:
        load = t.loads[0]
        add("P", "Applied load P", abs(load.fx) + abs(load.fy), "kN")
        return fields

    reactions = category == "reactions" or (not item and category == "mixed")
    if item:
        from .exam import TASKS
        reactions = TASKS[objective].category == "reactions"
    if reactions:
        for k, value in result["reactions"].items():
            add("reaction:" + k, k, value, "kN")
        if item or category == "reactions":
            return fields
    zeros = "zero" in objective if item else category in ("zero_force", "mixed")
    if zeros:
        members = targets if item else [m for m, kind in result["force_type"].items() if kind == "zero"]
        add("zeros", "Zero-force members (joint pairs)", {''.join(sorted(names[m])) for m in members}, kind="members")
        if item or category == "zero_force":
            return fields
    for m in targets or result["member_forces"]:
        add("member:" + m, names[m] + " magnitude", abs(result["member_forces"][m]), "kN")
        add("state:" + m, names[m] + " classification", result["force_type"][m], kind="classification")
    axial = result.get("axial_result")
    if axial:
        design = axial["design"]
        if design:
            add("area", "Minimum area", design["required_mm2"], "mm²")
            add("size", "Manufactured " + item["section"]["variable"], axial["size_mm"], "mm")
            stress = design["factor"] * result["member_forces"][design["governing"]] * 1000 / axial["area_mm2"]
            add("factored", "Factored tensile stress", stress, "MPa")
        for k, label, unit in (("stress_mpa","Service stress","MPa"),("strain","Axial strain","mm/mm"),("delta_mm","Change in length","mm")):
            add(k, label, axial[k], unit)
    return fields


def grade(fields, submitted):
    output = {}
    for key, raw in submitted.items():
        if key not in fields or len(raw) > 500:
            raise ValueError("Unknown field or oversized answer")
        field, expected = fields[key]
        value = raw.strip()
        if field["kind"] == "members":
            pairs = re.split(r"[,;\s]+", value.upper())
            if not all(re.fullmatch("[A-Z]{2}", pair) for pair in pairs):
                raise ValueError("Enter member pairs separated by spaces or commas")
            output[key] = {''.join(sorted(pair)) for pair in pairs} == expected
        elif field["kind"] == "classification":
            if value not in ("tension", "compression", "zero"):
                raise ValueError("Choose a force classification")
            output[key] = value == expected
        else:
            number = float(value)
            if not isfinite(number):
                raise ValueError("Enter a finite number")
            # Very small strain and deformation answers must retain their sign and scale.
            if key == "size":
                # A manufacturing increment selects an exact catalogue dimension.
                output[key] = number == expected
            else:
                tolerance = 1e-10 if field["unit"] == "mm/mm" else 1e-6
                output[key] = isclose(number, expected, abs_tol=tolerance, rel_tol=.01)
    return output
