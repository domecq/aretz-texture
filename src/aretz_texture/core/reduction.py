"""The reduced score: voiced chords and the four part score written from them (spec 003)."""

from fractions import Fraction
from itertools import pairwise
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from aretz_texture.core.harmony import ChordIdentity, ChordQuality, HarmonicEvent, PitchName
from aretz_texture.core.notation import EventPitch, NotatedVoice, NoteEvent, SpelledPitch, TieType
from aretz_texture.core.score import Bar, Part, Score
from aretz_texture.core.texture import TimeSpan


class VoicedChord(BaseModel):
    """A harmonic event voiced on four voices, held for its whole span."""

    model_config = ConfigDict(frozen=True)

    span: TimeSpan
    soprano: SpelledPitch | None  # None: the voice rests during this chord
    alto: SpelledPitch | None
    tenor: SpelledPitch | None
    bass: SpelledPitch | None
    fermata: bool


class Reduction(BaseModel):
    """The chords of a reduction, in order, with where its key signatures come from."""

    model_config = ConfigDict(frozen=True)

    chords: tuple[VoicedChord, ...]  # in order, never overlapping
    # The part of the source that holds the lowest plane, whose key signatures the reduced
    # score takes (spec 003, decision 6).
    lowest_plane_part_number: int

    @model_validator(mode="after")
    def _check_chords_are_ordered_and_apart(self) -> Self:
        if not self.chords:
            message = "a reduction needs at least one chord"
            raise ValueError(message)
        for previous, following in pairwise(self.chords):
            if following.span.onset < previous.span.end:
                message = f"the chords at {previous.span.onset} and {following.span.onset} overlap"
                raise ValueError(message)
        return self


VOICE_NAMES = ("soprano", "alto", "tenor", "bass")

# Quarter lengths of the note values a reduction writes in one piece, longest first: from a
# double whole note down to a sixty fourth, each plain, dotted or double dotted.
NOTE_VALUES = tuple(
    sorted(
        {
            Fraction(multiple) * Fraction(2) ** power
            for multiple in (1, 3, 7)
            for power in range(-4, 4)
        },
        reverse=True,
    )
)


def reduction_score(reduction: Reduction, source: Score) -> Score:
    """Write a reduction as a score of four parts, one notated voice each.

    The bars and time signatures are those of the source and the key signatures those of the
    part that holds the lowest plane (spec 003, decision 6). Every chord is attacked in every
    sounding voice, even when a voice keeps its pitch (harmonic rhythm), and a chord that
    crosses a bar line is split there and tied, and so is a duration that is not one note value
    (plain, dotted or double dotted), so that the file reads back as this score and not as a
    score with the pieces music21 chooses (spec 003, section 3.7).

    Args:
        reduction: The voiced chords.
        source: The score the reduction comes from.

    Returns:
        A score that `piano_layout` accepts, with unnamed parts: soprano, alto, tenor, bass.
    """
    key_signatures = source.parts[reduction.lowest_plane_part_number - 1].key_signatures
    parts = tuple(
        Part(
            name=None,
            instrument_name=None,
            key_signatures=key_signatures,
            voices=(NotatedVoice(events=_voice_events(reduction, voice_name, source.bars)),),
        )
        for voice_name in VOICE_NAMES
    )
    return Score(bars=source.bars, time_signatures=source.time_signatures, parts=parts)


def _voice_events(
    reduction: Reduction, voice_name: str, bars: tuple[Bar, ...]
) -> tuple[NoteEvent, ...]:
    events: list[NoteEvent] = []
    for voiced in reduction.chords:
        pitch: SpelledPitch | None = getattr(voiced, voice_name)
        if pitch is not None:
            events += _tied_pieces(voiced, pitch, bars)
    return tuple(events)


def _tied_pieces(
    voiced: VoicedChord, pitch: SpelledPitch, bars: tuple[Bar, ...]
) -> list[NoteEvent]:
    cut_points = [bar.onset for bar in bars if voiced.span.onset < bar.onset < voiced.span.end]
    edges = [voiced.span.onset, *cut_points, voiced.span.end]
    pieces: list[tuple[Fraction, Fraction]] = []
    for onset, end in pairwise(edges):
        cursor = onset
        for duration in _note_value_durations(end - onset):
            pieces.append((cursor, duration))
            cursor += duration
    last = len(pieces) - 1
    return [
        NoteEvent(
            onset=onset,
            duration=duration,
            pitches=(EventPitch(pitch=pitch, tie=_tie_of_piece(index, last)),),
            # The fermata stays on the attack; a tied continuation does not repeat it.
            fermata=voiced.fermata and index == 0,
        )
        for index, (onset, duration) in enumerate(pieces)
    ]


def _note_value_durations(duration: Fraction) -> list[Fraction]:
    """Split a duration into the longest writable note values, largest first.

    A writable value is a power of two quarter lengths, plain, dotted or double dotted. A
    duration that is not dyadic (a tuplet) is kept whole, since no such split exists.
    """
    if duration.denominator & (duration.denominator - 1):
        return [duration]
    values: list[Fraction] = []
    remaining = duration
    while remaining > 0:
        value = next((v for v in NOTE_VALUES if v <= remaining), remaining)
        values.append(value)
        remaining -= value
    return values


def _tie_of_piece(index: int, last: int) -> TieType | None:
    if last == 0:
        return None
    if index == 0:
        return TieType.START
    return TieType.STOP if index == last else TieType.CONTINUE


class ChordSymbolMark(BaseModel):
    """A chord symbol to write above the upper staff at an onset."""

    model_config = ConfigDict(frozen=True)

    onset: Fraction
    root: PitchName
    quality: ChordQuality
    bass: PitchName


def chord_symbol_marks(events: tuple[HarmonicEvent, ...]) -> tuple[ChordSymbolMark, ...]:
    """Return the chord symbols of the identified events, each at the onset of its event.

    Args:
        events: Harmonic events in order.

    Returns:
        One mark per event read as a chord; an unidentified sonority gets none.
    """
    return tuple(
        ChordSymbolMark(
            onset=event.span.onset,
            root=event.reading.root,
            quality=event.reading.quality,
            bass=event.reading.bass,
        )
        for event in events
        if isinstance(event.reading, ChordIdentity)
    )
