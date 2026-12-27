"""Guard of the reduction: the strong pitch classes that the reading does not keep.

Spec 005, section 3.8 (Nico, December 25, 2026, decision 5): a committed file, so that a
rule that loses a strong pitch class shows as new lines in review. To regenerate
`tests/eval/expected_lost_pitch_classes.txt` after an intended change, run
`uv run python -m aretz_texture.eval.lost_pitch_classes`.
"""

import sys
from fractions import Fraction

from pydantic import BaseModel, ConfigDict

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.metric_grid import tactus_at, tactus_position, tactus_spans
from aretz_texture.analysis.settings import (
    NonChordToneSettings,
    Proportion,
    TexturalAnalysisSettings,
)
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.analysis.supporting_notes import note_key
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import (
    HarmonicWindow,
    NonChordTone,
    NonChordToneKind,
    PitchName,
    SoundingNote,
)
from aretz_texture.core.score import Score
from aretz_texture.core.texture import PhraseTexture, TexturalAnalysis, TimeSpan
from aretz_texture.ingest.sources import list_distinct_corpus_chorales, read_score

# Spec 005, section 3.8 (Nico, December 26, 2026): such a suspension is no tension in this
# version, so it stays in the guard under its own reason.
SUPPORTING_SUSPENSION_TEXT = "suspension of a supporting stream, judged by spec 004"


class LostPitchClassSettings(BaseModel):
    """Settings of the guard, kept apart from the analysis so that tuning it never moves them."""

    model_config = ConfigDict(frozen=True)

    # Ratio of the tactus, from 0 to 1. Shortest time a pitch class must sound without a gap
    # from a tactus onset to be strong, so that losing it shows in review. 1/2 is an eighth in 4/4.
    minimum_strong_duration: Proportion = Fraction(1, 2)


def lost_pitch_class_lines(
    identifier: str,
    score: Score,
    texture: TexturalAnalysis,
    windows: tuple[HarmonicWindow, ...],
    settings: LostPitchClassSettings,
) -> tuple[str, ...]:
    """Write one line per strong pitch class that the windows of a score do not keep.

    A line is `identifier: phrase N, POSITION NAME: CARRIER; CARRIER`, where each carrier is
    a note sounding at the tactus onset, written as its stream, pitch and kind.

    Args:
        identifier: The name of the score, such as `"bach/bwv66.6"`.
        score: The score, which gives the metric grid.
        texture: Its textural analysis, which gives the phrases and their streams.
        windows: The harmonic windows of the score.
        settings: What makes a pitch class strong.

    Returns:
        The lines in phrase and onset order.
    """
    return tuple(
        line
        for phrase_texture in texture.phrases
        for line in _phrase_lines(identifier, score, phrase_texture, windows, settings)
    )


def corpus_lost_pitch_class_lines(settings: LostPitchClassSettings) -> tuple[str, ...]:
    """Analyze the distinct chorales of the corpus and write their guard lines.

    Args:
        settings: What makes a pitch class strong; the analysis runs with its defaults.

    Returns:
        The lines of every chorale, in the order of `list_distinct_corpus_chorales`.
    """
    lines: list[str] = []
    for identifier in list_distinct_corpus_chorales():
        score = read_score(identifier).score
        texture = analyze_texture(score, TexturalAnalysisSettings())
        windows = segment_harmony(score, texture, NonChordToneSettings())
        lines += lost_pitch_class_lines(identifier, score, texture, windows, settings)
    return tuple(lines)


def _phrase_lines(
    identifier: str,
    score: Score,
    phrase_texture: PhraseTexture,
    windows: tuple[HarmonicWindow, ...],
    settings: LostPitchClassSettings,
) -> list[str]:
    phrase = phrase_texture.phrase
    notes = _pitched_notes(score, phrase_texture)
    own = tuple(window for window in windows if window.phrase_number == phrase.number)
    removals = tuple(tone for window in own for tone in window.non_chord_tones)
    tensions = tuple(tension.tone for window in own for tension in window.tensions)
    kept = {
        (stream.part_number, stream.voice_number)
        for plane in phrase_texture.roles.planes
        for stream in plane.kept_streams
    }
    lines: list[str] = []
    # The grid of the whole score, as the analysis reads it: clipped to the phrase, a phrase
    # that starts between beats would gain a beat there (ADR 0007, reading 3).
    whole_score = TimeSpan(onset=Fraction(0), end=score.end())
    onsets = [tactus.onset for tactus in tactus_spans(score, whole_score)]
    for onset in (o for o in onsets if phrase.span.onset <= o < phrase.span.end):
        shortest = settings.minimum_strong_duration * tactus_at(score, onset)
        bar, beat, _ = tactus_position(score, onset)
        holding = tuple(w for w in own if w.span.onset <= onset < w.span.end)
        taken = {pitch.pitch_class() for window in holding for pitch in window.chord_tones}
        taken |= {
            tone.note.pitch.pitch_class()
            for tone in tensions
            if tone.from_onset <= onset < tone.note.end
        }
        for carriers in _carriers_by_pitch_class(notes, onset):
            is_strong = _sounds_until(notes, carriers, onset) - onset >= shortest
            if is_strong and carriers[0].pitch.pitch_class() not in taken:
                # Removals are recorded in windows, so without one the kind is unknown.
                unremoved = "chord tone" if holding else "no window"
                texts = "; ".join(
                    f"{_note_text(note)} {_kind_at(note, removals, kept, onset) or unremoved}"
                    for note in carriers
                )
                lines.append(
                    f"{identifier}: phrase {phrase.number}, {bar}.{beat} "
                    f"{_name_of(carriers[0])}: {texts}"
                )
    return lines


def _pitched_notes(score: Score, phrase_texture: PhraseTexture) -> tuple[SoundingNote, ...]:
    """Return the sounding notes of a phrase, without those of its percussion streams."""
    percussion = {
        (stream.part_number, stream.voice_number)
        for plane in phrase_texture.roles.planes
        for stream in plane.percussion_streams
    }
    return tuple(
        note
        for leaf in phrase_texture.configuration.leaves()
        for stream in leaf.streams
        if (stream.part_number, stream.voice_number) not in percussion
        for note in sounding_notes(score, stream, phrase_texture.phrase.span)
    )


def _carriers_by_pitch_class(
    notes: tuple[SoundingNote, ...], moment: Fraction
) -> list[list[SoundingNote]]:
    """Return the notes sounding at a moment, one group per pitch class, highest first."""
    sounding = sorted(
        (note for note in notes if note.onset <= moment < note.end),
        key=lambda note: (
            note.pitch.highest_first_key(),
            note.stream.part_number,
            note.stream.voice_number,
        ),
    )
    groups: dict[int, list[SoundingNote]] = {}
    for note in sounding:
        groups.setdefault(note.pitch.pitch_class(), []).append(note)
    return list(groups.values())


def _sounds_until(
    notes: tuple[SoundingNote, ...], carriers: list[SoundingNote], onset: Fraction
) -> Fraction:
    """Return until when the pitch class of the carriers sounds without a gap, in any stream."""
    pitch_class = carriers[0].pitch.pitch_class()
    until = onset
    for note in sorted(notes, key=lambda note: note.onset):
        if note.pitch.pitch_class() == pitch_class and note.onset <= max(until, onset):
            until = max(until, note.end)
    return until


def _name_of(note: SoundingNote) -> str:
    return PitchName(step=note.pitch.step, alter=note.pitch.alter).text()


def _note_text(note: SoundingNote) -> str:
    return f"{note.stream.label()} {_name_of(note)}{note.pitch.octave}"


def _kind_at(
    note: SoundingNote,
    removals: tuple[NonChordTone, ...],
    kept: set[tuple[int, int]],
    moment: Fraction,
) -> str:
    """Return the kind that removes a note at a moment, in words, or nothing if none does."""
    for tone in removals:
        is_removed = tone.from_onset <= moment < (tone.until or tone.note.end)
        if is_removed and note_key(tone.note) == note_key(note):
            is_supporting = (note.stream.part_number, note.stream.voice_number) not in kept
            if is_supporting and tone.kind is NonChordToneKind.SUSPENSION:
                return SUPPORTING_SUSPENSION_TEXT
            return tone.kind.value.replace("_", " ")
    return ""


if __name__ == "__main__":
    sys.stdout.write("\n".join(corpus_lost_pitch_class_lines(LostPitchClassSettings())) + "\n")
