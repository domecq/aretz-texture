"""Roman numerals: the name of a chord by its degree in a local key (ADR 0007, reading 10)."""

from pydantic import BaseModel, ConfigDict

from aretz_texture.core.harmony import (
    SEVENTH_CHORD_QUALITIES,
    ChordIdentity,
    ChordQuality,
    LocalKey,
    Mode,
    PitchName,
)
from aretz_texture.core.notation import SEMITONES_OF_STEP, SEMITONES_PER_OCTAVE, STEP_NAMES

# Semitones above the tonic of each degree of the reference scales: the major scale in major,
# the natural minor scale in minor (ADR 0007, reading 10).
MAJOR_SCALE_SEMITONES = (0, 2, 4, 5, 7, 9, 11)
NATURAL_MINOR_SCALE_SEMITONES = (0, 2, 3, 5, 7, 8, 10)
SEVENTH_DEGREE = 7
RAISED_SEVENTH_SEMITONES = 11  # the leading tone of the harmonic minor, which takes no accidental
NUMERAL_LETTERS = ("I", "II", "III", "IV", "V", "VI", "VII")

# Uppercase numerals: major, augmented, dominant seventh, major seventh (ADR 0007, reading 10).
UPPERCASE_QUALITIES = frozenset(
    {
        ChordQuality.MAJOR,
        ChordQuality.AUGMENTED,
        ChordQuality.DOMINANT_SEVENTH,
        ChordQuality.MAJOR_SEVENTH,
        ChordQuality.AUGMENTED_MAJOR_SEVENTH,
    }
)
# The mark after the numeral; for a seventh chord it includes the 7 that the figure replaces.
TRIAD_MARKS = {
    ChordQuality.MAJOR: "",
    ChordQuality.MINOR: "",
    ChordQuality.DIMINISHED: "°",
    ChordQuality.AUGMENTED: "+",
}
SEVENTH_MARKS = {
    ChordQuality.DOMINANT_SEVENTH: "",
    ChordQuality.MINOR_SEVENTH: "",
    ChordQuality.MAJOR_SEVENTH: "M",
    ChordQuality.HALF_DIMINISHED_SEVENTH: "ø",
    ChordQuality.DIMINISHED_SEVENTH: "°",
    ChordQuality.AUGMENTED_MAJOR_SEVENTH: "+M",
}
TRIAD_FIGURES = ("", "6", "64")
SEVENTH_FIGURES = ("7", "65", "43", "42")


class RomanNumeral(BaseModel):
    """A chord named by its degree in a key."""

    model_config = ConfigDict(frozen=True)

    degree: int  # 1 to 7, letter distance from the tonic plus one
    figure: str  # "V65", "bII6", "viiø7"; the key label is added by the marks


def roman_numeral(chord: ChordIdentity, key: LocalKey) -> RomanNumeral:
    """Name a chord by its degree in a key, with accidental, case, mark and inversion figure.

    The degree comes from the letter distance between tonic and root; an accidental from the
    root's distance in semitones against the reference scale (ADR 0007, reading 10).

    Args:
        chord: The identified chord.
        key: The local key of its phrase.

    Returns:
        The degree and the figure, such as `V65` for G7/B in C major.
    """
    degree = (STEP_NAMES.index(chord.root.step) - STEP_NAMES.index(key.tonic.step)) % 7 + 1
    numeral = NUMERAL_LETTERS[degree - 1]
    if chord.quality not in UPPERCASE_QUALITIES:
        numeral = numeral.lower()
    is_seventh = chord.quality in SEVENTH_CHORD_QUALITIES
    marks = SEVENTH_MARKS if is_seventh else TRIAD_MARKS
    figures = SEVENTH_FIGURES if is_seventh else TRIAD_FIGURES
    figure = (
        _accidental(chord.root, key, degree)
        + numeral
        + marks[chord.quality]
        + figures[chord.inversion]
    )
    return RomanNumeral(degree=degree, figure=figure)


def _accidental(root: PitchName, key: LocalKey, degree: int) -> str:
    scale = MAJOR_SCALE_SEMITONES if key.mode is Mode.MAJOR else NATURAL_MINOR_SCALE_SEMITONES
    root_semitones = (SEMITONES_OF_STEP[root.step] + root.alter) % SEMITONES_PER_OCTAVE
    tonic_semitones = (SEMITONES_OF_STEP[key.tonic.step] + key.tonic.alter) % SEMITONES_PER_OCTAVE
    offset = (root_semitones - tonic_semitones) % SEMITONES_PER_OCTAVE
    if key.mode is Mode.MINOR and degree == SEVENTH_DEGREE and offset == RAISED_SEVENTH_SEMITONES:
        return ""
    difference = (offset - scale[degree - 1] + 6) % SEMITONES_PER_OCTAVE - 6
    return "#" * difference if difference > 0 else "b" * -difference
