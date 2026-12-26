"""Evaluation of the plane roles: one line per phrase of more than four planes, committed.

Spec 004, section 4.10. Any change of the roles shows as a change of lines in
`tests/eval/expected_plane_roles.txt`. To regenerate the file after an intended change, run
`uv run python -m aretz_texture.eval.plane_roles`.
"""

import sys

from aretz_texture.analysis.metric_grid import tactus_position
from aretz_texture.analysis.settings import TexturalAnalysisSettings
from aretz_texture.analysis.texture import VOICE_COUNT, analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.core.texture import (
    PhraseTexture,
    PlaneAssignment,
    StreamReference,
    TexturalAnalysis,
    TimeSpan,
)
from aretz_texture.ingest.sources import list_distinct_corpus_chorales, read_score


def plane_role_lines(identifier: str, score: Score, texture: TexturalAnalysis) -> tuple[str, ...]:
    """Write one line per phrase of more than four planes with the role of every plane.

    A line is `identifier: phrase N, bars A to B: ROLE STREAMS by RULE | ...`, planes in
    register order. In a melody, bass or inner line plane, a stream that only supports the
    plane is marked `(supporting)` and a percussion stream `(percussion)`. The instrumental
    stretches, when there are any, end the line.

    Args:
        identifier: The name of the score, such as `"bach/bwv27.6"`.
        score: The score, which gives the metric grid.
        texture: Its textural analysis.

    Returns:
        The lines in phrase order; none for a score without such a phrase.
    """
    return tuple(
        _line(identifier, score, phrase_texture)
        for phrase_texture in texture.phrases
        if len(phrase_texture.roles.planes) > VOICE_COUNT
    )


def corpus_plane_role_lines(settings: TexturalAnalysisSettings) -> tuple[str, ...]:
    """Analyze the distinct chorales of the corpus and write their role lines.

    Args:
        settings: The settings of the textural analysis.

    Returns:
        The lines of every chorale, in the order of `list_distinct_corpus_chorales`.
    """
    lines: list[str] = []
    for identifier in list_distinct_corpus_chorales():
        score = read_score(identifier).score
        lines += plane_role_lines(identifier, score, analyze_texture(score, settings))
    return tuple(lines)


def _line(identifier: str, score: Score, phrase_texture: PhraseTexture) -> str:
    phrase = phrase_texture.phrase
    leaves = phrase_texture.configuration.leaves()
    fields = [
        _plane_text(assignment, leaf.streams)
        for assignment, leaf in zip(phrase_texture.roles.planes, leaves, strict=True)
    ]
    fields += [
        _stretch_text(score, stretch) for stretch in phrase_texture.roles.instrumental_stretches
    ]
    return (
        f"{identifier}: phrase {phrase.number}, "
        f"bars {phrase.first_bar_number} to {phrase.last_bar_number}: {' | '.join(fields)}"
    )


def _plane_text(assignment: PlaneAssignment, streams: tuple[StreamReference, ...]) -> str:
    kept = [stream.label() for stream in streams if stream in assignment.kept_streams]
    others = [
        _other_text(assignment, stream)
        for stream in streams
        if stream not in assignment.kept_streams
    ]
    doubled = assignment.doubled_plane_number
    target = "" if doubled is None else f" of plane {doubled}"
    rule = assignment.rule.value.replace("_", " ")
    return f"{assignment.role}{target} {' + '.join(kept + others)} by {rule}"


def _other_text(assignment: PlaneAssignment, stream: StreamReference) -> str:
    """Return a stream that does not count in full, marked only where others of its plane do."""
    if not assignment.kept_streams:
        return stream.label()
    mark = "percussion" if stream in assignment.percussion_streams else "supporting"
    return f"{stream.label()} ({mark})"


def _stretch_text(score: Score, stretch: TimeSpan) -> str:
    first_bar = tactus_position(score, stretch.onset)[0]
    last_bar = [bar.number for bar in score.bars if bar.onset < stretch.end][-1]
    return f"instrumental stretch: bar {first_bar} to bar {last_bar}"


if __name__ == "__main__":
    sys.stdout.write("\n".join(corpus_plane_role_lines(TexturalAnalysisSettings())) + "\n")
