"""Evaluation of the dissonances the reading keeps: its tensions and its color tones.

Spec 005, section 3.8: a committed file, so that the classification can be read as text and a
later change of it shows in review. To regenerate `tests/eval/expected_tensions.txt` after an
intended change, run `uv run python -m aretz_texture.eval.tensions`.
"""

import sys
from fractions import Fraction
from itertools import groupby

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.metric_grid import tactus_position
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import HarmonicWindow, SoundingNote
from aretz_texture.core.notation import SpelledPitch
from aretz_texture.core.score import Score
from aretz_texture.ingest.sources import list_distinct_corpus_chorales, read_score

# Where an entry falls (onset, then highest pitch first, then stream) and what it says.
type _Entry = tuple[tuple[Fraction, tuple[int, int], int, int], str]


def tension_lines(
    identifier: str, score: Score, windows: tuple[HarmonicWindow, ...]
) -> tuple[str, ...]:
    """Write one line per phrase that holds at least one tension or color tone.

    A line is `identifier: phrase N: ENTRY | ENTRY`, in onset order. A tension is written
    `POSITION STREAM DISSONANCE to RESOLUTION KIND` and a color tone
    `POSITION STREAM PITCH color RULE`, where `POSITION` is the bar and beat of the tactus
    onset at which it is judged.

    Args:
        identifier: The name of the score, such as `"bach/bwv66.6"`.
        score: The score, which gives the metric grid.
        windows: Its harmonic windows, in order.

    Returns:
        The lines in phrase order.
    """
    lines: list[str] = []
    for number, own in groupby(windows, key=lambda window: window.phrase_number):
        entries = sorted(entry for window in own for entry in _entries(score, window))
        if entries:
            texts = " | ".join(text for _, text in entries)
            lines.append(f"{identifier}: phrase {number}: {texts}")
    return tuple(lines)


def corpus_tension_lines(settings: NonChordToneSettings) -> tuple[str, ...]:
    """Analyze the distinct chorales of the corpus and write their tension lines.

    Args:
        settings: The thresholds of the dissonance rules.

    Returns:
        The lines of every chorale, in the order of `list_distinct_corpus_chorales`.
    """
    lines: list[str] = []
    for identifier in list_distinct_corpus_chorales():
        score = read_score(identifier).score
        texture = analyze_texture(score, TexturalAnalysisSettings())
        lines += tension_lines(identifier, score, segment_harmony(score, texture, settings))
    return tuple(lines)


def _entries(score: Score, window: HarmonicWindow) -> list[_Entry]:
    tensions = [
        _entry(
            score,
            tension.tone.from_onset,
            tension.tone.note,
            f"to {_pitch_text(resolution)} {tension.tone.kind.value}",
        )
        for tension in window.tensions
        if (resolution := tension.tone.resolution) is not None
    ]
    colors = [
        _entry(score, color.onset, color.note, f"color {color.rule.value.replace('_', ' ')}")
        for color in window.color_tones
    ]
    return tensions + colors


def _entry(score: Score, onset: Fraction, note: SoundingNote, what: str) -> _Entry:
    bar, beat, _ = tactus_position(score, onset)
    place = (
        onset,
        note.pitch.highest_first_key(),
        note.stream.part_number,
        note.stream.voice_number,
    )
    return place, f"{bar}.{beat} {note.stream.label()} {_pitch_text(note.pitch)} {what}"


def _pitch_text(pitch: SpelledPitch) -> str:
    accidentals = "#" * pitch.alter if pitch.alter > 0 else "b" * -pitch.alter
    return f"{pitch.step}{accidentals}{pitch.octave}"


if __name__ == "__main__":
    sys.stdout.write("\n".join(corpus_tension_lines(NonChordToneSettings())) + "\n")
