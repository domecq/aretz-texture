"""The reduced score: voiced chords and the four part score written from them (spec 003)."""

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from itertools import pairwise
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from aretz_texture.core.errors import VoicingRefusal
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordQuality,
    GranularityLevel,
    HarmonicAnalysis,
    HarmonicEvent,
    LocalKey,
    PitchName,
)
from aretz_texture.core.notation import EventPitch, NotatedVoice, NoteEvent, SpelledPitch, TieType
from aretz_texture.core.roman_numerals import roman_numeral
from aretz_texture.core.score import Bar, Part, Score
from aretz_texture.core.texture import StreamReference, TimeSpan


class VoiceName(StrEnum):
    """One of the four voices of the reduction, from the highest down."""

    SOPRANO = "soprano"
    ALTO = "alto"
    TENOR = "tenor"
    BASS = "bass"


class VoicedTension(BaseModel):
    """A dissonance one voice sings inside a chord, with the resolution that follows it."""

    model_config = ConfigDict(frozen=True)

    voice: VoiceName
    pitch: SpelledPitch  # the dissonance, as voiced
    onset: Fraction  # the tension's tactus onset, inside the chord span
    resolution: SpelledPitch  # what the voice sings from resolution_onset on
    resolution_onset: Fraction  # where the dissonance ends; at most the chord's end
    tied_into: bool  # the source ties the dissonance over from the same pitch


class VoiceSource(BaseModel):
    """Where a voice of a chord comes from: a notated voice of the source and its pitch."""

    model_config = ConfigDict(frozen=True)

    voice: VoiceName
    stream: StreamReference  # the notated voice of the source it comes from
    source_pitch: SpelledPitch  # as written in the source
    octave_shift: int  # 0, or the octaves it was moved, negative downwards


class VoicedChord(BaseModel):
    """A harmonic event voiced on four voices, held for its whole span."""

    model_config = ConfigDict(frozen=True)

    span: TimeSpan
    soprano: SpelledPitch | None  # None: the voice rests during this chord
    alto: SpelledPitch | None
    tenor: SpelledPitch | None
    bass: SpelledPitch | None
    fermata: bool
    tensions: tuple[VoicedTension, ...] = ()  # by voice, then onset
    sources: tuple[VoiceSource, ...] = ()  # one per sounding voice, soprano first
    # The lowest note of the source when the bass voice sings another pitch class (ADR 0009).
    source_lowest: SpelledPitch | None = None
    omitted: tuple[PitchName, ...] = ()  # pitch names of the window that no voice sings

    def pitch_of(self, voice: VoiceName) -> SpelledPitch | None:
        """Return the chord pitch of a voice, or None when the voice rests.

        Args:
            voice: The voice asked for.

        Returns:
            The pitch the voice sings in this chord outside its tensions.
        """
        pitches = {
            VoiceName.SOPRANO: self.soprano,
            VoiceName.ALTO: self.alto,
            VoiceName.TENOR: self.tenor,
            VoiceName.BASS: self.bass,
        }
        return pitches[voice]

    @model_validator(mode="after")
    def _check_each_tension_fits_its_chord(self) -> Self:
        for tension in self.tensions:
            if self.pitch_of(tension.voice) is None:
                message = f"the {tension.voice} rests and cannot hold a tension"
                raise ValueError(message)
            if not self.span.onset <= tension.onset < tension.resolution_onset <= self.span.end:
                message = f"the tension at {tension.onset} does not lie inside the chord"
                raise ValueError(message)
            if tension.pitch == tension.resolution:
                message = f"the dissonance at {tension.onset} must differ from its resolution"
                raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_each_source_gives_its_voice(self) -> Self:
        voices = [source.voice for source in self.sources]
        if len(set(voices)) != len(voices):
            message = "a voice has at most one source"
            raise ValueError(message)
        for source in self.sources:
            pitch = self.pitch_of(source.voice)
            if pitch is None:
                message = f"the {source.voice} rests and has no source"
                raise ValueError(message)
            moved = source.source_pitch.model_copy(
                update={"octave": source.source_pitch.octave + source.octave_shift}
            )
            if pitch != moved:
                message = f"the {source.voice} is not its source pitch moved by its octave shift"
                raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_tensions_of_one_voice_are_apart(self) -> Self:
        ordered = sorted(self.tensions, key=lambda tension: (tension.voice, tension.onset))
        for previous, following in pairwise(ordered):
            if previous.voice is following.voice and following.onset < previous.resolution_onset:
                message = f"the tensions of the {previous.voice} overlap at {following.onset}"
                raise ValueError(message)
        return self


class PhraseRefusal(BaseModel):
    """A phrase that the reduction of this version cannot voice, with the reason."""

    model_config = ConfigDict(frozen=True)

    phrase_number: int
    plane_count: int
    reason: VoicingRefusal
    stretch: TimeSpan | None  # the first instrumental stretch, for that reason only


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
    part that holds the lowest plane (spec 003, decision 6). A voice sings in each chord its
    chord pitch and then each of its tensions, as the dissonance and its resolution (spec 005,
    section 3.7). Each of these segments is attacked, even when a voice keeps its pitch
    (harmonic rhythm), except a dissonance that the source ties over from the same pitch. A
    segment that crosses a bar line is split there and tied, and so is a duration that is not
    one note value (plain, dotted or double dotted), so that the file reads back as this score
    and not as a score with the pieces music21 chooses (spec 003, section 3.7).

    Args:
        reduction: The voiced chords.
        source: The score the reduction comes from.

    Returns:
        A score that `piano_layout` accepts, with unnamed parts: soprano, alto, tenor, bass.
    """
    key_signatures = source.parts[reduction.lowest_plane_part_number - 1].key_signatures
    pieces = _voice_pieces(reduction, source.bars)
    parts = tuple(
        Part(
            name=None,
            instrument_name=None,
            key_signatures=key_signatures,
            voices=(NotatedVoice(events=_tied_events(pieces[voice])),),
        )
        for voice in VoiceName
    )
    return Score(bars=source.bars, time_signatures=source.time_signatures, parts=parts)


@dataclass(frozen=True)
class _Segment:
    """A stretch of one chord over which a voice sings one pitch."""

    onset: Fraction
    end: Fraction
    pitch: SpelledPitch
    tied_into: bool  # a dissonance the source ties over from the same pitch


@dataclass(frozen=True)
class _Piece:
    """One written note: a segment, or the part of it that is one note value."""

    onset: Fraction
    duration: Fraction
    pitch: SpelledPitch
    fermata: bool
    tied_to_previous: bool


def _voice_pieces(reduction: Reduction, bars: tuple[Bar, ...]) -> dict[VoiceName, list[_Piece]]:
    pieces: dict[VoiceName, list[_Piece]] = {voice: [] for voice in VoiceName}
    for voiced in reduction.chords:
        segments = {voice: _segments(voiced, voice) for voice in VoiceName}
        held_over = _voices_tied_into_the_chord(voiced, segments, pieces)
        for voice in VoiceName:
            _add_chord(pieces[voice], segments[voice], voiced, bars, held=voice in held_over)
    return pieces


def _segments(voiced: VoicedChord, voice: VoiceName) -> list[_Segment]:
    pitch = voiced.pitch_of(voice)
    if pitch is None:
        return []
    segments: list[_Segment] = []
    cursor = voiced.span.onset
    own = sorted((t for t in voiced.tensions if t.voice is voice), key=lambda t: t.onset)
    for tension in own:
        segments.append(_Segment(cursor, tension.onset, pitch, tied_into=False))
        segments.append(
            _Segment(tension.onset, tension.resolution_onset, tension.pitch, tension.tied_into)
        )
        pitch, cursor = tension.resolution, tension.resolution_onset
    segments.append(_Segment(cursor, voiced.span.end, pitch, tied_into=False))
    return [segment for segment in segments if segment.onset < segment.end]


def _continues(previous: list[_Piece], segment: _Segment) -> bool:
    """Return whether a segment may be tied to the last piece of its voice."""
    if not segment.tied_into or not previous:
        return False
    last = previous[-1]
    return last.onset + last.duration == segment.onset and last.pitch == segment.pitch


def _voices_tied_into_the_chord(
    voiced: VoicedChord,
    segments: dict[VoiceName, list[_Segment]],
    pieces: dict[VoiceName, list[_Piece]],
) -> set[VoiceName]:
    attacking = {
        voice for voice, own in segments.items() if own and own[0].onset == voiced.span.onset
    }
    held_over = {voice for voice in attacking if _continues(pieces[voice], segments[voice][0])}
    # The chord change must stay visible and its Roman numeral needs an attacked note, so no
    # voice is tied over when none would be left to attack.
    # See ADR 0010, reading 7: a suspension is tied only where the chord change stays visible.
    return held_over if attacking - held_over else set()


def _add_chord(
    pieces: list[_Piece],
    segments: list[_Segment],
    voiced: VoicedChord,
    bars: tuple[Bar, ...],
    *,
    held: bool,
) -> None:
    for index, segment in enumerate(segments):
        at_chord_onset = segment.onset == voiced.span.onset
        tied = held if at_chord_onset else _continues(pieces, segment)
        for number, (onset, duration) in enumerate(_note_values_of(segment, bars)):
            pieces.append(
                _Piece(
                    onset=onset,
                    duration=duration,
                    pitch=segment.pitch,
                    # See ADR 0010, reading 7: the fermata stays on the attack of the chord, a
                    # dissonance included.
                    fermata=voiced.fermata and index == 0 and number == 0,
                    tied_to_previous=tied or number > 0,
                )
            )


def _note_values_of(segment: _Segment, bars: tuple[Bar, ...]) -> list[tuple[Fraction, Fraction]]:
    """Return the onsets and durations of the notes that write a segment."""
    cut_points = [bar.onset for bar in bars if segment.onset < bar.onset < segment.end]
    edges = [segment.onset, *cut_points, segment.end]
    values: list[tuple[Fraction, Fraction]] = []
    for onset, end in pairwise(edges):
        cursor = onset
        for duration in _note_value_durations(end - onset):
            values.append((cursor, duration))
            cursor += duration
    return values


def _tied_events(pieces: list[_Piece]) -> tuple[NoteEvent, ...]:
    # The piece after the last one ties nothing back.
    tied_to_next = [*(piece.tied_to_previous for piece in pieces), False][1:]
    return tuple(
        NoteEvent(
            onset=piece.onset,
            duration=piece.duration,
            pitches=(
                EventPitch(pitch=piece.pitch, tie=_tie_of(piece.tied_to_previous, continues)),
            ),
            fermata=piece.fermata,
        )
        for piece, continues in zip(pieces, tied_to_next, strict=False)
    )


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


def _tie_of(from_previous: bool, to_next: bool) -> TieType | None:
    if from_previous:
        return TieType.CONTINUE if to_next else TieType.STOP
    return TieType.START if to_next else None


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


class RomanNumeralMark(BaseModel):
    """A Roman numeral to write below the bass at an onset."""

    model_config = ConfigDict(frozen=True)

    onset: Fraction
    text: str  # "V65", with the key label before the first chord of a phrase: "f#: i"


class ChordNameSelection(StrEnum):
    """Which chord names the user wants on the score."""

    SYMBOLS = "symbols"
    ROMAN = "roman"
    BOTH = "both"
    NONE = "none"


UNIDENTIFIED_ROMAN_TEXT = "?"


def chord_name_marks(
    analysis: HarmonicAnalysis, level: GranularityLevel, selection: ChordNameSelection
) -> tuple[ChordSymbolMark | RomanNumeralMark, ...]:
    """Return the chord names to write for the events of a level, as the user selected.

    Roman numerals are named in the key of their phrase. The key label goes before the first
    numeral of the first phrase and of every phrase whose key differs from the previous one;
    an unidentified sonority is written `?` (spec 003, section 3.8).

    Args:
        analysis: The harmonic analysis.
        level: The granularity level of the events to name, 1 or 2.
        selection: Which kinds of name to give.

    Returns:
        The chord symbols, then the Roman numerals, each kind in the order of the events.

    Raises:
        ValueError: The level is 3 or 4, which are not computed.
    """
    symbols = (
        chord_symbol_marks(analysis.cut(level))
        if selection in {ChordNameSelection.SYMBOLS, ChordNameSelection.BOTH}
        else ()
    )
    numerals = (
        _roman_numeral_marks(analysis, level)
        if selection in {ChordNameSelection.ROMAN, ChordNameSelection.BOTH}
        else ()
    )
    return (*symbols, *numerals)


def _roman_numeral_marks(
    analysis: HarmonicAnalysis, level: GranularityLevel
) -> tuple[RomanNumeralMark, ...]:
    marks: list[RomanNumeralMark] = []
    previous_key: LocalKey | None = None
    for phrase_harmony in analysis.phrases:
        events = HarmonicAnalysis(phrases=(phrase_harmony,)).cut(level)
        if not events:
            continue
        texts = [_roman_text(event, phrase_harmony.key) for event in events]
        if phrase_harmony.key != previous_key:
            texts[0] = f"{phrase_harmony.key.label()} {texts[0]}"
        previous_key = phrase_harmony.key
        marks += [
            RomanNumeralMark(onset=event.span.onset, text=text)
            for event, text in zip(events, texts, strict=True)
        ]
    return tuple(marks)


def _roman_text(event: HarmonicEvent, key: LocalKey) -> str:
    if isinstance(event.reading, ChordIdentity):
        return roman_numeral(event.reading, key).figure
    return UNIDENTIFIED_ROMAN_TEXT
