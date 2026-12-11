"""Seeded generation of textbook-style, determinate truss templates."""
from __future__ import annotations

from collections import Counter
import random

from .truss import Joint, Load, Member, Support, Truss, solve_truss, InvalidTruss


FAMILIES = ("warren", "pratt", "howe", "gable", "polygonal", "crossing", "diamond", "k_braced")
DIFFICULTY_PANELS = {"easy": (2, 3), "medium": (3, 5), "hard": (4, 6)}
LABELS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _half_metre(value: float) -> float:
    """Quantize generated elevations to clean half-metre increments."""
    return round(value * 2) / 2


def _family_title(family: str) -> str:
    return "K-braced" if family == "k_braced" else family.title()


def family_for_seed(seed: int) -> str:
    """Choose a repeatable family independently of candidate retry behavior."""
    return random.Random(seed).choice(FAMILIES)


def _label(index: int) -> str:
    if index >= len(LABELS):
        raise ValueError("This generator supports at most 26 joints")
    return LABELS[index]


def _make_geometry(rng: random.Random, family: str, panels: int):
    # Use textbook-friendly dimensions while retaining unequal panels. A given
    # truss has straight, level chords; variation is between panels/problems,
    # not small random coordinate noise that makes intended horizontals tilt.
    panel_options = (3.0, 4.0)
    widths = [rng.choice(panel_options) for _ in range(panels)]
    if panels > 1 and len(set(widths)) == 1:
        widths[-1] = panel_options[(panel_options.index(widths[-1]) + 1) % len(panel_options)]
    if family == "gable":
        # Each roof face is straight. Equal runs on that face give equal
        # half-metre rises; different runs on opposite faces allow asymmetry.
        ridge = rng.randint(1, panels - 1)
        widths = [widths[0]] * ridge + [widths[-1]] * (panels-ridge)
    bottom_x = [0.0]
    for width in widths:
        bottom_x.append(bottom_x[-1] + width)
    lower = [(x, 0.0) for x in bottom_x]
    height = rng.choice((3.0, 4.0))
    if family == "warren":
        upper = [(bottom_x[i] + width / 2, height) for i, width in enumerate(widths)]
    else:
        # Purposeful coordinate profiles: roofs are sloped by construction;
        # standard Pratt/Howe/crossing templates retain level chords.
        if family == "gable":
            ridge_height = height + 0.5 * max(ridge, panels-ridge)
            upper = [(x, ridge_height - 0.5 * abs(i-ridge)) for i, x in enumerate(bottom_x)]
        elif family == "polygonal":
            peak_index = rng.randint(max(1, panels // 2), min(panels - 1, (panels + 1) // 2 + 1))
            peak_x = bottom_x[peak_index]
            left_eave, right_eave = rng.choice((1.5, 2.0, 2.5)), rng.choice((1.5, 2.0, 2.5))
            upper = [(x, _half_metre(left_eave + (height-left_eave)*x/peak_x) if x <= peak_x
                      else _half_metre(height + (right_eave-height)*(x-peak_x)/(bottom_x[-1]-peak_x)))
                      for x in bottom_x]
        else:
            upper = [(x, height) for x in bottom_x]
    return lower, upper, widths


def _base_truss(rng: random.Random, family: str, panels: int, pin_at_right: bool) -> tuple[Truss, list[str], list[str]]:
    lower, upper, _ = _make_geometry(rng, family, panels)
    lower_ids = [_label(i) for i in range(panels + 1)]
    upper_ids = [_label(panels + 1 + i) for i in range(len(upper))]
    joints = [Joint(key, *point) for key, point in zip(lower_ids, lower)]
    joints.extend(Joint(key, *point) for key, point in zip(upper_ids, upper))
    members: list[Member] = []

    def add(start: str, end: str) -> None:
        members.append(Member(f"M{len(members)+1}", start, end))

    # Chords
    for i in range(panels):
        add(lower_ids[i], lower_ids[i+1])
    for i in range(len(upper_ids)-1):
        add(upper_ids[i], upper_ids[i+1])

    if family == "warren":
        # Mid-panel upper nodes form alternating triangles with the lower chord.
        for i in range(panels):
            add(upper_ids[i], lower_ids[i])
            add(upper_ids[i], lower_ids[i+1])
    else:
        for i in range(panels + 1):
            add(lower_ids[i], upper_ids[i])
        for i in range(panels):
            left_half = i < panels / 2
            diagonal_up_right = left_half if family in ("howe", "crossing") else not left_half
            if diagonal_up_right:
                add(lower_ids[i], upper_ids[i+1])
            else:
                add(upper_ids[i], lower_ids[i+1])

    pin_id, roller_id = (lower_ids[-1], lower_ids[0]) if pin_at_right else (lower_ids[0], lower_ids[-1])
    crossings: tuple[tuple[str, str], ...] = ()
    if family == "crossing":
        diagonal = next((member for member in members if {member.start, member.end} ==
                         {lower_ids[0], upper_ids[1]}), None)
        # Replace the first panel's post with the opposite diagonal. Their
        # interior intersection is deliberate and is not a connected joint.
        post = next((member for member in members if {member.start, member.end} ==
                     {lower_ids[1], upper_ids[1]}), None)
        if diagonal is not None and post is not None:
            members.remove(post)
            next_id = max(int(member.id[1:]) for member in members) + 1
            other = Member(f"M{next_id}", upper_ids[0], lower_ids[1])
            members.append(other)
            crossings = ((diagonal.id, other.id),)
    elif family == "diamond":
        # Refine a complete panel into four triangles around a true central joint.
        panel = max(0, min(panels - 1, panels // 2 - 1))
        corners = (lower_ids[panel], lower_ids[panel+1], upper_ids[panel], upper_ids[panel+1])
        diagonal = next(member for member in members if set((member.start, member.end)) in
                        (set((corners[0], corners[3])), set((corners[2], corners[1]))))
        right_post = next(member for member in members if {member.start, member.end} == {corners[1], corners[3]})
        members.remove(diagonal)
        members.remove(right_post)
        center_id = _label(len(joints))
        a = next(joint for joint in joints if joint.id == corners[0])
        b = next(joint for joint in joints if joint.id == corners[1])
        c = next(joint for joint in joints if joint.id == corners[2])
        d = next(joint for joint in joints if joint.id == corners[3])
        center = Joint(center_id, (a.x+b.x)/2, (a.y+c.y)/2)
        joints.append(center)
        next_id = max(int(member.id[1:]) for member in members) + 1
        members.extend(Member(f"M{next_id+i}", center_id, corner) for i, corner in enumerate(corners))
    elif family == "k_braced":
        # Refine one or two separated panels. Each center is on a vertical;
        # two diagonals meet there, making an explicit K web without a crossing.
        panel_indices = [0, 2] if panels >= 4 else [0]
        for panel in panel_indices:
            left_bottom, right_bottom = lower_ids[panel], lower_ids[panel+1]
            left_top, right_top = upper_ids[panel], upper_ids[panel+1]
            diagonal = next(member for member in members if set((member.start, member.end)) in
                            (set((left_bottom, right_top)), set((left_top, right_bottom))))
            split_left = rng.random() < 0.5
            bottom, top = (left_bottom, left_top) if split_left else (right_bottom, right_top)
            far_bottom, far_top = (right_bottom, right_top) if split_left else (left_bottom, left_top)
            post = next(member for member in members if {member.start, member.end} == {bottom, top})
            members.remove(diagonal)
            members.remove(post)
            middle_id = _label(len(joints))
            p_bottom = next(joint for joint in joints if joint.id == bottom)
            p_top = next(joint for joint in joints if joint.id == top)
            joints.append(Joint(middle_id, p_bottom.x, (p_bottom.y+p_top.y)/2))
            next_id = max(int(member.id[1:]) for member in members) + 1
            members.extend((Member(f"M{next_id}", bottom, middle_id),
                            Member(f"M{next_id+1}", middle_id, top),
                            Member(f"M{next_id+2}", middle_id, far_bottom),
                            Member(f"M{next_id+3}", middle_id, far_top)))
    truss = Truss(tuple(joints), tuple(members), (Support(pin_id, "pin"), Support(roller_id, "roller")),
                  (), f"{_family_title(family)} truss", crossings)
    return truss, lower_ids, upper_ids


def _loads(rng: random.Random, truss: Truss, lower_ids: list[str], upper_ids: list[str], difficulty: str,
           add_zero_force: bool) -> Truss:
    supported = {support.joint for support in truss.supports}
    eligible = [joint.id for joint in truss.joints if joint.id not in supported]
    count = rng.randint(1, 2) if difficulty == "easy" else rng.randint(2, 3) if difficulty == "medium" else rng.randint(3, 4)
    count = min(count, len(eligible))
    selected = rng.sample(eligible, count)
    loads = []
    for joint_id in selected:
        magnitude = rng.choice((6.0, 8.0, 10.0, 12.0, 15.0)) * (1.0 if difficulty == "easy" else 1.25 if difficulty == "medium" else 1.5)
        axis = rng.choice(("x", "y"))
        sign = rng.choice((-1.0, 1.0))
        loads.append(Load(joint_id, sign*magnitude if axis == "x" else 0.0,
                          sign*magnitude if axis == "y" else 0.0))

    joints = list(truss.joints)
    members = list(truss.members)
    if add_zero_force:
        # Add a triangular end panel. A load collinear with one side leaves the
        # other side exactly unloaded by joint equilibrium.
        bottom = lower_ids[-1]
        p_bottom = next(j for j in joints if j.id == bottom)
        adjacent = upper_ids[-1]
        p_adjacent = next(j for j in joints if j.id == adjacent)
        previous_bottom = next(j for j in joints if j.id == lower_ids[-2])
        last_panel = p_bottom.x - previous_bottom.x
        # Add a level extension panel. At q, the applied load is collinear with
        # q-to-bottom, while q-to-upper is the zero-force member.
        q = Joint(_label(len(joints)), p_bottom.x + last_panel / 2, p_bottom.y)
        next_id = max(int(member.id[1:]) for member in members) + 1
        q_to_bottom = Member(f"M{next_id}", q.id, bottom)
        q_to_adjacent = Member(f"M{next_id+1}", q.id, adjacent)
        members.extend((q_to_bottom, q_to_adjacent))
        joints.append(q)
        magnitude = rng.choice((6.0, 8.0, 10.0))
        loads.append(Load(q.id, -magnitude, 0.0))
    return Truss(tuple(joints), tuple(members), truss.supports, tuple(loads), truss.name, truss.non_joint_crossings)


def reasoning_score(truss: Truss) -> int:
    """Count load resultants, mixed axes, eccentric horizontal loads and web complexity."""
    loads = truss.loads
    coords = {joint.id: joint for joint in truss.joints}
    datum = min(j.y for j in truss.joints)
    return (len(loads) + int(any(l.fx for l in loads) and any(l.fy for l in loads))
            + int(any(l.fx and coords[l.joint].y != datum for l in loads))
            + int(len({j.y for j in truss.joints}) > 2 or bool(truss.non_joint_crossings)))


def generate_solved(seed: int | None = None, difficulty: str = "easy", family: str | None = None,
                   include_zero_force: bool | None = None, method: str = "joints",
                   rejections: Counter | None = None) -> tuple[Truss, dict]:
    """Create and independently validate a randomly loaded determinate truss.

    The returned structure is accepted only after rank, solve, per-joint balance,
    and whole-truss equilibrium checks pass.
    """
    rng = random.Random(seed)
    if difficulty not in DIFFICULTY_PANELS:
        raise ValueError("difficulty must be easy, medium, or hard")
    if family is not None and family not in FAMILIES:
        raise ValueError(f"family must be one of: {', '.join(FAMILIES)}")
    if method not in ("joints", "sections"):
        raise ValueError("method must be joints or sections")
    low, high = DIFFICULTY_PANELS[difficulty]
    for _ in range(40):
        sampled_family = rng.choice(FAMILIES)
        chosen_family = family or sampled_family
        panels = rng.randint(low, min(high, 5) if chosen_family in ("diamond", "k_braced") else high)
        zero_case = include_zero_force if include_zero_force is not None else rng.random() < 0.22
        base, lower, upper = _base_truss(rng, chosen_family, panels, rng.random() < 0.5)
        candidate = _loads(rng, base, lower, upper, difficulty, zero_case)
        try:
            score = reasoning_score(candidate)
            low_score, high_score = {"easy": (1, 5), "medium": (3, 7), "hard": (5, 9)}[difficulty]
            if not low_score <= score <= high_score:
                raise InvalidTruss("Outside requested reasoning band")
            result = solve_truss(candidate, method=method)
            if zero_case and "zero" not in result["force_type"].values():
                raise InvalidTruss("Missing requested zero member")
            return candidate, result
        except InvalidTruss as exc:
            if rejections is not None:
                rejections[str(exc)] += 1
    raise RuntimeError("Unable to generate a stable, determinate truss after 40 attempts")


def generate_truss(seed: int | None = None, difficulty: str = "easy", family: str | None = None,
                   include_zero_force: bool | None = None, method: str = "joints") -> Truss:
    return generate_solved(seed, difficulty, family, include_zero_force, method)[0]
