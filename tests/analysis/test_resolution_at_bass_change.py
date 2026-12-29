"""Spec 005, section 3.3: a resolution at a change of the lowest note leaves the harmony."""

import pytest
from tests.analysis.tension_scores import (
    BEAT,
    RESOLVED,
    classification,
    colors_of,
    tied,
    tones_of,
    voices,
)
from tests.core_builders import event

from aretz_texture.core.harmony import ColorRule, NonChordToneKind
from aretz_texture.core.score import Score

SUSPENSION = NonChordToneKind.SUSPENSION


def seventh_falling_with_the_bass(
    bass_after: str | None = None, tenor_after: tuple[str, ...] = ("C#4",)
) -> Score:
    """Return BWV 66.6, bar 7, beat 1: F#4 over B2, D4 and G#4, falling to E#4 as C# arrives.

    The bass moves to C#3 on the eighth at which the alto resolves, inside the beat. It holds
    that C#3, or goes on to `bass_after` on the next beat. The tenor sings `tenor_after` from
    the same eighth: its C#4 doubles the new bass; a second pitch starts on the next beat.
    """
    arriving = [event(RESOLVED, 8 - RESOLVED, "C#3")]
    if bass_after is not None:
        arriving = [event(RESOLVED, RESOLVED - BEAT, "C#3"), event(BEAT + 1, 3, bass_after)]
    tenor = [event(RESOLVED, 8 - RESOLVED, tenor_after[0])]
    if len(tenor_after) > 1:
        tenor = [
            event(RESOLVED, RESOLVED - BEAT, tenor_after[0]),
            event(BEAT + 1, 3, tenor_after[1]),
        ]
    return voices(
        [event(0, 4, "A4"), event(4, 4, "G#4")],
        [*tied("F#4", 3, RESOLVED), event(RESOLVED, RESOLVED - BEAT, "E#4"), event(5, 3, "F#4")],
        [event(0, 4, "C#4"), event(4, RESOLVED - BEAT, "D4"), *tenor],
        [event(0, 4, "F#3"), event(4, RESOLVED - BEAT, "B2"), *arriving],
    )


def test_a_seventh_resolving_as_the_bass_moves_inside_the_beat_is_color() -> None:
    result = classification(seventh_falling_with_the_bass())

    assert colors_of(result) == [("F#4", ColorRule.CHORD_MEMBER, BEAT)]
    assert "F#4" not in [pitch for pitch, _, _ in tones_of(result)]


@pytest.mark.parametrize(
    "bass_after", ["D3", "B2", "C#3"], ids=["passing", "neighbor", "anticipation"]
)
def test_an_ornamental_bass_with_no_doubling_keeps_the_harmony(bass_after: str) -> None:
    result = classification(seventh_falling_with_the_bass(bass_after, tenor_after=("G#3",)))

    assert ("F#4", SUSPENSION, BEAT) in tones_of(result)
    assert colors_of(result) == []


@pytest.mark.parametrize(
    "bass_after", ["D3", "B2", "C#3"], ids=["passing", "neighbor", "anticipation"]
)
def test_an_ornamental_bass_doubled_by_a_chord_tone_changes_the_harmony(bass_after: str) -> None:
    result = classification(seventh_falling_with_the_bass(bass_after))

    assert colors_of(result) == [("F#4", ColorRule.CHORD_MEMBER, BEAT)]


def test_a_doubling_that_is_itself_an_ornament_does_not_change_the_harmony() -> None:
    result = classification(seventh_falling_with_the_bass("D3", tenor_after=("C#4", "B3")))

    assert ("F#4", SUSPENSION, BEAT) in tones_of(result)
    assert colors_of(result) == []


def test_the_resolution_of_that_color_tone_is_no_neighbor_tone() -> None:
    result = classification(seventh_falling_with_the_bass())

    assert "E#4" not in [pitch for pitch, _, _ in tones_of(result)]


def test_a_dissonance_over_no_chord_stays_a_suspension_when_the_bass_moves() -> None:
    score = voices(
        [*tied("C4", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "B3")],
        [event(0, 4, "E4"), event(4, 4, "D4")],
        [event(0, 4, "C3"), event(4, RESOLVED - BEAT, "G2"), event(RESOLVED, 8 - RESOLVED, "E3")],
    )

    assert tones_of(classification(score)) == [("C4", SUSPENSION, BEAT)]


def test_a_bass_that_only_changes_octave_at_the_resolution_keeps_the_harmony() -> None:
    score = voices(
        [*tied("C4", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "B3")],
        [event(0, 4, "E4"), event(4, 4, "F4")],
        [event(0, 4, "G4"), event(4, 4, "A4")],
        [event(0, 4, "C3"), event(4, RESOLVED - BEAT, "D3"), event(RESOLVED, 8 - RESOLVED, "D2")],
    )

    result = classification(score)

    assert (tones_of(result), colors_of(result)) == ([("C4", SUSPENSION, BEAT)], [])


def test_a_bass_suspension_is_not_judged_by_a_voice_above_it() -> None:
    score = voices(
        [event(0, 8, "B4")],
        [event(0, 4, "F#4"), event(4, RESOLVED - BEAT, "G#4"), event(RESOLVED, 8 - RESOLVED, "A4")],
        [event(0, 4, "B3"), event(4, RESOLVED - BEAT, "E4"), event(RESOLVED, 8 - RESOLVED, "A3")],
        [*tied("D3", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "C#3")],
    )

    result = classification(score)

    assert (tones_of(result), colors_of(result)) == ([("D3", SUSPENSION, BEAT)], [])


def test_a_bass_that_returns_from_its_neighbor_as_the_note_resolves_keeps_the_harmony() -> None:
    score = voices(
        [*tied("C4", 3, BEAT + 1), event(BEAT + 1, 3, "B3")],
        [event(0, 4, "E4"), event(4, 4, "F4")],
        [event(0, 4, "G4"), event(4, 4, "A4")],
        [
            event(0, 4, "C3"),
            event(4, RESOLVED - BEAT, "D3"),
            event(RESOLVED, RESOLVED - BEAT, "C3"),
            event(BEAT + 1, 3, "D3"),
        ],
    )

    result = classification(score)

    assert ("C4", SUSPENSION, BEAT) in tones_of(result)
    assert colors_of(result) == []
