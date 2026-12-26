"""Guard of the reduction: the strong pitch classes that the reading does not keep.

Spec 005, section 3.8 (Nico, December 25, 2026, decision 5).
"""

from fractions import Fraction

from pydantic import BaseModel, ConfigDict

from aretz_texture.analysis.settings import Proportion


class LostPitchClassSettings(BaseModel):
    """Settings of the guard, kept apart from the analysis so that tuning it never moves them."""

    model_config = ConfigDict(frozen=True)

    # Ratio of the tactus, from 0 to 1. Shortest time a pitch class must sound without a gap
    # from a tactus onset to be strong, so that losing it shows in review. 1/2 is an eighth in 4/4.
    minimum_strong_duration: Proportion = Fraction(1, 2)
