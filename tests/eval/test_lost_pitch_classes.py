"""Spec 005, slice 005a: the guard that lists the strong pitch classes the reading loses."""

from fractions import Fraction

import pytest
from pydantic import ValidationError

from aretz_texture.eval.lost_pitch_classes import LostPitchClassSettings


def test_the_shortest_strong_duration_is_half_a_tactus_by_default() -> None:
    assert LostPitchClassSettings().minimum_strong_duration == Fraction(1, 2)


def test_the_settings_are_immutable() -> None:
    with pytest.raises(ValidationError):
        LostPitchClassSettings().minimum_strong_duration = Fraction(1)


@pytest.mark.parametrize("duration", [Fraction(0), Fraction(-1, 2), Fraction(3, 2)])
def test_a_duration_outside_zero_to_one_tactus_is_rejected(duration: Fraction) -> None:
    with pytest.raises(ValidationError):
        LostPitchClassSettings(minimum_strong_duration=duration)
