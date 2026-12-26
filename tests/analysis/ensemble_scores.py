"""Small scores of named parts for the tests of plane roles (spec 004)."""

from collections.abc import Sequence
from fractions import Fraction

from tests.analysis.harmony_scores import line
from tests.core_builders import part_of, score_of
from tests.texture_builders import leaf_of, line_features

from aretz_texture.core.notation import NoteEvent
from aretz_texture.core.score import Score
from aretz_texture.core.texture import (
    Phrase,
    PhraseClosing,
    StreamReference,
    TexturalConfiguration,
    TimeSpan,
)

type Events = Sequence[NoteEvent]


def held(pitch: str, duration: Fraction | int = 8) -> list[NoteEvent]:
    """Return one note from onset 0."""
    return line((pitch, duration))


def ensemble(*parts: tuple[str, Events], bars: int = 2) -> Score:
    """Return a score in 4/4 with one part of one notated voice per (name, events)."""
    return score_of(
        *(part_of(events, name=name) for name, events in parts), bar_durations=(4,) * bars
    )


def phrase_of(score: Score) -> Phrase:
    """Return the whole score as one phrase."""
    return Phrase(
        number=1,
        span=TimeSpan(onset=Fraction(0), end=score.end()),
        first_bar_number=1,
        last_bar_number=len(score.bars),
        closing=PhraseClosing.FERMATA,
    )


def stream_of(score: Score, part_number: int) -> StreamReference:
    """Return the first notated voice of a part."""
    return StreamReference(
        part_number=part_number, voice_number=1, part_name=score.parts[part_number - 1].name
    )


def planes_of(score: Score, *part_numbers: tuple[int, ...]) -> tuple[TexturalConfiguration, ...]:
    """Return one leaf per tuple of part numbers, in the given register order.

    Without any tuple, each part is its own plane, in score order.
    """
    groups = part_numbers or tuple((number,) for number in range(1, len(score.parts) + 1))
    span = phrase_of(score).span
    return tuple(
        leaf_of(line_features(), *(stream_of(score, number) for number in group), span=span)
        for group in groups
    )
