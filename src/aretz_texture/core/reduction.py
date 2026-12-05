"""The reduced score: voiced chords and the four part score written from them (spec 003)."""

from itertools import pairwise
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from aretz_texture.core.notation import SpelledPitch
from aretz_texture.core.texture import TimeSpan


class VoicedChord(BaseModel):
    """A harmonic event voiced on four voices, held for its whole span."""

    model_config = ConfigDict(frozen=True)

    span: TimeSpan
    soprano: SpelledPitch | None  # None: the voice rests during this chord
    alto: SpelledPitch | None
    tenor: SpelledPitch | None
    bass: SpelledPitch | None
    fermata: bool


class Reduction(BaseModel):
    """The chords of a reduction, in order, with where its key signatures come from."""

    model_config = ConfigDict(frozen=True)

    chords: tuple[VoicedChord, ...]  # in order, never overlapping
    # The part of the source that holds the lowest plane, whose key signatures the reduced
    # score takes (spec 003, decision 6).
    lowest_plane_part_number: int

    @model_validator(mode="after")
    def _check_chords_are_ordered_and_apart(self) -> Self:
        if not self.chords:
            message = "a reduction needs at least one chord"
            raise ValueError(message)
        for previous, following in pairwise(self.chords):
            if following.span.onset < previous.span.end:
                message = f"the chords at {previous.span.onset} and {following.span.onset} overlap"
                raise ValueError(message)
        return self
