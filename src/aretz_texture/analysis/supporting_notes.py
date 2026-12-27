"""The supporting note rule: which notes of the other instruments count (spec 004, ADR 0009).

A supporting note is a note of an instrument that carries neither the melody, nor the bass,
nor a vocal line. It is judged tactus by tactus, so that a figure repeating one pitch through
a beat counts and the tail of a note held into the next beat is weighed on its own, together
with the time the kept streams sound its pitch class as a chord tone in that beat.
"""

from bisect import bisect_left, bisect_right
from collections.abc import Iterator
from dataclasses import dataclass
from fractions import Fraction

from aretz_texture.analysis.chords import identify_pitches
from aretz_texture.analysis.metric_grid import tactus_at, tactus_spans
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.harmony import (
    SEVENTH_CHORD_QUALITIES,
    TENSION_KINDS,
    ChordIdentity,
    NonChordTone,
    NonChordToneKind,
    SoundingNote,
)
from aretz_texture.core.notation import STEP_NAMES, SpelledPitch
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TimeSpan

# Letters a chord seventh lies above its root (music theory, not a setting).
SEVENTH_LETTERS = 6

type NoteKey = tuple[int, int, Fraction, Fraction, SpelledPitch]


def note_key(note: SoundingNote) -> NoteKey:
    """Return what identifies a sounding note within a phrase."""
    return (note.stream.part_number, note.stream.voice_number, note.onset, note.end, note.pitch)


@dataclass(frozen=True)
class SupportingNotes:
    """The notes that are neither kept nor percussion, split by whether a pedal plays them."""

    moving: tuple[SoundingNote, ...]
    pedal: tuple[SoundingNote, ...] = ()  # they count only by doubling


@dataclass(frozen=True)
class _Phrase:
    """What the clauses read besides the note: the notes of the phrase and the metric grid."""

    score: Score
    settings: NonChordToneSettings
    kept: tuple[SoundingNote, ...]
    voices: dict[tuple[int, int], list[SoundingNote]]  # the supporting notes of each stream
    tone_of: dict[NoteKey, NonChordTone]
    grid: tuple[TimeSpan, ...]
    grid_onsets: tuple[Fraction, ...]

    def voice_of(self, note: SoundingNote) -> list[SoundingNote]:
        return self.voices[note.stream.part_number, note.stream.voice_number]

    def tactus_spans_of(self, note: SoundingNote) -> tuple[TimeSpan, ...]:
        first = bisect_right(self.grid_onsets, note.onset) - 1
        return self.grid[first : bisect_left(self.grid_onsets, note.end)]

    def kept_pitches_at(self, moment: Fraction) -> list[SpelledPitch]:
        """Return the kept chord tones sounding at a moment, suspensions resolving as usual."""
        pitches: list[SpelledPitch] = []
        for note in self.kept:
            if not note.onset <= moment < note.end:
                continue
            tone = self.tone_of.get(note_key(note))
            if tone is None or (tone.kind in TENSION_KINDS and moment < tone.from_onset):
                pitches.append(note.pitch)
            elif tone.resolution is not None:
                pitches.append(tone.resolution)
        return pitches

    def kept_chord_tone_times(self, pitch_class: int) -> Iterator[TimeSpan]:
        """Yield when the kept notes of a pitch class sound as chord tones.

        A note that spec 003 removes as a non chord tone yields nothing. A tension yields
        the time before its tactus onset; from then on the note that sounds is dissonant, and
        its resolution adds time only once it sounds, as a kept note of its own.
        """
        for note in self.kept:
            if note.pitch.pitch_class() != pitch_class:
                continue
            tone = self.tone_of.get(note_key(note))
            if tone is None:
                yield TimeSpan(onset=note.onset, end=note.end)
            elif tone.kind in TENSION_KINDS and note.onset < tone.from_onset:
                yield TimeSpan(onset=note.onset, end=tone.from_onset)

    def doubles(self, note: SoundingNote, moment: Fraction) -> bool:
        return any(
            pitch.pitch_class() == note.pitch.pitch_class()
            for pitch in self.kept_pitches_at(moment)
        )

    def fills(self, note: SoundingNote, tactus: TimeSpan) -> bool:
        """Return whether the note's pitch class sounds long enough inside one tactus span.

        The time is that of the note's voice on its pitch together with that of the kept chord
        tones of its pitch class, an instant sounded by both counting once.
        """
        own = (
            TimeSpan(onset=other.onset, end=other.end)
            for other in self.voice_of(note)
            if other.pitch == note.pitch
        )
        kept = self.kept_chord_tone_times(note.pitch.pitch_class())
        shortest = self.settings.minimum_supporting_chord_tone_duration
        sounded = _time_covered([*own, *kept], tactus)
        return sounded >= shortest * tactus_at(self.score, tactus.onset)

    def doubles_a_tension(self, note: SoundingNote, moment: Fraction) -> bool:
        """Return whether a kept note of the note's pitch class is a tension sounding then."""
        pitch_class = note.pitch.pitch_class()
        return any(
            tone.kind in TENSION_KINDS
            and tone.from_onset <= moment < tone.note.end
            and tone.note.pitch.pitch_class() == pitch_class
            for kept in self.kept
            if (tone := self.tone_of.get(note_key(kept))) is not None
        )

    def stays_inside_a_tension_it_doubles(self, note: SoundingNote, moment: Fraction) -> bool:
        """Return whether the note sounds a kept dissonance and leaves it no later."""
        pitch_class = note.pitch.pitch_class()
        return any(
            tone.kind in TENSION_KINDS
            and tone.from_onset <= moment
            and note.end <= tone.note.end
            and tone.note.pitch.pitch_class() == pitch_class
            for kept in self.kept
            if (tone := self.tone_of.get(note_key(kept))) is not None
        )

    def is_resolving_seventh(self, note: SoundingNote, moment: Fraction) -> bool:
        return self._is_chord_seventh(note.pitch, moment) and self._resolves_down(note, moment)

    def _is_chord_seventh(self, pitch: SpelledPitch, moment: Fraction) -> bool:
        reading = identify_pitches((*self.kept_pitches_at(moment), pitch))
        if not isinstance(reading, ChordIdentity) or reading.quality not in SEVENTH_CHORD_QUALITIES:
            return False
        letters = STEP_NAMES.index(pitch.step) - STEP_NAMES.index(reading.root.step)
        # The letters of a stacked chord are distinct, so the letter names the seventh.
        return letters % len(STEP_NAMES) == SEVENTH_LETTERS

    def _resolves_down(self, note: SoundingNote, moment: Fraction) -> bool:
        voice = self.voice_of(note)
        resolutions = [other for other in voice if other.onset == note.end]
        # An ornamented resolution: what the voice has reached by the next beat.
        following = bisect_right(self.grid_onsets, moment)
        if following < len(self.grid_onsets):
            next_onset = self.grid_onsets[following]
            later = [other for other in voice if other.onset >= next_onset]
            first = min((other.onset for other in later), default=None)
            resolutions += [other for other in later if other.onset == first]
        largest = self.settings.maximum_melodic_step_semitones
        return any(
            1 <= note.pitch.sounding_semitones() - other.pitch.sounding_semitones() <= largest
            for other in resolutions
        )


def _time_covered(sounding: list[TimeSpan], span: TimeSpan) -> Fraction:
    """Return how much of a span at least one of the sounding times covers, in quarter notes."""
    covered = Fraction(0)
    reached = span.onset
    for time in sorted(sounding, key=lambda time: time.onset):
        end = min(time.end, span.end)
        covered += max(Fraction(0), end - max(time.onset, reached))
        reached = max(reached, end)
    return covered


def classify_supporting_notes(
    score: Score,
    kept: tuple[SoundingNote, ...],
    supporting: SupportingNotes,
    tones: tuple[NonChordTone, ...],
    settings: NonChordToneSettings,
) -> tuple[NonChordTone, ...]:
    """Return the stretches of supporting notes that do not count for the harmony.

    In each tactus span where a supporting note sounds, its part counts when its pitch class
    sounds long enough inside the span, in its voice or as a kept chord tone, when a kept chord
    tone of its pitch class sounds where the part starts, or when it is a chord seventh there
    that its voice resolves down by step. A note of a pedal counts only by doubling. Notes that
    spec 003 already removed or suspends are not judged.

    Args:
        score: The score whose bars give the metric grid.
        kept: The sounding notes of the kept streams of a phrase.
        supporting: Its other sounding notes that are not percussion.
        tones: The classification of spec 003 over all notes of the phrase.
        settings: The thresholds of the rule.

    Returns:
        One supporting ornament per part of a note that does not count, by note and onset.
    """
    notes = (*supporting.moving, *supporting.pedal)
    if not notes:
        return ()
    voices: dict[tuple[int, int], list[SoundingNote]] = {}
    for note in notes:
        voices.setdefault((note.stream.part_number, note.stream.voice_number), []).append(note)
    grid = tactus_spans(score, TimeSpan(onset=Fraction(0), end=score.end()))
    phrase = _Phrase(
        score=score,
        settings=settings,
        kept=kept,
        voices=voices,
        tone_of={note_key(tone.note): tone for tone in tones},
        grid=grid,
        grid_onsets=tuple(span.onset for span in grid),
    )
    pedal = {note_key(note) for note in supporting.pedal}
    return tuple(
        ornament
        for note in notes
        if note_key(note) not in phrase.tone_of
        for ornament in _ornaments_of(note, phrase, is_pedal=note_key(note) in pedal)
    )


def _ornaments_of(note: SoundingNote, phrase: _Phrase, *, is_pedal: bool) -> list[NonChordTone]:
    ornaments: list[NonChordTone] = []
    for tactus in phrase.tactus_spans_of(note):
        onset, end = max(tactus.onset, note.onset), min(tactus.end, note.end)
        # See ADR 0009: a pedal is held through harmonies it does not belong to, so only a
        # doubling counts for it. The duration is tried first, as the cheapest clause. A
        # doubled dissonance is read as its resolution, so no other note makes it count
        # (ADR 0010, reading 5).
        is_doubled_dissonance = phrase.stays_inside_a_tension_it_doubles(note, onset)
        lasts = not is_pedal and not is_doubled_dissonance and phrase.fills(note, tactus)
        if lasts or phrase.doubles(note, onset):
            continue
        is_seventh = not phrase.doubles_a_tension(note, onset) and phrase.is_resolving_seventh(
            note, onset
        )
        if not is_pedal and is_seventh:
            continue
        ornaments.append(
            NonChordTone(
                note=note,
                kind=NonChordToneKind.SUPPORTING_ORNAMENT,
                from_onset=onset,
                until=end,
                resolution=None,
            )
        )
    return ornaments
