"""Assignment of plane roles: criteria 3 to 5 and 7 of spec 004."""

from fractions import Fraction

import pytest
from tests.analysis.ensemble_scores import ensemble, held, phrase_of, planes_of, stream_of
from tests.analysis.harmony_scores import line

from aretz_texture.analysis.plane_roles import assign_plane_roles, normalized_name
from aretz_texture.analysis.settings import PlaneRoleSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.core.texture import PhraseRoles, PlaneRole, RoleRule, TimeSpan

SETTINGS = PlaneRoleSettings()
SIX_PARTS = (
    ("Violin", line(("A5", 4), ("F5", 4))),
    ("Soprano 1", held("G5")),
    ("Soprano 2", held("E5")),
    ("Alto", held("B4")),
    ("Tenor", held("D4")),
    ("Bass", held("C3")),
)


def roles_of(score: Score, *planes: tuple[int, ...]) -> PhraseRoles:
    return assign_plane_roles(score, phrase_of(score), planes_of(score, *planes), SETTINGS)


def role_and_rule(roles: PhraseRoles) -> list[tuple[PlaneRole, RoleRule]]:
    return [(plane.role, plane.rule) for plane in roles.planes]


@pytest.mark.parametrize(
    ("name", "key", "number"),
    [
        ("Soprano 1", "soprano", 1),
        ("Soprano I", "soprano", 1),
        ("soprano.", "soprano", None),
        ("SOPRANO", "soprano", None),
        ("Violino II", "violino", 2),
        ("Timpani", "timpani", None),
        ("Trumpet 1,2", "trumpet", None),
        (None, "", None),
    ],
)
def test_a_part_name_is_read_by_its_first_word_and_the_number_after_it(
    name: str | None, key: str, number: int | None
) -> None:
    normalized = normalized_name(name)

    assert (normalized.key, normalized.number) == (key, number)


def test_the_melody_is_soprano_1_below_a_violin_and_the_other_voices_are_inner_lines() -> None:
    score = ensemble(*SIX_PARTS)

    roles = roles_of(score)

    assert role_and_rule(roles) == [
        (PlaneRole.HARMONIC_FILLER, RoleRule.INSTRUMENTAL_PLANE),
        (PlaneRole.MELODY, RoleRule.VOCAL_SOPRANO),
        (PlaneRole.INNER_LINE, RoleRule.VOCAL_LINE),
        (PlaneRole.INNER_LINE, RoleRule.VOCAL_LINE),
        (PlaneRole.INNER_LINE, RoleRule.VOCAL_LINE),
        (PlaneRole.BASS, RoleRule.VOCAL_BASS),
    ]
    assert roles.melody_stream == stream_of(score, 2)


def test_without_vocal_names_melody_and_bass_fall_back_to_register() -> None:
    score = ensemble(*((f"Oboe {number}", events) for number, (_, events) in enumerate(SIX_PARTS)))

    roles = roles_of(score)

    assert role_and_rule(roles)[0] == (PlaneRole.MELODY, RoleRule.HIGHEST_PLANE)
    assert role_and_rule(roles)[-1] == (PlaneRole.BASS, RoleRule.LOWEST_PLANE)
    assert roles.melody_stream is None


def test_the_continuo_gives_the_bass_when_no_vocal_bass_sings() -> None:
    score = ensemble(("Soprano", held("G5")), ("Continuo", held("C3")), ("Horn 1", held("E2")))

    roles = roles_of(score)

    assert role_and_rule(roles)[1] == (PlaneRole.BASS, RoleRule.CONTINUO)


def test_an_instrument_fused_with_the_soprano_is_not_kept_but_one_with_the_bass_is() -> None:
    score = ensemble(
        ("Cornet", held("G5")),
        ("Soprano", held("G5")),
        ("Alto", held("E4")),
        ("Bass", held("C3")),
        ("Continuo", held("C3")),
    )

    roles = roles_of(score, (1, 2), (3,), (4, 5))

    assert [plane.kept_streams for plane in roles.planes] == [
        (stream_of(score, 2),),
        (stream_of(score, 3),),
        (stream_of(score, 4), stream_of(score, 5)),
    ]


def test_a_timpani_part_is_percussion_whatever_its_register() -> None:
    score = ensemble(("Timpani", held("C6")), ("Soprano", held("G5")), ("Bass", held("C3")))

    roles = roles_of(score)

    assert role_and_rule(roles)[0] == (PlaneRole.PERCUSSION, RoleRule.PERCUSSION_INSTRUMENT)
    assert roles.planes[0].percussion_streams == (stream_of(score, 1),)
    assert roles.planes[0].kept_streams == ()


def test_a_timpani_fused_with_the_vocal_bass_is_never_a_kept_stream() -> None:
    score = ensemble(("Soprano", held("G5")), ("Bass", held("C3")), ("Timpani", held("C3")))

    roles = roles_of(score, (1,), (2, 3))

    assert roles.planes[1].role is PlaneRole.BASS
    assert roles.planes[1].kept_streams == (stream_of(score, 2),)
    assert roles.planes[1].percussion_streams == (stream_of(score, 3),)


@pytest.mark.parametrize(
    ("horn_duration", "role", "rule"),
    [
        (8, PlaneRole.PEDAL, RoleRule.SINGLE_PITCH_CLASS),
        (Fraction(8, 3), PlaneRole.HARMONIC_FILLER, RoleRule.INSTRUMENTAL_PLANE),
    ],
)
def test_one_pitch_class_is_a_pedal_over_the_phrase_and_a_filler_over_a_third_of_it(
    horn_duration: Fraction, role: PlaneRole, rule: RoleRule
) -> None:
    score = ensemble(
        ("Soprano", held("G5")), ("Horn", held("D4", horn_duration)), ("Bass", held("C3"))
    )

    assert role_and_rule(roles_of(score))[1] == (role, rule)


SCALE = ["C5", "D5", "E5", "F5", "G5", "A5", "B5", "C6", "D6", "E6"]


@pytest.mark.parametrize(
    ("divergent", "role", "doubled"),
    [(1, PlaneRole.DOUBLING, 1), (2, PlaneRole.HARMONIC_FILLER, None)],
)
def test_an_instrument_doubles_the_soprano_with_nine_of_ten_attacks_not_with_eight(
    divergent: int, role: PlaneRole, doubled: int | None
) -> None:
    violin = SCALE[: 10 - divergent] + ["C#4"] * divergent
    score = ensemble(
        ("Soprano", line(*((pitch, 1) for pitch in SCALE))),
        ("Violin", line(*((pitch, 1) for pitch in violin))),
        ("Bass", held("B2", 10)),
        bars=3,
    )

    plane = roles_of(score).planes[1]

    assert (plane.role, plane.doubled_plane_number) == (role, doubled)


@pytest.mark.parametrize(
    ("soprano", "bass", "stretches"),
    [
        pytest.param([("G5", 2), (None, 2), ("G5", 4)], [("C3", 8)], [(2, 4)], id="two spans"),
        pytest.param([("G5", 3), (None, 1), ("G5", 4)], [("C3", 8)], [], id="one span"),
        pytest.param([("G5", 8)], [("C3", 4), (None, 2), ("C3", 2)], [(4, 6)], id="bass only"),
    ],
)
def test_an_instrumental_stretch_is_two_tactus_spans_without_melody_or_bass_while_others_attack(
    soprano: list[tuple[str | None, int]],
    bass: list[tuple[str | None, int]],
    stretches: list[tuple[int, int]],
) -> None:
    score = ensemble(
        ("Violin", line(*(("A5", 1),) * 8)),
        ("Soprano", line(*soprano)),
        ("Alto", held("E4")),
        ("Tenor", held("C4")),
        ("Bass", line(*bass)),
    )

    found = roles_of(score).instrumental_stretches

    assert found == tuple(
        TimeSpan(onset=Fraction(onset), end=Fraction(end)) for onset, end in stretches
    )


def test_a_silence_in_which_nothing_attacks_is_no_instrumental_stretch() -> None:
    score = ensemble(
        ("Violin", held("A5")),
        ("Soprano", line(("G5", 2), (None, 2), ("G5", 4))),
        ("Alto", held("E4")),
        ("Tenor", held("C4")),
        ("Bass", held("C3")),
    )

    assert roles_of(score).instrumental_stretches == ()


def test_the_analysis_assigns_roles_by_name_only_above_four_planes() -> None:
    five = ensemble(
        ("Violin", line(("A5", 4), ("F5", 4))),
        ("Soprano", held("G5")),
        ("Alto", held("E4")),
        ("Tenor", held("D4")),
        ("Bass", held("C3")),
    )
    four = ensemble(
        ("Violin", held("A5")), ("Soprano", held("G5")), ("Alto", held("E4")), ("Bass", held("C3"))
    )

    rules = [
        analyze_texture(score, TexturalAnalysisSettings()).phrases[0].roles.planes[0].rule
        for score in (five, four)
    ]

    assert rules == [RoleRule.INSTRUMENTAL_PLANE, RoleRule.REGISTER_ORDER]


def test_planes_of_equal_register_get_the_same_roles_in_any_part_order() -> None:
    parts = (
        ("Oboe", line(("A5", 4), ("F5", 4))),
        ("Violin", line(("F5", 4), ("A5", 4))),
        ("Horn", line(("D4", 4), ("E4", 4))),
        ("Viola", line(("C4", 4), ("B3", 4))),
        ("Cello", line(("G2", 4), ("A2", 4))),
    )

    roles = [
        {
            stream.part_name: plane.role
            for plane, leaf in zip(
                texture.roles.planes, texture.configuration.leaves(), strict=True
            )
            for stream in leaf.streams
        }
        for order in (parts, (parts[1], parts[0], *parts[2:]))
        for texture in analyze_texture(ensemble(*order), TexturalAnalysisSettings()).phrases
    ]

    assert roles[0] == roles[1]


def test_voices_that_sing_before_the_soprano_enters_make_no_instrumental_stretch() -> None:
    score = ensemble(
        ("Soprano 1", line((None, 3), ("G5", 5))),
        ("Soprano 2", line((None, 3), ("E5", 5))),
        ("Alto", line(*(("B4", 1),) * 8)),
        ("Tenor", held("D4")),
        ("Bass", held("C3")),
    )

    assert roles_of(score).instrumental_stretches == ()


@pytest.mark.parametrize("order", [("Alto", "Tenor"), ("Tenor", "Alto")])
def test_two_planes_of_one_register_are_ordered_by_name_and_not_by_part(
    order: tuple[str, str],
) -> None:
    notes = {"Alto": line(("C4", 4), ("E4", 4)), "Tenor": line(("E4", 4), ("C4", 4))}
    score = ensemble(("Soprano", held("G5")), *((name, notes[name]) for name in order))

    roles = analyze_texture(score, TexturalAnalysisSettings()).phrases[0].roles

    assert [(plane.kept_streams[0].part_name, plane.role) for plane in roles.planes] == [
        ("Soprano", PlaneRole.MELODY),
        ("Alto", PlaneRole.INNER_LINE),
        ("Tenor", PlaneRole.BASS),
    ]
