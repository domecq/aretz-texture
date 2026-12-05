"""Criterion 20, core side: which events get a chord symbol."""

from fractions import Fraction

from tests.core_builders import harmonic_window

from aretz_texture.analysis.chords import identify_chord
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordQuality,
    GranularityLevel,
    HarmonicEvent,
    PitchName,
    UnidentifiedSonority,
)
from aretz_texture.core.reduction import ChordSymbolMark, chord_symbol_marks


def event_of(onset: int, end: int, *pitches: str) -> HarmonicEvent:
    window = harmonic_window(pitches, onset, end)
    return HarmonicEvent(
        level=GranularityLevel.SURFACE,
        span=window.span,
        reading=identify_chord(window),
        windows=(window,),
        children=(),
    )


def test_an_identified_event_gives_a_mark_at_its_onset_with_root_quality_and_bass() -> None:
    events = (event_of(2, 3, "G4", "F4", "D4", "B3"),)

    marks = chord_symbol_marks(events)

    assert marks == (
        ChordSymbolMark(
            onset=Fraction(2),
            root=PitchName(step="G", alter=0),
            quality=ChordQuality.DOMINANT_SEVENTH,
            bass=PitchName(step="B", alter=0),
        ),
    )


def test_an_unidentified_sonority_gives_no_mark() -> None:
    events = (event_of(0, 1, "A4", "G4"), event_of(1, 2, "E4", "C4", "G3"))

    marks = chord_symbol_marks(events)

    assert [mark.onset for mark in marks] == [1]
    assert isinstance(events[0].reading, UnidentifiedSonority)
    assert isinstance(events[1].reading, ChordIdentity)


def test_marks_follow_the_order_of_the_events() -> None:
    events = (event_of(0, 1, "E4", "C4", "G3"), event_of(1, 2, "F4", "C4", "A3"))

    assert [mark.onset for mark in chord_symbol_marks(events)] == [0, 1]
