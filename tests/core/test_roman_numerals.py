"""Criteria 25 and 26: Roman numerals from a chord and a local key."""

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st
from tests.chord_strategies import SpelledChord, pitch_names, spelled_chords

from aretz_texture.core.harmony import ChordIdentity, ChordQuality, LocalKey, Mode, PitchName
from aretz_texture.core.roman_numerals import RomanNumeral, roman_numeral

MAJOR, MINOR = ChordQuality.MAJOR, ChordQuality.MINOR


def name(text: str) -> PitchName:
    alter = {"#": 1, "b": -1}.get(text[1:2], 0)
    return PitchName(step=text[0], alter=alter)  # pyright: ignore[reportArgumentType]


def chord(
    root: str, quality: ChordQuality, inversion: int = 0, bass: str | None = None
) -> ChordIdentity:
    return ChordIdentity(
        root=name(root), quality=quality, bass=name(bass or root), inversion=inversion
    )


def key(text: str, mode: Mode) -> LocalKey:
    return LocalKey(tonic=name(text), mode=mode)


C_MAJOR = key("C", Mode.MAJOR)
A_MINOR = key("A", Mode.MINOR)


def test_a_dominant_seventh_over_its_third_in_c_major_is_v65() -> None:
    assert roman_numeral(
        chord("G", ChordQuality.DOMINANT_SEVENTH, 1, "B"), C_MAJOR
    ) == RomanNumeral(degree=5, figure="V65")


@pytest.mark.parametrize(
    ("root", "quality", "inversion", "expected"),
    [
        ("C", MAJOR, 0, "I"),
        ("D", MINOR, 0, "ii"),
        ("E", MINOR, 0, "iii"),
        ("F", MAJOR, 0, "IV"),
        ("G", MAJOR, 0, "V"),
        ("A", MINOR, 0, "vi"),
        ("B", ChordQuality.DIMINISHED, 0, "vii°"),
        ("C", ChordQuality.MAJOR_SEVENTH, 0, "IM7"),
        ("G", ChordQuality.DOMINANT_SEVENTH, 3, "V42"),
        ("C", MAJOR, 2, "I64"),
        ("C", MAJOR, 1, "I6"),
        ("B", ChordQuality.HALF_DIMINISHED_SEVENTH, 0, "viiø7"),
        ("B", ChordQuality.DIMINISHED_SEVENTH, 2, "vii°43"),
        ("C", ChordQuality.AUGMENTED_MAJOR_SEVENTH, 0, "I+M7"),
        ("E", ChordQuality.AUGMENTED, 1, "III+6"),
        ("D", ChordQuality.MINOR_SEVENTH, 1, "ii65"),
        ("C", ChordQuality.MAJOR_SEVENTH, 1, "IM65"),
    ],
)
def test_figures_in_c_major(
    root: str, quality: ChordQuality, inversion: int, expected: str
) -> None:
    assert roman_numeral(chord(root, quality, inversion), C_MAJOR).figure == expected


@pytest.mark.parametrize(
    ("root", "quality", "expected"),
    [
        ("A", MINOR, "i"),
        ("B", ChordQuality.DIMINISHED, "ii°"),
        ("C", MAJOR, "III"),
        ("D", MINOR, "iv"),
        ("E", MAJOR, "V"),
        ("F", MAJOR, "VI"),
        ("G#", ChordQuality.DIMINISHED, "vii°"),
        ("G", MAJOR, "VII"),
        ("D#", ChordQuality.DIMINISHED_SEVENTH, "#iv°7"),
        ("G#", ChordQuality.DIMINISHED_SEVENTH, "vii°7"),
    ],
)
def test_figures_in_a_minor(root: str, quality: ChordQuality, expected: str) -> None:
    assert roman_numeral(chord(root, quality), A_MINOR).figure == expected


def test_a_neapolitan_sixth_in_a_minor_is_bii6() -> None:
    assert roman_numeral(chord("Bb", MAJOR, 1, "D"), A_MINOR) == RomanNumeral(
        degree=2, figure="bII6"
    )


def test_a_root_outside_the_scale_takes_an_accidental_in_major() -> None:
    assert roman_numeral(chord("F#", ChordQuality.DIMINISHED), C_MAJOR).figure == "#iv°"


def test_the_degree_comes_from_the_letter_distance_not_the_semitones() -> None:
    result = roman_numeral(chord("G#", MAJOR), key("F#", Mode.MINOR))

    assert result.degree == 2


def test_the_key_label_of_major_and_minor_keys() -> None:
    assert key("A", Mode.MAJOR).label() == "A:"
    assert key("F#", Mode.MINOR).label() == "f#:"
    assert key("B", Mode.MINOR).label() == "b:"


def test_the_key_in_words() -> None:
    assert key("F#", Mode.MINOR).words() == "f# minor"
    assert key("Bb", Mode.MAJOR).words() == "Bb major"


STEPS = "CDEFGAB"
SEMITONES_OF_LETTER = (0, 2, 4, 5, 7, 9, 11)


def transposed(pitch_name: PitchName, letters: int, semitones: int) -> PitchName:
    """Move a name up by letters and semitones, spelled by the new letter."""
    index = (STEPS.index(pitch_name.step) + letters) % 7
    pitch_class = SEMITONES_OF_LETTER[STEPS.index(pitch_name.step)] + pitch_name.alter + semitones
    alter = (pitch_class - SEMITONES_OF_LETTER[index] + 6) % 12 - 6
    assume(abs(alter) <= 1)
    return PitchName(step=STEPS[index], alter=alter)  # pyright: ignore[reportArgumentType]


@given(
    spelled_chords(),
    pitch_names(),
    st.sampled_from(list(Mode)),
    st.integers(min_value=0, max_value=6),
    st.integers(min_value=0, max_value=11),
)
def test_numerals_do_not_change_when_chord_and_key_are_transposed_together(
    spelled: SpelledChord, tonic: PitchName, mode: Mode, letters: int, semitones: int
) -> None:
    assume(abs(tonic.alter) <= 1)
    identity = spelled.identity
    moved = ChordIdentity(
        root=transposed(identity.root, letters, semitones),
        quality=identity.quality,
        bass=transposed(identity.bass, letters, semitones),
        inversion=identity.inversion,
    )

    before = roman_numeral(identity, LocalKey(tonic=tonic, mode=mode))
    after = roman_numeral(moved, LocalKey(tonic=transposed(tonic, letters, semitones), mode=mode))

    assert before == after
