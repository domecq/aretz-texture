"""Spec 005, section 3.3: a supporting note doubling a kept note takes its reading."""

from tests.analysis.harmony_scores import EIGHTH
from tests.analysis.tension_scores import (
    BEAT,
    RESOLVED,
    classification,
    colors_of,
    held,
    tones_of,
    voices,
)
from tests.core_builders import event

from aretz_texture.core.harmony import DissonanceClassification, NonChordToneKind
from aretz_texture.core.notation import NoteEvent

# The first three voices are kept; the fourth is an instrument's.
KEPT = frozenset({(1, 1), (2, 1), (3, 1)})


def falling(octave: int) -> list[NoteEvent]:
    """Return an A repeated on beat 2.1 that falls to G after an eighth."""
    return [
        event(3, 1, f"A{octave}"),
        event(BEAT, EIGHTH, f"A{octave}"),
        event(RESOLVED, 8 - RESOLVED, f"G{octave}"),
    ]


# The bass moves from C to E on beat 2.1, so the A becomes a fourth above the lowest note.
BASS = [event(0, BEAT, "C3"), event(BEAT, BEAT, "E2")]


def with_flute(tenor: list[NoteEvent]) -> DissonanceClassification:
    """Classify a tenor, a held C and a moving bass with a flute falling from A to G."""
    return classification(voices(tenor, *held("C4"), BASS, falling(4)), tension_streams=KEPT)


def test_a_doubling_of_a_kept_chord_tone_is_no_suspension() -> None:
    # A over C and E is the root of a chord, so the tenor's A is a chord tone.
    assert tones_of(with_flute(falling(3))) == []


def test_an_instrument_that_doubles_no_kept_note_keeps_its_suspension() -> None:
    result = with_flute([event(3, 1, "A3"), event(BEAT, BEAT, "G3")])

    assert tones_of(result) == [("A4", NonChordToneKind.SUSPENSION, BEAT)]


def test_the_harmony_hears_a_following_doubling_as_written() -> None:
    # The soprano's F makes Fmaj7 with the A, C and E sounding under it, so it is a chord member;
    # it would be an appoggiatura if the flute's A were read as its resolution, G.
    soprano = [event(BEAT, EIGHTH, "F5"), event(RESOLVED, 8 - RESOLVED, "E5")]
    score = voices(falling(3), *held("C4"), BASS, falling(4), soprano)

    result = classification(score, tension_streams=KEPT | {(5, 1)})

    assert tones_of(result) == []


def test_a_doubling_of_a_kept_passing_tone_is_heard_as_its_resolution() -> None:
    # The tenor's A passes across beat 2.1, so it is no chord tone there and the flute keeps its
    # suspension: the harmony reads it as G, against which the soprano's F is an appoggiatura.
    quarter_of_a_beat = EIGHTH / 2
    tenor = [
        event(0, 3, "C4"),
        event(3, 1 - quarter_of_a_beat, "G3"),
        event(BEAT - quarter_of_a_beat, EIGHTH, "A3"),
        event(BEAT + quarter_of_a_beat, 8 - BEAT - quarter_of_a_beat, "B3"),
    ]
    flute = [event(0, BEAT + EIGHTH, "A4"), event(RESOLVED, 8 - RESOLVED, "G4")]
    soprano = [event(BEAT, EIGHTH, "F5"), event(RESOLVED, 8 - RESOLVED, "E5")]
    score = voices(tenor, *held("C4"), BASS, flute, soprano)

    result = classification(score, tension_streams=KEPT | {(5, 1)})

    assert tones_of(result) == [
        ("A3", NonChordToneKind.PASSING, BEAT - quarter_of_a_beat),
        ("A4", NonChordToneKind.SUSPENSION, BEAT),
        ("F5", NonChordToneKind.APPOGGIATURA, BEAT),
    ]


def resolving_over_a_bass_that_stops(*doubling: list[NoteEvent]) -> DissonanceClassification:
    """Classify an F falling to E as the bass and an instrument's B stop, inside beat 2.1.

    The alto is kept, with the bass; the B and any doubling are instruments'.
    """
    alto = [
        event(BEAT, EIGHTH, "F4"),
        event(RESOLVED, EIGHTH, "E4"),
        event(BEAT + 1, 3, "D4"),
    ]
    bass = [event(0, RESOLVED, "G3")]
    violin = [event(BEAT, EIGHTH, "B2")]
    score = voices(alto, bass, violin, *doubling)
    return classification(score, tension_streams=frozenset({(1, 1), (2, 1)}))


def test_a_doubling_of_a_resolving_note_does_not_hold_the_harmony() -> None:
    # Alto and flute pass on to D, so the flute's E as the lowest note would be an ornament.
    flute = [
        event(BEAT, EIGHTH, "F5"),
        event(RESOLVED, EIGHTH, "E5"),
        event(BEAT + 1, 3, "D5"),
    ]

    doubled = resolving_over_a_bass_that_stops(flute)

    assert colors_of(doubled) == colors_of(resolving_over_a_bass_that_stops())
    assert [pitch for pitch, _, _ in tones_of(doubled)] == []
