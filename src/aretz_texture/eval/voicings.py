"""Evaluation of the voicing by roles: one line per voiced chord, committed and compared.

Spec 004, section 4.10. Any change of the voicing shows as a change of lines in
`tests/eval/expected_voicings.txt`. To regenerate the file after an intended change, run
`uv run python -m aretz_texture.eval.voicings`.
"""

import sys

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordMember,
    GranularityLevel,
    HarmonicAnalysis,
    HarmonicEvent,
)
from aretz_texture.core.reduction import VoicedChord, VoiceName, VoiceSource
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TexturalAnalysis
from aretz_texture.eval.reductions import position_text
from aretz_texture.ingest.sources import list_distinct_corpus_chorales, read_score
from aretz_texture.voicing.roles import VOICE_COUNT, refused_phrases, voice_reduction

_VOICE_LETTERS = {
    VoiceName.SOPRANO: "S",
    VoiceName.ALTO: "A",
    VoiceName.TENOR: "T",
    VoiceName.BASS: "B",
}


def voicing_lines(
    identifier: str, score: Score, analysis: HarmonicAnalysis, texture: TexturalAnalysis
) -> tuple[str, ...]:
    """Write one line per level 2 chord of the phrases of more than four planes of a score.

    A line is `identifier: phrase N, POSITION SYMBOL: S PITCH STREAM | A ... | T ... | B ...`,
    with `rest` for a resting voice, `from PITCH` after a voice moved by octaves and
    `(PITCH to PITCH at POSITION)` after a voice for each of its tensions. `| source lowest
    PITCH` and `| omits NAMES` follow when they apply, the latter marked `(incomplete)` when
    a root, third or seventh is missing. A score that cannot be voiced has no line.

    Args:
        identifier: The name of the score, such as `"bach/bwv251"`.
        score: The score, which gives the metric grid.
        analysis: Its harmonic analysis.
        texture: Its textural analysis.

    Returns:
        The lines in order.
    """
    if refused_phrases(texture):
        return ()
    level = GranularityLevel.HARMONIC_RHYTHM
    chords = voice_reduction(analysis, texture, level).chords
    events = [
        (phrase.phrase.number, event) for phrase in analysis.phrases for event in phrase.events
    ]
    wide = {t.phrase.number for t in texture.phrases if len(t.roles.planes) > VOICE_COUNT}
    return tuple(
        f"{identifier}: phrase {number}, {_chord_text(score, event, chord)}"
        for (number, event), chord in zip(events, chords, strict=True)
        if number in wide
    )


def corpus_voicing_lines(settings: HarmonicAnalysisSettings) -> tuple[str, ...]:
    """Voice the distinct chorales of the corpus and write the lines of their voiced chords.

    Args:
        settings: The settings of the harmonic analysis.

    Returns:
        The lines of every chorale, in the order of `list_distinct_corpus_chorales`.
    """
    lines: list[str] = []
    for identifier in list_distinct_corpus_chorales():
        score = read_score(identifier).score
        texture = analyze_texture(score, TexturalAnalysisSettings())
        # Phrases of four planes have no line, so a chorale of them needs no harmony.
        if all(len(t.roles.planes) <= VOICE_COUNT for t in texture.phrases):
            continue
        analysis = analyze_harmony(score, texture, settings)
        lines += voicing_lines(identifier, score, analysis, texture)
    return tuple(lines)


def _chord_text(score: Score, event: HarmonicEvent, chord: VoicedChord) -> str:
    reading = event.reading
    if isinstance(reading, ChordIdentity):
        symbol = reading.symbol()
    else:
        symbol = f"?({','.join(name.text() for name in reading.pitch_names)})"
    sources = {source.voice: source for source in chord.sources}
    fields = [_voice_text(score, chord, voice, sources.get(voice)) for voice in VoiceName]
    if chord.source_lowest is not None:
        fields.append(f"source lowest {chord.source_lowest.text()}")
    if chord.omitted:
        fields.append(_omission_text(event, chord))
    return f"{position_text(score, event.span.onset)} {symbol}: {' | '.join(fields)}"


def _voice_text(
    score: Score, chord: VoicedChord, voice: VoiceName, source: VoiceSource | None
) -> str:
    pitch = chord.pitch_of(voice)
    if pitch is None or source is None:
        return f"{_VOICE_LETTERS[voice]} rest"
    moved = f" from {source.source_pitch.text()}" if source.octave_shift else ""
    tensions = "".join(
        f" ({tension.pitch.text()} to {tension.resolution.text()} "
        f"at {position_text(score, tension.onset)})"
        for tension in chord.tensions
        if tension.voice is voice
    )
    return f"{_VOICE_LETTERS[voice]} {pitch.text()} {source.stream.label()}{moved}{tensions}"


def _omission_text(event: HarmonicEvent, chord: VoicedChord) -> str:
    names = ",".join(name.text() for name in chord.omitted)
    reading = event.reading
    # Only the fifth may be left out; an unidentified sonority has no members to miss.
    is_incomplete = isinstance(reading, ChordIdentity) and any(
        reading.member(name) not in {None, ChordMember.FIFTH} for name in chord.omitted
    )
    return f"omits {names}" + (" (incomplete)" if is_incomplete else "")


if __name__ == "__main__":
    sys.stdout.write("\n".join(corpus_voicing_lines(HarmonicAnalysisSettings())) + "\n")
