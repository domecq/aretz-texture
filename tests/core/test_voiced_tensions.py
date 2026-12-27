"""Spec 005, criterion 21: the tensions of a voiced chord and what it rejects."""

from fractions import Fraction

import pytest
from pydantic import ValidationError
from tests.core_builders import spelled_pitch

from aretz_texture.core.reduction import VoicedChord, VoicedTension, VoiceName
from aretz_texture.core.texture import TimeSpan


def tension(
    voice: VoiceName = VoiceName.ALTO,
    onset: Fraction | int = 1,
    resolution_onset: Fraction | int = 2,
    dissonance: str = "F4",
    resolution: str = "E4",
) -> VoicedTension:
    return VoicedTension(
        voice=voice,
        pitch=spelled_pitch(dissonance),
        onset=Fraction(onset),
        resolution=spelled_pitch(resolution),
        resolution_onset=Fraction(resolution_onset),
        tied_into=False,
    )


def chord_with(*tensions: VoicedTension, tenor: str | None = "G3") -> VoicedChord:
    """Return a C major chord over beats 1 and 2 with the given tensions."""
    return VoicedChord(
        span=TimeSpan(onset=Fraction(1), end=Fraction(3)),
        soprano=spelled_pitch("C5"),
        alto=spelled_pitch("E4"),
        tenor=None if tenor is None else spelled_pitch(tenor),
        bass=spelled_pitch("C3"),
        fermata=False,
        tensions=tensions,
    )


def test_a_chord_has_no_tensions_unless_given() -> None:
    assert chord_with().tensions == ()


def test_a_chord_keeps_tensions_that_follow_each_other_in_one_voice() -> None:
    first = tension(onset=1, resolution_onset=2)
    second = tension(onset=2, resolution_onset=3, dissonance="F4", resolution="G4")

    assert chord_with(first, second).tensions == (first, second)


def test_a_tension_of_a_resting_voice_is_rejected() -> None:
    with pytest.raises(ValidationError, match="rests"):
        chord_with(tension(voice=VoiceName.TENOR), tenor=None)


@pytest.mark.parametrize(
    ("onset", "resolution_onset"),
    [(Fraction(1, 2), 2), (2, 4), (2, 2)],
    ids=["starts before the chord", "resolves after the chord", "has no duration"],
)
def test_a_tension_outside_the_chord_span_is_rejected(
    onset: Fraction, resolution_onset: int
) -> None:
    with pytest.raises(ValidationError, match="inside the chord"):
        chord_with(tension(onset=onset, resolution_onset=resolution_onset))


def test_overlapping_tensions_of_one_voice_are_rejected() -> None:
    with pytest.raises(ValidationError, match="overlap"):
        chord_with(
            tension(onset=1, resolution_onset=Fraction(5, 2)),
            tension(onset=2, resolution_onset=3, dissonance="D4"),
        )


def test_a_dissonance_equal_to_its_resolution_is_rejected() -> None:
    with pytest.raises(ValidationError, match="differ"):
        chord_with(tension(dissonance="E4", resolution="E4"))
