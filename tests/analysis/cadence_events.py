"""Level 1 events and notes built from chords, for the tests of the cadential keys."""

from collections.abc import Sequence
from fractions import Fraction

from tests.core_builders import harmonic_window, spelled_pitch

from aretz_texture.analysis.chords import identify_chord
from aretz_texture.core.harmony import GranularityLevel, HarmonicEvent, SoundingNote
from aretz_texture.core.texture import StreamReference

STREAM = StreamReference(part_number=1, voice_number=1, part_name=None)


def note(pitch: str, onset: Fraction | int, end: Fraction | int) -> SoundingNote:
    """Return a sounding note."""
    return SoundingNote(
        stream=STREAM, pitch=spelled_pitch(pitch), onset=Fraction(onset), end=Fraction(end)
    )


def chord_events(
    *chords: Sequence[str],
) -> tuple[tuple[HarmonicEvent, ...], tuple[SoundingNote, ...]]:
    """Return a quarter per chord, pitches highest first: its events and its notes."""
    events: list[HarmonicEvent] = []
    notes: list[SoundingNote] = []
    for onset, pitches in enumerate(chords):
        window = harmonic_window(tuple(pitches), onset, onset + 1)
        events.append(
            HarmonicEvent(
                level=GranularityLevel.SURFACE,
                span=window.span,
                reading=identify_chord(window),
                windows=(window,),
                children=(),
            )
        )
        notes += [note(pitch, onset, onset + 1) for pitch in pitches]
    return tuple(events), tuple(notes)
