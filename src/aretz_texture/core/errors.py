"""Domain exceptions of Aretz Texture."""

from enum import StrEnum


class AretzTextureError(Exception):
    """Base of every domain error."""


class UnparseableScoreError(AretzTextureError):
    """The source is missing or is not a MusicXML score."""


class UnsupportedScoreError(AretzTextureError):
    """The source parses but the core model cannot represent it."""


class GrandStaffMappingError(AretzTextureError):
    """The score is valid but cannot be placed on the grand staff of this slice."""

    def __init__(self, message: str, part_count: int) -> None:
        """Create the error.

        Args:
            message: What stops the grand staff from placing the score.
            part_count: The number of parts of the score that could not be placed.
        """
        super().__init__(message)
        self.part_count = part_count


class SilentPhraseError(AretzTextureError):
    """A phrase has no attack, so it has no plane and no textural configuration."""


class VoicingRefusal(StrEnum):
    """Why the reduction of this version cannot voice a phrase (spec 004, section 4.9)."""

    PLANE_COUNT = "plane_count"  # fewer than four planes
    INSTRUMENTAL_STRETCH = "instrumental_stretch"
    NO_VOCAL_MELODY = "no_vocal_melody"
    NO_VOCAL_OR_CONTINUO_BASS = "no_vocal_or_continuo_bass"


class UnsupportedTextureError(AretzTextureError):
    """A phrase has a texture that the reduction of this version cannot voice."""

    def __init__(
        self,
        message: str,
        phrase_number: int,
        plane_count: int,
        *,
        reason: VoicingRefusal = VoicingRefusal.PLANE_COUNT,
    ) -> None:
        """Create the error.

        Args:
            message: What stops the voicing, naming the phrase.
            phrase_number: The first phrase that cannot be voiced, starting at 1.
            plane_count: The planes of that phrase in the textural tree.
            reason: Why the phrase cannot be voiced.
        """
        super().__init__(message)
        self.phrase_number = phrase_number
        self.plane_count = plane_count
        self.reason = reason
