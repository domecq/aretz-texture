"""Evaluation of the reduction: one line per phrase of the corpus, committed and compared in review.

Specs 003 (section 3.10) and 004 (section 4.10). Any change of the segmentation or of the chord
naming shows as a change of lines in `tests/eval/expected_reductions.txt`. To regenerate the
file after an intended change, run `uv run python -m aretz_texture.eval.reductions`.
"""

import sys
from fractions import Fraction

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.metric_grid import tactus_position
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import VoicingRefusal
from aretz_texture.core.harmony import ChordIdentity, HarmonicAnalysis, HarmonicEvent, PhraseHarmony
from aretz_texture.core.reduction import PhraseRefusal
from aretz_texture.core.roman_numerals import roman_numeral
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TexturalAnalysis
from aretz_texture.ingest.sources import list_distinct_corpus_chorales, read_score
from aretz_texture.voicing.roles import refused_phrases


def reduction_lines(
    identifier: str, score: Score, analysis: HarmonicAnalysis, texture: TexturalAnalysis
) -> tuple[str, ...]:
    """Write one line per phrase with its key and level 2 chords, and one if it cannot be voiced.

    A phrase line is `identifier: phrase N, bars A to B, KEY: POSITION SYMBOL ROMAN | ...`.
    `KEY` is the local key in words, such as `f# minor`. `POSITION` is `B.T`, the bar and
    tactus number of `tactus_label`, followed by `+F` when the chord starts F quarter lengths
    after the tactus onset. An unidentified sonority prints `?(` and its pitch names separated
    by commas, `)` where the symbol and the numeral would be. A score with a phrase that
    cannot be voiced ends with `identifier: not voiced: phrase N` and why, naming the first
    such phrase: `has P planes`, `has an instrumental stretch, bars A to B`, `has no vocal
    soprano` or `has no vocal or continuo bass`.

    Args:
        identifier: The name of the score, such as `"bach/bwv66.6"`.
        score: The score, which gives the metric grid.
        analysis: Its harmonic analysis: keys and level 2 events with their phrases.
        texture: Its textural analysis, which says which phrases cannot be voiced.

    Returns:
        The phrase lines in order, then the not voiced line if there is one.
    """
    lines = [_phrase_line(identifier, score, phrase_harmony) for phrase_harmony in analysis.phrases]
    refusals = refused_phrases(texture)[:1]
    not_voiced = [
        f"{identifier}: not voiced: phrase {refusal.phrase_number} {_reason_text(score, refusal)}"
        for refusal in refusals
    ]
    return (*lines, *not_voiced)


def corpus_reduction_lines(settings: HarmonicAnalysisSettings) -> tuple[str, ...]:
    """Analyze the distinct chorales of the corpus and write the lines of all their phrases.

    Chorales are taken in the order of `list_distinct_corpus_chorales`. Every chorale is
    segmented and named, whether or not the reduction can voice it.

    Args:
        settings: The settings of the harmonic analysis.

    Returns:
        The lines of every chorale, as `reduction_lines` writes them.
    """
    lines: list[str] = []
    for identifier in list_distinct_corpus_chorales():
        score = read_score(identifier).score
        texture = analyze_texture(score, TexturalAnalysisSettings())
        analysis = analyze_harmony(score, texture, settings)
        lines += reduction_lines(identifier, score, analysis, texture)
    return tuple(lines)


def _phrase_line(identifier: str, score: Score, phrase_harmony: PhraseHarmony) -> str:
    phrase = phrase_harmony.phrase
    chords = " | ".join(
        _chord_text(score, event, phrase_harmony) for event in phrase_harmony.events
    )
    return (
        f"{identifier}: phrase {phrase.number}, "
        f"bars {phrase.first_bar_number} to {phrase.last_bar_number}, "
        f"{phrase_harmony.key.words()}: {chords}"
    )


def position_text(score: Score, moment: Fraction) -> str:
    """Return a moment as the evaluation files write it: bar, tactus and any offset.

    Args:
        score: The score, which gives the metric grid.
        moment: An onset in quarter lengths.

    Returns:
        `B.T`, followed by `+F` when the moment is F quarter lengths after the tactus onset.
    """
    bar, tactus, offset = tactus_position(score, moment)
    return f"{bar}.{tactus}" + (f"+{offset}" if offset else "")


def _chord_text(score: Score, event: HarmonicEvent, phrase_harmony: PhraseHarmony) -> str:
    position = position_text(score, event.span.onset)
    if isinstance(event.reading, ChordIdentity):
        figure = roman_numeral(event.reading, phrase_harmony.key).figure
        return f"{position} {event.reading.symbol()} {figure}"
    names = ",".join(name.text() for name in event.reading.pitch_names)
    return f"{position} ?({names}) ?({names})"


def _reason_text(score: Score, refusal: PhraseRefusal) -> str:
    if refusal.stretch is not None:
        first, last = score.bar_numbers_of(refusal.stretch.onset, refusal.stretch.end)
        return f"has an instrumental stretch, bars {first} to {last}"
    if refusal.reason is VoicingRefusal.NO_VOCAL_MELODY:
        return "has no vocal soprano"
    if refusal.reason is VoicingRefusal.NO_VOCAL_OR_CONTINUO_BASS:
        return "has no vocal or continuo bass"
    return f"has {refusal.plane_count} planes"


if __name__ == "__main__":
    sys.stdout.write("\n".join(corpus_reduction_lines(HarmonicAnalysisSettings())) + "\n")
