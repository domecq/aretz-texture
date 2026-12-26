"""Plane roles of the core: criteria 1 and 2 of spec 004."""

from fractions import Fraction

import pytest
from pydantic import ValidationError
from tests.texture_builders import (
    four_lines,
    leaf_of,
    line_features,
    stream,
)

from aretz_texture.core.texture import (
    Phrase,
    PhraseClosing,
    PhraseRoles,
    PhraseTexture,
    PlaneAssignment,
    PlaneRole,
    RoleRule,
    TimeSpan,
    register_roles,
)

SPAN = TimeSpan(onset=Fraction(0), end=Fraction(8))
PHRASE = Phrase(
    number=1, span=SPAN, first_bar_number=1, last_bar_number=2, closing=PhraseClosing.FERMATA
)


def texture_with(*assignments: PlaneAssignment, **fields: object) -> PhraseTexture:
    """Return a four line phrase whose roles are the given assignments."""
    roles = PhraseRoles.model_validate({"planes": assignments, **fields})
    return PhraseTexture(phrase=PHRASE, configuration=four_lines(), roles=roles)


def assignments_of_four_lines() -> list[PlaneAssignment]:
    return list(register_roles(four_lines()).planes)


def with_changes(number: int, **changes: object) -> list[PlaneAssignment]:
    planes = assignments_of_four_lines()
    planes[number - 1] = planes[number - 1].model_copy(update=changes)
    return planes


def test_register_roles_give_melody_inner_lines_and_bass_in_register_order() -> None:
    roles = register_roles(four_lines())

    assert [plane.role for plane in roles.planes] == [
        PlaneRole.MELODY,
        PlaneRole.INNER_LINE,
        PlaneRole.INNER_LINE,
        PlaneRole.BASS,
    ]
    assert {plane.rule for plane in roles.planes} == {RoleRule.REGISTER_ORDER}


def test_register_roles_keep_every_stream_and_have_no_melody_stream() -> None:
    configuration = four_lines()

    roles = register_roles(configuration)

    assert [plane.kept_streams for plane in roles.planes] == [
        leaf.streams for leaf in configuration.leaves()
    ]
    assert roles.melody_stream is None
    assert roles.instrumental_stretches == ()


def test_register_roles_of_one_plane_are_a_melody() -> None:
    roles = register_roles(leaf_of(line_features(), stream(1)))

    assert [plane.role for plane in roles.planes] == [PlaneRole.MELODY]


def test_plane_roles_are_immutable() -> None:
    roles = register_roles(four_lines())

    with pytest.raises(ValidationError):
        roles.planes[0].role = PlaneRole.BASS


@pytest.mark.parametrize(
    "assignments",
    [
        pytest.param(assignments_of_four_lines()[:3], id="missing"),
        pytest.param(
            [*assignments_of_four_lines()[:3], assignments_of_four_lines()[2]], id="repeated"
        ),
        pytest.param(with_changes(2, role=PlaneRole.MELODY), id="two melodies"),
        pytest.param(with_changes(2, role=PlaneRole.BASS), id="two basses"),
        pytest.param(with_changes(2, kept_streams=(stream(4, 1, "Bass"),)), id="kept outside"),
        pytest.param(
            with_changes(2, percussion_streams=(stream(2, 1, "Alto"),)), id="kept percussion"
        ),
        pytest.param(with_changes(2, doubled_plane_number=1), id="doubled without doubling"),
        pytest.param(with_changes(2, role=PlaneRole.DOUBLING), id="doubling without plane"),
        pytest.param(
            with_changes(2, role=PlaneRole.DOUBLING, doubled_plane_number=2),
            id="doubles itself",
        ),
    ],
)
def test_a_phrase_texture_rejects_wrong_assignments(
    assignments: list[PlaneAssignment],
) -> None:
    with pytest.raises(ValidationError):
        texture_with(*assignments)


def test_a_melody_stream_outside_the_melody_plane_is_rejected() -> None:
    with pytest.raises(ValidationError):
        texture_with(*assignments_of_four_lines(), melody_stream=stream(2, 1, "Alto"))


def test_an_instrumental_stretch_outside_the_phrase_is_rejected() -> None:
    outside = TimeSpan(onset=Fraction(6), end=Fraction(10))

    with pytest.raises(ValidationError):
        texture_with(*assignments_of_four_lines(), instrumental_stretches=(outside,))
