"""Harmony: sounding notes, non chord tones and harmonic windows (spec 003, ADR 0007)."""

from enum import IntEnum, StrEnum
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from aretz_texture.core.notation import (
    SEMITONES_PER_OCTAVE,
    STEP_NAMES,
    SpelledPitch,
    StepName,
)
from aretz_texture.core.texture import Phrase, StreamReference, TimeSpan


class PitchName(BaseModel):
    """The step and alter of a pitch without its octave, such as F sharp."""

    model_config = ConfigDict(frozen=True)

    step: StepName
    alter: Annotated[int, Field(ge=-2, le=2)]  # as in SpelledPitch

    def text(self) -> str:
        """Return the name with ASCII accidentals: "F#", "Bb", "C", "F##"."""
        accidentals = "#" * self.alter if self.alter > 0 else "b" * -self.alter
        return f"{self.step}{accidentals}"


class SoundingNote(BaseModel):
    """One pitch of a notated voice from its attack to the end of its tie chain."""

    model_config = ConfigDict(frozen=True)

    stream: StreamReference  # the notated voice it sounds in
    pitch: SpelledPitch
    onset: Fraction  # attack of the first event of its tie chain, clipped to the phrase
    end: Fraction  # end of the last event of the chain, clipped to the phrase
    fermata: bool = False  # the last event of its tie chain carries a fermata, unclipped

    @model_validator(mode="after")
    def _check_end_is_after_onset(self) -> Self:
        if self.onset >= self.end:
            message = f"a sounding note must end after its onset, got {self.onset} to {self.end}"
            raise ValueError(message)
        return self


class NonChordToneKind(StrEnum):
    """The kinds of non chord tone this version recognizes (ADR 0007, readings 5 and 6)."""

    PASSING = "passing"
    NEIGHBOR = "neighbor"
    SUSPENSION = "suspension"
    ANTICIPATION = "anticipation"
    SUPPORTING_ORNAMENT = "supporting_ornament"  # spec 004, ADR 0009
    APPOGGIATURA = "appoggiatura"  # accented, unprepared, resolving by step (ADR 0010)


# The kinds whose dissonance the reduction shows: they resolve inside their harmony.
TENSION_KINDS = frozenset({NonChordToneKind.SUSPENSION, NonChordToneKind.APPOGGIATURA})


class NonChordTone(BaseModel):
    """A sounding note, or the part of it from a tactus onset, that the harmony does not count."""

    model_config = ConfigDict(frozen=True)

    note: SoundingNote
    kind: NonChordToneKind
    # Where it stops being a chord tone: the tactus onset for a tension, the onset of the
    # note for the other kinds.
    from_onset: Fraction
    resolution: SpelledPitch | None  # only for the tension kinds: the pitch it resolves to
    # Only for a supporting ornament, which is judged tactus by tactus: where the stretch
    # that does not count ends. The other kinds last to the end of the note.
    until: Fraction | None = None

    @model_validator(mode="after")
    def _check_resolution_belongs_to_tensions(self) -> Self:
        if (self.kind in TENSION_KINDS) != (self.resolution is not None):
            message = "a resolution is given exactly for a suspension or an appoggiatura"
            raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_until_belongs_to_supporting_ornaments(self) -> Self:
        if (self.kind is NonChordToneKind.SUPPORTING_ORNAMENT) != (self.until is not None):
            message = "an end is given exactly for a supporting ornament"
            raise ValueError(message)
        stretch_is_inside = (
            self.until is None or self.note.onset <= self.from_onset < self.until <= self.note.end
        )
        if not stretch_is_inside:
            message = "a supporting ornament must be a stretch of its note"
            raise ValueError(message)
        return self


class ColorRule(StrEnum):
    """Why a dissonance is heard as color, a chord member, and not as tension (ADR 0010)."""

    CHORD_MEMBER = "chord_member"  # resolves only when the harmony changes, in a seventh chord
    SUSTAINED_PITCH_CLASS = "sustained_pitch_class"  # its pitch class sounds on in another stream


class ColorTone(BaseModel):
    """A note that a rule of spec 005 kept as a chord tone although it could be removed."""

    model_config = ConfigDict(frozen=True)

    note: SoundingNote
    rule: ColorRule
    onset: Fraction  # the tactus onset at which the rule judged it


class DissonanceClassification(BaseModel):
    """What the dissonance rules say about the notes of a phrase (spec 005, section 3)."""

    model_config = ConfigDict(frozen=True)

    non_chord_tones: tuple[NonChordTone, ...]  # by from_onset, then onset, then highest first
    color_tones: tuple[ColorTone, ...]  # by onset, then highest first


class PlaneTension(BaseModel):
    """A tension with the plane that sounds it; its resolution starts where its note ends."""

    model_config = ConfigDict(frozen=True)

    plane_number: int  # the plane holding the tension's stream
    tone: NonChordTone  # of a kind in TENSION_KINDS


class PlaneNote(BaseModel):
    """The structural note of one plane in a harmonic window."""

    model_config = ConfigDict(frozen=True)

    plane_number: int  # 1 is the highest plane of the phrase (spec 002, section 3.7)
    pitch: SpelledPitch
    stream: StreamReference  # the notated voice it comes from


class PercussionNote(BaseModel):
    """A percussion note attacked in a window, which never counts for its harmony (ADR 0009)."""

    model_config = ConfigDict(frozen=True)

    note: SoundingNote
    reinforces: bool  # its pitch class is among the window's chord tones; else an accent


class HarmonicWindow(BaseModel):
    """A span over which a single harmony is considered to hold, within one phrase."""

    model_config = ConfigDict(frozen=True)

    span: TimeSpan
    phrase_number: int
    plane_count: int  # planes of the phrase in the textural tree
    chord_tones: tuple[SpelledPitch, ...]  # highest first, doublings kept
    plane_notes: tuple[PlaneNote, ...]  # one per plane sounding in the window, by plane number
    non_chord_tones: tuple[NonChordTone, ...]  # those whose from_onset lies in the window
    fermata: bool  # last window of a phrase that closes at a fermata
    percussion_notes: tuple[PercussionNote, ...] = ()  # attacked in the window, by onset
    tensions: tuple[PlaneTension, ...] = ()  # the tensions among non_chord_tones, by from_onset
    color_tones: tuple[ColorTone, ...] = ()  # judged at an onset inside the window

    @model_validator(mode="after")
    def _check_chord_tones_are_ordered(self) -> Self:
        if not self.chord_tones:
            message = "a window needs at least one chord tone"
            raise ValueError(message)
        keys = [pitch.highest_first_key() for pitch in self.chord_tones]
        if any(following < previous for previous, following in pairwise(keys)):
            message = "chord tones must be ordered from highest to lowest"
            raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_plane_notes(self) -> Self:
        numbers = [plane_note.plane_number for plane_note in self.plane_notes]
        if any(following <= previous for previous, following in pairwise(numbers)):
            message = "plane notes must be ordered by plane number, without repeats"
            raise ValueError(message)
        if numbers and (numbers[0] < 1 or numbers[-1] > self.plane_count):
            message = f"plane numbers must lie from 1 to the plane count, {self.plane_count}"
            raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_tensions(self) -> Self:
        for tension in self.tensions:
            if tension.tone.kind not in TENSION_KINDS or tension.tone not in self.non_chord_tones:
                message = "a window tension must be a tension among its non chord tones"
                raise ValueError(message)
            if not 1 <= tension.plane_number <= self.plane_count:
                message = f"plane numbers must lie from 1 to the plane count, {self.plane_count}"
                raise ValueError(message)
        onsets = [tension.tone.from_onset for tension in self.tensions]
        if any(following < previous for previous, following in pairwise(onsets)):
            message = "tensions must be ordered by the onset they start at"
            raise ValueError(message)
        return self

    def bass(self) -> SpelledPitch:
        """Return the lowest chord tone."""
        return self.chord_tones[-1]


class ChordQuality(StrEnum):
    """The kinds of chord of the vocabulary; values are the MusicXML `<kind>` names."""

    MAJOR = "major"
    MINOR = "minor"
    DIMINISHED = "diminished"
    AUGMENTED = "augmented"
    DOMINANT_SEVENTH = "dominant"
    MAJOR_SEVENTH = "major-seventh"
    MINOR_SEVENTH = "minor-seventh"
    HALF_DIMINISHED_SEVENTH = "half-diminished"
    DIMINISHED_SEVENTH = "diminished-seventh"
    AUGMENTED_MAJOR_SEVENTH = "augmented-major-seventh"


# Chord symbol suffix of each quality, as music21 writes its figures (spec 003, section 3.5).
CHORD_SYMBOL_SUFFIXES: dict[ChordQuality, str] = {
    ChordQuality.MAJOR: "",
    ChordQuality.MINOR: "m",
    ChordQuality.DIMINISHED: "dim",
    ChordQuality.AUGMENTED: "aug",
    ChordQuality.DOMINANT_SEVENTH: "7",
    ChordQuality.MAJOR_SEVENTH: "maj7",
    ChordQuality.MINOR_SEVENTH: "m7",
    ChordQuality.HALF_DIMINISHED_SEVENTH: "m7b5",
    ChordQuality.DIMINISHED_SEVENTH: "dim7",
    ChordQuality.AUGMENTED_MAJOR_SEVENTH: "maj7#5",
}
SEVENTH_CHORD_QUALITIES = frozenset(
    {
        ChordQuality.DOMINANT_SEVENTH,
        ChordQuality.MAJOR_SEVENTH,
        ChordQuality.MINOR_SEVENTH,
        ChordQuality.HALF_DIMINISHED_SEVENTH,
        ChordQuality.DIMINISHED_SEVENTH,
        ChordQuality.AUGMENTED_MAJOR_SEVENTH,
    }
)
LAST_TRIAD_INVERSION = 2
LAST_SEVENTH_CHORD_INVERSION = 3


class ChordMember(StrEnum):
    """The place of a note in a chord built in thirds."""

    ROOT = "root"
    THIRD = "third"
    FIFTH = "fifth"
    SEVENTH = "seventh"


# Letters above the root at which each member stands.
_MEMBERS_BY_LETTERS = {
    0: ChordMember.ROOT,
    2: ChordMember.THIRD,
    4: ChordMember.FIFTH,
    6: ChordMember.SEVENTH,
}


class ChordIdentity(BaseModel):
    """A harmonic window read as a chord: root, quality, bass and inversion."""

    model_config = ConfigDict(frozen=True)

    root: PitchName
    quality: ChordQuality
    bass: PitchName
    inversion: int  # 0 root position, 1 first, 2 second, 3 third (sevenths only)

    @model_validator(mode="after")
    def _check_inversion_exists_for_the_quality(self) -> Self:
        is_seventh = self.quality in SEVENTH_CHORD_QUALITIES
        last = LAST_SEVENTH_CHORD_INVERSION if is_seventh else LAST_TRIAD_INVERSION
        if not 0 <= self.inversion <= last:
            kind = "seventh chord" if is_seventh else "triad (no seventh, so no third inversion)"
            message = f"inversion must be from 0 to {last} for a {kind}, got {self.inversion}"
            raise ValueError(message)
        return self

    def member(self, name: PitchName) -> ChordMember | None:
        """Return which member of the chord a pitch name is, by its letters above the root.

        Args:
            name: A pitch name.

        Returns:
            The member, or None when the letter stands for no member of this chord.
        """
        letters = (STEP_NAMES.index(name.step) - STEP_NAMES.index(self.root.step)) % len(STEP_NAMES)
        member = _MEMBERS_BY_LETTERS.get(letters)
        if member is ChordMember.SEVENTH and self.quality not in SEVENTH_CHORD_QUALITIES:
            return None
        return member

    def symbol(self) -> str:
        """Return the chord symbol: root, quality suffix and, when inverted, a slash and the bass.

        Returns:
            Text such as `G7/B`, `Bdim` or `F#m7b5`, with ASCII accidentals.
        """
        suffix = CHORD_SYMBOL_SUFFIXES[self.quality]
        bass = f"/{self.bass.text()}" if self.inversion else ""
        return f"{self.root.text()}{suffix}{bass}"


class UnidentifiedSonority(BaseModel):
    """A window whose chord tones are outside the vocabulary: a reading, not an error."""

    model_config = ConfigDict(frozen=True)

    pitch_names: tuple[PitchName, ...]  # distinct, in letter order from C
    reason: str  # "no third above any pitch", "C and C# in one window", ...

    @model_validator(mode="after")
    def _check_pitch_names_are_distinct_and_in_letter_order(self) -> Self:
        keys = [(STEP_NAMES.index(name.step), name.alter) for name in self.pitch_names]
        if any(following == previous for previous, following in pairwise(keys)):
            message = "the pitch names of an unidentified sonority must be distinct"
            raise ValueError(message)
        if keys != sorted(keys):
            message = "the pitch names of an unidentified sonority must be in letter order from C"
            raise ValueError(message)
        return self


class GranularityLevel(IntEnum):
    """How coarse a cut of the tree of harmonic events is (architecture, section 8)."""

    SURFACE = 1
    HARMONIC_RHYTHM = 2
    PROLONGATION = 3  # reserved, not computed
    PHRASE = 4  # reserved, not computed


class HarmonicEvent(BaseModel):
    """A node of the tree of harmonic events: a reading over the windows it covers."""

    model_config = ConfigDict(frozen=True)

    level: GranularityLevel
    span: TimeSpan
    reading: ChordIdentity | UnidentifiedSonority
    windows: tuple[HarmonicWindow, ...]  # traceability: the windows it covers, in order
    children: tuple["HarmonicEvent", ...]  # events of the level below; empty at level 1

    @model_validator(mode="after")
    def _check_span_and_children_follow_from_the_windows(self) -> Self:
        if not self.windows:
            message = "an event covers at least one window"
            raise ValueError(message)
        first, last = self.windows[0].span, self.windows[-1].span
        if (self.span.onset, self.span.end) != (first.onset, last.end):
            message = "the span of an event runs from its first window to its last"
            raise ValueError(message)
        if self.level is GranularityLevel.SURFACE and self.children:
            message = "a surface event has no children"
            raise ValueError(message)
        return self


class Mode(StrEnum):
    """The two modes of a local key."""

    MAJOR = "major"
    MINOR = "minor"


class KeyCandidate(BaseModel):
    """One of the 24 keys a phrase may be in: a tonic pitch class and a mode, not yet spelled."""

    model_config = ConfigDict(frozen=True)

    tonic_pitch_class: Annotated[int, Field(ge=0, lt=SEMITONES_PER_OCTAVE)]  # 0 is C, 11 is B
    mode: Mode


# By pitch class, major before minor.
ALL_KEYS = tuple(
    KeyCandidate(tonic_pitch_class=pitch_class, mode=mode)
    for pitch_class in range(SEMITONES_PER_OCTAVE)
    for mode in Mode
)


class LocalKey(BaseModel):
    """The key a phrase is heard in: a tonic and a mode."""

    model_config = ConfigDict(frozen=True)

    tonic: PitchName
    mode: Mode

    def label(self) -> str:
        """Return the key label: "A:" for A major, "f#:" for F sharp minor."""
        return f"{self._tonic_text()}:"

    def words(self) -> str:
        """Return the key in words, as the evaluation file writes it: "f# minor", "Bb major"."""
        return f"{self._tonic_text()} {self.mode}"

    def _tonic_text(self) -> str:
        text = self.tonic.text()
        return text.lower() if self.mode is Mode.MINOR else text


class PhraseHarmony(BaseModel):
    """The harmony of one phrase: its key and its level 2 events with their level 1 children."""

    model_config = ConfigDict(frozen=True)

    phrase: Phrase
    key: LocalKey
    events: tuple[HarmonicEvent, ...]  # level 2, each with its level 1 children


class HarmonicAnalysis(BaseModel):
    """The harmony of a score: one `PhraseHarmony` per phrase of its textural analysis."""

    model_config = ConfigDict(frozen=True)

    phrases: tuple[PhraseHarmony, ...]

    def cut(self, level: GranularityLevel) -> tuple[HarmonicEvent, ...]:
        """Return the events of one granularity level, in order, across all phrases.

        Args:
            level: `SURFACE` (1) for the windows, `HARMONIC_RHYTHM` (2) for the merged events.

        Returns:
            The events of the level.

        Raises:
            ValueError: The level is 3 or 4, which are not computed.
        """
        if level is GranularityLevel.HARMONIC_RHYTHM:
            return tuple(event for phrase in self.phrases for event in phrase.events)
        if level is GranularityLevel.SURFACE:
            return tuple(
                child
                for phrase in self.phrases
                for event in phrase.events
                for child in event.children
            )
        message = f"granularity level {int(level)} is not computed; use 1 or 2"
        raise ValueError(message)
