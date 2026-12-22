"""Version f1. Small frame families chosen by difficulty before dimensions and loading."""
from collections import Counter
from dataclasses import asdict, dataclass
from random import Random

from ..model import Support
from .model import Frame, Load, Pin
from .solver import Result, solve

POOLS = {"easy": ("bracket","cantilever"), "medium": ("portal","bracket","cantilever"),
         "hard": ("suspended","girder")}
TITLES = {"bracket":"Wall bracket with a diagonal link", "cantilever":"Hinged cantilever with an end bearing",
          "portal":"Portal with a crown hinge", "suspended":"Suspended span between bent arms",
          "girder":"Continuous girder with two internal releases"}


def bearing(rng, at):
    return Support(at, rng.choice(("roller","rocker")), 0)


def bracket(rng, level):
    b, h, tip = rng.randint(3,5), rng.randint(2,4), rng.randint(1,3)
    points = {"A":(0,h),"C":(0,0),"B":(b,h),"D":(b+tip,h)}
    loads = [Load("ABD",rng.choice(("B","D")),"force",-rng.randint(4,12),"y")]
    if level == "medium":
        loads.append(Load("ABD","A","udl",-rng.randint(2,5),"y","B"))
    return Frame(points, {"ABD":("A","B","D"), "CB":("C","B")}, (Pin("B","ABD","CB"),),
                 (Support("A","pin",-90),Support("C","pin",-90)), tuple(loads))


def cantilever(rng, level):
    a, b, c = rng.randint(2,4), rng.randint(2,3), rng.randint(2,4)
    if level == "medium" and rng.choice((True,False)):
        # The outer arm pushes into a wall bearing. A couple can instead unseat it.
        points = {"A":(0,0),"B":(a,0),"P":(a,b),"C":(a,b+c)}
        wall = Support("C",rng.choice(("roller","rocker")),90)
        loads = (Load("BPC","P","force",rng.randint(4,14),"x"),
                 Load("BPC","B","couple",rng.choice((-1,1))*rng.randint(4,14),"m"))
        return Frame(points, {"AB":("A","B"),"BPC":("B","P","C")}, (Pin("B","AB","BPC"),),
                     (Support("A","fixed",-90),wall), loads)
    offset = rng.randint(1,3) if level == "medium" else 0
    points = {"A":(0,0),"B":(a,offset),"P":(a+b,offset),"C":(a+b+c,offset)}
    loads = [Load("BPC","P","force",-rng.randint(4,14),"y")]
    if level == "medium":
        loads.append(Load("BPC","B","couple",rng.choice((-1,1))*rng.randint(4,14),"m"))
    return Frame(points, {"AB":("A","B"),"BPC":("B","P","C")}, (Pin("B","AB","BPC"),),
                 (Support("A","fixed",-90), bearing(rng,"C")), tuple(loads))


def portal(rng, level):
    a, b, h = rng.randint(2,4), rng.randint(2,4), rng.randint(3,5)
    points = {"A":(0,0),"E":(0,h),"B":(a,h),"F":(a+b,h),"C":(a+b,rng.randint(0,2))}
    load = (Load("AEB","E","udl",-rng.randint(2,5),"y","B") if rng.choice((True,False))
            else Load("AEB","E","force",rng.randint(4,12),"x"))
    loads = (load, Load("BFC","F","couple",rng.choice((-1,1))*rng.randint(4,10),"m"))
    return Frame(points, {"AEB":("A","E","B"),"BFC":("B","F","C")}, (Pin("B","AEB","BFC"),),
                 (Support("A","pin",0),Support("C","pin",0)), loads)


def suspended(rng, level):
    a, b, h = rng.randint(2,4), rng.randint(3,5), rng.randint(2,4)
    end = a+b+rng.randint(2,4)
    points = {"A":(0,0),"E":(0,h),"B":(a,h),"C":(a+b,h),"F":(end,h),"D":(end,rng.randrange(h))}
    loads = (Load("AEB","A","udl",rng.randint(2,4),"x","E"),
             Load("BC","B","udl",-rng.randint(2,5),"y","C"),
             Load("CFD","F","couple",rng.choice((-1,1))*rng.randint(4,14),"m"))
    return Frame(points, {"AEB":("A","E","B"),"BC":("B","C"),"CFD":("C","F","D")},
                 (Pin("B","AEB","BC"),Pin("C","BC","CFD")),
                 (Support("A","pin",0),Support("D","fixed",0)), loads)


def girder(rng, level):
    xs = [0]
    for _ in range(5):
        xs.append(xs[-1]+rng.randint(2,4))
    rise = rng.randint(1,2)
    upper = rise + rng.randint(1,2)
    elevations = (0,rise,rise,upper,upper,upper)
    points = dict(zip("ABDCEF",zip(xs,elevations)))
    loads = (Load("BDC","B","udl",-rng.randint(2,5),"y","D"),
             Load("CEF","E","force",-rng.randint(6,14),"y"),
             Load("CEF","C","couple",rng.choice((-1,1))*rng.randint(4,18),"m"),
             Load("BDC","D","force",rng.choice((-1,1))*rng.randint(2,6),"x"))
    return Frame(points, {"AB":("A","B"),"BDC":("B","D","C"),"CEF":("C","E","F")},
                 (Pin("B","AB","BDC"),Pin("C","BDC","CEF")),
                 (Support("A","fixed",-90),bearing(rng,"D"),bearing(rng,"F")), loads)


BUILDERS = {fn.__name__:fn for fn in (bracket,cantilever,portal,suspended,girder)}


@dataclass(frozen=True)
class Target:
    kind: str
    at: str
    body: str | None = None

    def question(self, frame):
        if self.kind == "support":
            support = next(s for s in frame.supports if s.joint == self.at)
            if support.kind in ("rocker","roller"):
                return f"Determine the normal reaction at the {support.kind} at {self.at}."
            parts = "force components and reaction moment" if support.kind == "fixed" else "horizontal and vertical reaction components"
            return f"Determine the {parts} at support {self.at}."
        if self.kind == "link":
            return f"Find the axial force in link {self.body} and classify it as tension or compression."
        description = "magnitude and direction" if self.kind == "resultant" else "horizontal and vertical components"
        return f"Find the {description} of the force exerted at pin {self.at} on member {self.body}."


@dataclass
class Exercise:
    seed: int
    difficulty: str
    family: str
    frame: Frame
    result: Result
    targets: tuple[Target, ...]
    rejected: Counter

    def question(self):
        return {"problem_id":f"f1.{self.seed}.{self.difficulty}", "difficulty":self.difficulty,
                "family":self.family, "title":TITLES[self.family], "frame":asdict(self.frame),
                "questions":[t.question(self.frame) for t in self.targets],
                "fingerprint":"|".join([self.family, *[f"{s.kind}{s.surface_deg}" for s in self.frame.supports],
                                        *[l.kind+l.axis for l in self.frame.loads],
                                        *[t.kind+t.at for t in self.targets]])}


def generate(seed, difficulty):
    pool = POOLS[difficulty]
    family = pool[seed % len(pool)]
    rng = Random(seed)
    rejected = Counter()
    for _ in range(40):
        frame = BUILDERS[family](rng,difficulty)
        try:
            result = solve(frame)
        except ValueError as exc:
            if str(exc) != "Tensile bearing contact":
                raise
            rejected[str(exc)] += 1
            continue
        p = rng.choice(frame.pins)
        body = rng.choice((p.first,p.second))
        pin = Target(rng.choice(("components","resultant")),p.at,body)
        if family == "bracket" and frame.two_force("CB") and rng.choice((True,False)):
            pin = Target("link","B","CB")
        if pin.kind == "resultant" and abs(result.values[p.at+"x"])+abs(result.values[p.at+"y"]) < 1e-8:
            pin = Target("components",p.at,body)
        support = Target("support",rng.choice(frame.supports).joint)
        return Exercise(seed,difficulty,family,frame,result,(support,pin),rejected)
    raise RuntimeError("Could not generate a seated frame")
