"""Guard of the reduction: the strong pitch classes that the reading does not keep.

Spec 005, section 3.8 (Nico, December 25, 2026, decision 5).
"""

from fractions import Fraction

from pydantic import BaseModel, ConfigDict

from aretz_texture.analysis.metric_grid import tactus_at, tactus_position, tactus_spans
from aretz_texture.analysis.settings import Proportion
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.core.harmony import HarmonicWindow, PitchName, SoundingNote
from aretz_texture.core.score import Score
from aretz_texture.core.texture import PhraseTexture, TexturalAnalysis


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
        for line in _phrase_lines(identifier, score, phrase_texture, settings)
    )


def _phrase_lines(
    identifier: str,
    score: Score,
    phrase_texture: PhraseTexture,
    settings: LostPitchClassSettings,
) -> list[str]:
    phrase = phrase_texture.phrase
    notes = tuple(
        note
        for leaf in phrase_texture.configuration.leaves()
        for stream in leaf.streams
        for note in sounding_notes(score, stream, phrase.span)
    )
    lines: list[str] = []
    for tactus in tactus_spans(score, phrase.span):
        onset = tactus.onset
        shortest = settings.minimum_strong_duration * tactus_at(score, onset)
        for note in notes:
            if note.onset <= onset < note.end and note.end - onset >= shortest:
                bar, beat, _ = tactus_position(score, onset)
                name = PitchName(step=note.pitch.step, alter=note.pitch.alter).text()
                lines.append(
                    f"{identifier}: phrase {phrase.number}, {bar}.{beat} {name}: "
                    f"{_carrier_text(note)}"
                )
    return lines


def _carrier_text(note: SoundingNote) -> str:
    name = PitchName(step=note.pitch.step, alter=note.pitch.alter).text()
    return f"{note.stream.label()} {name}{note.pitch.octave} chord tone"
