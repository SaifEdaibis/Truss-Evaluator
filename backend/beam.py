"""Simply supported horizontal load-transfer beam, in metres and kN."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Beam:
    left: str
    right: str
    span: float
    udl: float
    point: float
    station: float

    def reactions(self):
        if (not all(isfinite(v) for v in (self.span,self.udl,self.point,self.station))
                or self.span <= 0 or min(self.udl,self.point) < 0 or self.udl+self.point <= 0
                or not 0 <= self.station <= self.span or self.left == self.right):
            raise ValueError("Invalid simply supported beam loading")
        distributed = self.udl*self.span
        right = (distributed*self.span/2 + self.point*self.station)/self.span
        return distributed+self.point-right, right
