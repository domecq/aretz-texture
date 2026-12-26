"""Models of the supporting note rule and of percussion: criteria 1 and 10 of spec 004."""

from fractions import Fraction

import pytest
from pydantic import ValidationError
from tests.core_builders import harmonic_window, spelled_pitch
from tests.texture_builders import stream

from aretz_texture.core.harmony import (
    NonChordTone,
    NonChordToneKind,
    PercussionNote,
    SoundingNote,
)

NOTE = SoundingNote(stream=stream(1), pitch=spelled_pitch("G4"), onset=Fraction(1), end=Fraction(3))


def ornament(from_onset: int, until: int | None) -> NonChordTone:
    return NonChordTone(
        note=NOTE,
        kind=NonChordToneKind.SUPPORTING_ORNAMENT,
        from_onset=Fraction(from_onset),
        until=None if until is None else Fraction(until),
        resolution=None,
    )


def test_a_supporting_ornament_covers_a_stretch_of_its_note() -> None:
    assert (ornament(2, 3).from_onset, ornament(2, 3).until) == (2, 3)


@pytest.mark.parametrize(("from_onset", "until"), [(1, None), (0, 2), (2, 4), (2, 2)])
def test_a_supporting_ornament_needs_an_end_and_lies_inside_its_note(
    from_onset: int, until: int | None
) -> None:
    with pytest.raises(ValidationError):
        ornament(from_onset, until)


def test_only_a_supporting_ornament_has_an_end() -> None:
    with pytest.raises(ValidationError):
        NonChordTone(
            note=NOTE,
            kind=NonChordToneKind.PASSING,
            from_onset=Fraction(1),
            until=Fraction(3),
            resolution=None,
        )


def test_percussion_notes_are_immutable() -> None:
    note = PercussionNote(note=NOTE, reinforces=True)

    with pytest.raises(ValidationError):
        note.reinforces = False


def test_a_window_has_no_percussion_notes_by_default() -> None:
    assert harmonic_window(("C4",)).percussion_notes == ()
