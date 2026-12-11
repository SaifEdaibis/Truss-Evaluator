from dataclasses import replace
from math import inf, nan, sqrt

import pytest

from backend.generator import FAMILIES, generate_truss
from backend.truss import InvalidTruss, Joint, Load, Member, Support, Truss, solve_truss, validate_truss


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("difficulty", ("easy", "medium", "hard"))
def test_generated_family_and_difficulty_are_stable_and_equilibrated(family, difficulty):
    truss = generate_truss(1204, difficulty, family)
    validate_truss(truss)
    assert 5 <= len(truss.joints) <= 15
    assert len(truss.members) + 3 == 2 * len(truss.joints)
    assert len(truss.loads) >= {"easy": 1, "medium": 2, "hard": 3}[difficulty]
    solution = solve_truss(truss)
    assert solution["checks"]["max_joint_residual"] < 1e-7
    assert abs(solution["checks"]["global_fx"]) < 1e-7
    assert abs(solution["checks"]["global_fy"]) < 1e-7
    assert abs(solution["checks"]["global_moment"]) < 1e-6


@pytest.mark.parametrize("family", FAMILIES)
def test_forced_zero_force_variant_contains_an_exact_zero_member(family):
    truss = generate_truss(229, "medium", family, include_zero_force=True)
    result = solve_truss(truss)
    assert "zero" in result["force_type"].values()
    assert len(truss.joints) <= 15
    extension_joint = truss.joints[-1]
    attached = [member for member in truss.members
                if extension_joint.id in (member.start, member.end)]
    coordinates = {joint.id: (joint.x, joint.y) for joint in truss.joints}
    assert len(attached) == 2
    assert any(coordinates[member.start][1] == coordinates[member.end][1] for member in attached)


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("seed", range(8))
def test_generated_joint_coordinates_use_clean_half_metre_dimensions(family, seed):
    truss = generate_truss(seed, "hard", family, include_zero_force=True)
    for joint in truss.joints:
        assert joint.x * 2 == pytest.approx(round(joint.x * 2), abs=1e-9)
        assert joint.y * 2 == pytest.approx(round(joint.y * 2), abs=1e-9)


def test_known_symmetric_triangle_has_expected_member_forces():
    truss = Truss(
        joints=(Joint("A", 0, 0), Joint("B", 4, 0), Joint("C", 2, 3)),
        members=(Member("AB", "A", "B"), Member("AC", "A", "C"), Member("BC", "B", "C")),
        supports=(Support("A", "pin"), Support("B", "roller")),
        loads=(Load("C", 0, -10),),
    )
    result = solve_truss(truss)
    assert result["reactions"]["RAy"] == pytest.approx(5)
    assert result["reactions"]["RBy"] == pytest.approx(5)
    assert result["member_forces"]["AB"] == pytest.approx(10/3)
    assert result["member_forces"]["AC"] == pytest.approx(-5*sqrt(13)/3)
    assert result["member_forces"]["BC"] == pytest.approx(-5*sqrt(13)/3)


@pytest.mark.parametrize("family", FAMILIES)
def test_section_method_finds_three_cut_members_and_reproduces_forces(family):
    truss = generate_truss(553, "medium", family)
    result = solve_truss(truss, method="sections")
    section_step = next(step for step in result["steps"] if "section" in step)
    assert len(section_step["section"]["member_ids"]) == 3
    for equation in section_step["equations"]:
        force_values = {**result["reactions"], **result["member_forces"]}
        lhs = sum(term["coefficient"] * force_values[term["unknown"]] for term in equation["terms"])
        assert lhs == pytest.approx(equation["rhs"], abs=1e-7)


def test_worked_joint_equations_reproduce_the_numeric_solution():
    result = solve_truss(generate_truss(451, "hard", "pratt"))
    force_values = {**result["reactions"], **result["member_forces"]}
    for step in result["steps"]:
        for equation in step.get("equations", []):
            lhs = sum(term["coefficient"] * force_values[term["unknown"]] for term in equation["terms"])
            assert lhs == pytest.approx(equation["rhs"], abs=1e-7)


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("difficulty", ("easy", "medium", "hard"))
def test_joint_steps_solve_their_unknowns_from_their_own_equations(family, difficulty):
    truss = generate_truss(640 + len(family) + len(difficulty), difficulty, family)
    result = solve_truss(truss)
    joint_steps = [step for step in result["steps"] if step["title"].startswith("Joint ")]
    assert joint_steps
    for step in joint_steps:
        assert step["values"]
        for equation in step["equations"]:
            lhs = sum(term["coefficient"] * step["values"][term["unknown"]]
                      for term in equation["terms"])
            assert lhs == pytest.approx(equation["rhs"], abs=1e-7)


@pytest.mark.parametrize("bad_value", (nan, inf, -inf, "invalid"))
def test_rejects_non_finite_or_non_numeric_coordinates(bad_value):
    truss = generate_truss(31, "easy", "warren")
    joints = (replace(truss.joints[0], x=bad_value), *truss.joints[1:])
    with pytest.raises(InvalidTruss, match="finite"):
        validate_truss(replace(truss, joints=joints))


def test_rejects_duplicate_support_and_mechanism():
    truss = generate_truss(32, "easy", "warren")
    with pytest.raises(InvalidTruss, match="one support"):
        validate_truss(replace(truss, supports=(*truss.supports, Support(truss.supports[0].joint, "roller"))))
    with pytest.raises(InvalidTruss):
        validate_truss(replace(truss, members=truss.members[:-1]))


def test_seeded_generation_is_reproducible():
    assert generate_truss(90210, "hard", "howe") == generate_truss(90210, "hard", "howe")


def test_hard_set_contains_unequal_panels_axis_loads_and_both_support_orientations():
    cases = [generate_truss(seed, "hard", "pratt") for seed in range(24)]
    assert all(len(case.loads) >= 3 for case in cases)
    assert all((load.fx == 0) != (load.fy == 0) for case in cases for load in case.loads)
    assert any(any(load.fx != 0 for load in case.loads) for case in cases)
    assert any(any(load.fy != 0 for load in case.loads) for case in cases)
    assert any(any(abs((case.joints[i+1].x-case.joints[i].x) -
                       (case.joints[i+2].x-case.joints[i+1].x)) > 0.1 for i in range(2))
               for case in cases)
    pin_sides = set()
    for case in cases:
        joint_x = {joint.id: joint.x for joint in case.joints}
        pin_x = joint_x[case.supports[0].joint]
        pin_sides.add("left" if pin_x == min(joint.x for joint in case.joints) else "right")
    assert pin_sides == {"left", "right"}


def test_one_hundred_twenty_generated_problems_use_axis_loads_and_balance():
    for family in FAMILIES:
        for difficulty in ("easy", "medium", "hard"):
            for seed in range(5):
                truss = generate_truss(seed, difficulty, family)
                assert all((load.fx == 0) != (load.fy == 0) for load in truss.loads)
                checks = solve_truss(truss)["checks"]
                assert checks["max_joint_residual"] < 1e-7
                assert abs(checks["global_fx"]) < 1e-7
                assert abs(checks["global_fy"]) < 1e-7
                assert abs(checks["global_moment"]) < 1e-6


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("difficulty", ("easy", "medium", "hard"))
def test_standard_truss_chords_and_posts_are_exactly_aligned(family, difficulty):
    truss = generate_truss(751 + len(family) + len(difficulty), difficulty, family,
                           include_zero_force=False)
    bottom_y = min(joint.y for joint in truss.joints)
    top_y = max(joint.y for joint in truss.joints)
    lower = sorted((joint for joint in truss.joints if joint.y == bottom_y), key=lambda joint: joint.x)
    upper = sorted((joint for joint in truss.joints if joint.y == top_y), key=lambda joint: joint.x)

    assert len({joint.y for joint in lower}) == 1
    assert len({joint.y for joint in upper}) == 1
    assert all((next_joint.x - joint.x) in (3.0, 3.5, 4.0, 4.5)
               for joint, next_joint in zip(lower, lower[1:]))
    for member in truss.members:
        start = next(joint for joint in truss.joints if joint.id == member.start)
        end = next(joint for joint in truss.joints if joint.id == member.end)
        if start.y == bottom_y and end.y == bottom_y:
            assert start.y == end.y
        if start.y == top_y and end.y == top_y:
            assert start.y == end.y
    if family in ("pratt", "howe", "crossing", "diamond", "k_braced"):
        assert len(lower) == len(upper)
        assert all(bottom.x == top.x for bottom, top in zip(lower, upper))


@pytest.mark.parametrize("family", ("gable", "polygonal"))
def test_roof_families_have_purposeful_chord_elevation_changes(family):
    truss = generate_truss(828, "medium", family, include_zero_force=False)
    lower_y = min(joint.y for joint in truss.joints)
    upper = sorted((joint for joint in truss.joints if joint.y > lower_y), key=lambda joint: joint.x)
    assert len({round(joint.y, 6) for joint in upper}) >= 3
    assert all(a.x < b.x for a, b in zip(upper, upper[1:]))


def test_crossing_family_keeps_crossing_bars_unconnected_and_stable():
    truss = generate_truss(19, "medium", "crossing", include_zero_force=False)
    assert len(truss.non_joint_crossings) == 1
    assert len(solve_truss(truss)["member_forces"]) == len(truss.members)


@pytest.mark.parametrize("family", ("diamond", "k_braced"))
@pytest.mark.parametrize("difficulty", ("easy", "medium", "hard"))
def test_multilevel_bracing_families_are_determinate_and_equilibrated(family, difficulty):
    truss = generate_truss(1700 + len(family) + len(difficulty), difficulty, family, include_zero_force=False)
    result = solve_truss(truss)
    assert len(truss.joints) <= 15
    assert result["checks"]["max_joint_residual"] < 1e-8
    assert abs(result["checks"]["global_moment"]) < 1e-8
    assert any(min(joint.y for joint in truss.joints) < joint.y < max(j.y for j in truss.joints)
               for joint in truss.joints)


@pytest.mark.parametrize("family", FAMILIES)
def test_each_template_generates_reliably_over_a_seed_range(family):
    for seed in range(12):
        truss = generate_truss(seed, "medium", family, include_zero_force=False)
        result = solve_truss(truss)
        assert len(truss.joints) <= 15
        assert result["checks"]["max_joint_residual"] < 1e-8


@pytest.mark.parametrize("bad_value", (nan, inf, -inf))
def test_rejects_non_finite_applied_loads(bad_value):
    truss = generate_truss(91, "medium", "warren")
    with pytest.raises(InvalidTruss, match="finite"):
        validate_truss(replace(truss, loads=(Load(truss.loads[0].joint, bad_value, -3.0),)))


def test_rejects_zero_length_member_geometry():
    truss = generate_truss(92, "easy", "warren")
    member = truss.members[0]
    joints = tuple(replace(joint, x=0, y=0) if joint.id == member.end else joint for joint in truss.joints)
    with pytest.raises(InvalidTruss, match="zero length"):
        validate_truss(replace(truss, joints=joints))


def test_rejects_members_crossing_without_a_joint():
    crossing = Truss(
        joints=(Joint("A", 0, 0), Joint("B", 2, 0), Joint("C", 2, 2), Joint("D", 0, 2)),
        members=(Member("AB", "A", "B"), Member("BC", "B", "C"),
                 Member("AC", "A", "C"), Member("AD", "A", "D"), Member("BD", "B", "D")),
        supports=(Support("A", "pin"), Support("B", "roller")),
        loads=(Load("C", 0, -5),),
    )
    with pytest.raises(InvalidTruss, match="cross without a joint"):
        validate_truss(crossing)


@pytest.mark.parametrize("family", FAMILIES)
def test_independent_displacement_solution(family):
    from backend.audit import verify
    for method in ("joints", "sections"):
        truss = generate_truss(24, "hard", family, method=method)
        verify(truss, solve_truss(truss, method))


@pytest.mark.parametrize("components", [(0, 0), (-3, 4)])
def test_solver_requires_nonzero_axis_loads(components):
    truss = generate_truss(7)
    with pytest.raises(InvalidTruss, match="axis aligned"):
        validate_truss(replace(truss, loads=(Load(truss.joints[0].id, *components),)))


def test_rejects_near_mechanism_with_separate_supports():
    triangle = Truss((Joint("A", 0, 0), Joint("B", 4, 0), Joint("C", 2, 5e-10)),
                     (Member("AB", "A", "B"), Member("BC", "B", "C"), Member("AC", "A", "C")),
                     (Support("A", "pin"), Support("B", "roller")), (Load("C", 0, -1),))
    with pytest.raises(InvalidTruss, match="ill-conditioned"):
        validate_truss(triangle)
