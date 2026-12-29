"""Spec 005, section 3.3: a resolution at a change of the lowest note leaves the harmony."""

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


def seventh_falling_with_the_bass() -> Score:
    """Return BWV 66.6, bar 7, beat 1: F#4 over B2, D4 and G#4, falling to E#4 as C# arrives.

    The bass moves to C#3 on the eighth at which the alto resolves, inside the beat.
    """
    return voices(
        [event(0, 4, "A4"), event(4, 4, "G#4")],
        [*tied("F#4", 3, RESOLVED), event(RESOLVED, RESOLVED - BEAT, "E#4"), event(5, 3, "F#4")],
        [event(0, 4, "C#4"), event(4, RESOLVED - BEAT, "D4"), event(RESOLVED, 8 - RESOLVED, "C#4")],
        [event(0, 4, "F#3"), event(4, RESOLVED - BEAT, "B2"), event(RESOLVED, 8 - RESOLVED, "C#3")],
    )


def test_a_seventh_resolving_as_the_bass_moves_inside_the_beat_is_color() -> None:
    result = classification(seventh_falling_with_the_bass())

    assert colors_of(result) == [("F#4", ColorRule.CHORD_MEMBER, BEAT)]
    assert "F#4" not in [pitch for pitch, _, _ in tones_of(result)]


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
