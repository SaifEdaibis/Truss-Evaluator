"""Axial member calculations in N, mm and MPa. Geometry sizes are in mm."""
from dataclasses import dataclass
from math import isfinite, pi


@dataclass(frozen=True)
class Section:
    kind: str
    width: float = 0
    depth: float = 0
    flange: float = 0

    @property
    def variable(self):
        return {"rectangle":"width","square":"side","circle":"diameter","built-up box":"side wall thickness",
                "I-section":"web thickness"}.get(self.kind, "thickness")

    def area(self, size: float) -> float:
        if not all(isfinite(x) and x >= 0 for x in (size,self.width,self.depth,self.flange)) or size == 0:
            raise ValueError("Section dimensions must be finite and positive")
        b,h,t = self.width,self.depth,size
        if self.kind == "circle":
            return pi*t*t/4
        if self.kind == "square":
            return t*t
        if self.kind == "rectangle" and h > 0:
            return t*h
        if self.kind == "tube" and 2*t < b:
            return pi*t*(b-t)
        if self.kind in ("square tube","rectangular tube") and 2*t < min(b,h):
            if self.kind == "square tube" and b != h:
                raise ValueError("Square tube requires equal outer sides")
            return 2*t*(b+h-2*t)
        if self.kind == "built-up box" and 0 < 2*self.flange < h and 2*t < b:
            return 2*b*self.flange + 2*t*(h-2*self.flange)
        if self.kind == "I-section" and 0 < 2*self.flange < h and t < b:
            return 2*b*self.flange + t*(h-2*self.flange)
        raise ValueError("Invalid cross-section dimensions or shape")

    @property
    def formula(self):
        return {"circle":"πd²/4","square":"s²","rectangle":"bh","tube":"πt(D − t)",
                "square tube":"2t(b + h − 2t)","rectangular tube":"2t(b + h − 2t)",
                "built-up box":"2bf + 2t(h − 2f)","I-section":"2bf + t(h − 2f)"}[self.kind]


def axial(force_kn, length_m, area_mm2, modulus_mpa):
    if not isfinite(force_kn) or not all(isfinite(v) and v > 0 for v in (length_m,area_mm2,modulus_mpa)):
        raise ValueError("Invalid axial member data")
    stress = 1000*force_kn/area_mm2
    strain = stress/modulus_mpa
    return stress, strain, strain*1000*length_m


def tensile_design(forces_kn, factor, limit_mpa, section, increment):
    """First feasible catalogue size. Only specified tensile members participate."""
    if not forces_kn or not all(isfinite(v) and v > 0 for v in forces_kn.values()):
        raise ValueError("The design set must consist of tensile members")
    if not all(isfinite(v) and v > 0 for v in (factor,limit_mpa,increment)):
        raise ValueError("Invalid design criterion")
    governing = max(forces_kn,key=forces_kn.get)
    required = 1000*factor*forces_kn[governing]/limit_mpa
    previous = 0.0
    for index in range(1,1001):
        size = increment*index
        area = section.area(size)
        if area >= required:
            return governing, required, size, area, previous
        previous = area
    raise ValueError("No feasible catalogue size")
