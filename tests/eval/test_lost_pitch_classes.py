"""Spec 005, slice 005a: the guard that lists the strong pitch classes the reading loses."""

from fractions import Fraction

import pytest
from pydantic import ValidationError
from tests.analysis.ensemble_scores import ensemble
from tests.analysis.harmony_scores import line

from aretz_texture.analysis.settings import TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.eval.lost_pitch_classes import LostPitchClassSettings, lost_pitch_class_lines

EIGHTH = Fraction(1, 2)
SIXTEENTH = Fraction(1, 4)


def strong_lines(score: Score) -> tuple[str, ...]:
    """Write the lines against no window at all, so every strong pitch class is listed."""
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return lost_pitch_class_lines("synthetic", score, texture, (), LostPitchClassSettings())


def test_the_shortest_strong_duration_is_half_a_tactus_by_default() -> None:
    assert LostPitchClassSettings().minimum_strong_duration == Fraction(1, 2)


def test_the_settings_are_immutable() -> None:
    with pytest.raises(ValidationError):
        LostPitchClassSettings().minimum_strong_duration = Fraction(1)


@pytest.mark.parametrize("duration", [Fraction(0), Fraction(-1, 2), Fraction(3, 2)])
def test_a_duration_outside_zero_to_one_tactus_is_rejected(duration: Fraction) -> None:
    with pytest.raises(ValidationError):
        LostPitchClassSettings(minimum_strong_duration=duration)


def test_a_pitch_class_sounding_half_a_tactus_from_a_beat_is_strong() -> None:
    score = ensemble(("Soprano", line(("C5", EIGHTH))), bars=1)

    assert strong_lines(score) == (
        "synthetic: phrase 1, 1.1 C: Soprano (part 1, voice 1) C5 chord tone",
    )


def test_a_pitch_class_sounding_a_quarter_of_a_tactus_is_not_strong() -> None:
    score = ensemble(("Soprano", line(("C5", SIXTEENTH))), bars=1)

    assert strong_lines(score) == ()


def test_a_pitch_class_handed_to_another_stream_without_a_gap_is_strong() -> None:
    score = ensemble(
        ("Soprano", line(("C5", SIXTEENTH))),
        ("Alto", line((None, SIXTEENTH), ("C4", SIXTEENTH))),
        bars=1,
    )

    assert strong_lines(score) == (
        "synthetic: phrase 1, 1.1 C: Soprano (part 1, voice 1) C5 chord tone",
    )


def test_a_gap_of_a_sixteenth_between_two_streams_stops_the_pitch_class() -> None:
    score = ensemble(
        ("Soprano", line(("C5", SIXTEENTH))),
        ("Alto", line((None, EIGHTH), ("C4", SIXTEENTH))),
        bars=1,
    )

    assert strong_lines(score) == ()


def test_a_pitch_class_has_one_line_naming_every_note_that_sounds_it_at_the_beat() -> None:
    score = ensemble(("Alto", line(("C4", EIGHTH))), ("Soprano", line(("C5", EIGHTH))), bars=1)

    assert strong_lines(score) == (
        "synthetic: phrase 1, 1.1 C: Soprano (part 2, voice 1) C5 chord tone; "
        "Alto (part 1, voice 1) C4 chord tone",
    )


def test_a_percussion_stream_never_carries_a_strong_pitch_class() -> None:
    score = ensemble(
        ("Soprano", line(("G5", 4))),
        ("Alto", line(("E5", 4))),
        ("Tenor", line(("D4", 4))),
        ("Oboe", line(("B3", 2), ("A3", 2))),
        ("Bass", line(("C3", 4))),
        ("Timpani", line(("F#2", 4))),
        bars=1,
    )

    assert not any(" F#:" in text for text in strong_lines(score))
