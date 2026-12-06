"""Criterion 28, core side: which marks the selection of chord names gives."""

from fractions import Fraction

import pytest
from tests.core_builders import harmonic_window

from aretz_texture.analysis.chords import identify_chord
from aretz_texture.analysis.harmony import merge_harmonic_rhythm
from aretz_texture.core.harmony import (
    GranularityLevel,
    HarmonicAnalysis,
    HarmonicEvent,
    LocalKey,
    Mode,
    PhraseHarmony,
    PitchName,
)
from aretz_texture.core.reduction import (
    ChordNameSelection,
    ChordSymbolMark,
    RomanNumeralMark,
    chord_name_marks,
)
from aretz_texture.core.texture import Phrase, PhraseClosing, TimeSpan


def surface(pitches: tuple[str, ...], onset: int, end: int, phrase_number: int) -> HarmonicEvent:
    window = harmonic_window(pitches, onset, end, phrase_number)
    return HarmonicEvent(
        level=GranularityLevel.SURFACE,
        span=window.span,
        reading=identify_chord(window),
        windows=(window,),
        children=(),
    )


def key(step: str, mode: Mode, alter: int = 0) -> LocalKey:
    return LocalKey(tonic=PitchName.model_validate({"step": step, "alter": alter}), mode=mode)


def phrase_harmony(
    number: int, onset: int, end: int, local_key: LocalKey, *events: HarmonicEvent
) -> PhraseHarmony:
    phrase = Phrase(
        number=number,
        span=TimeSpan(onset=Fraction(onset), end=Fraction(end)),
        first_bar_number=number,
        last_bar_number=number,
        closing=PhraseClosing.FERMATA,
    )
    return PhraseHarmony(phrase=phrase, key=local_key, events=merge_harmonic_rhythm(events))


C_MAJOR = ("G4", "E4", "C4")
C_FIRST_INVERSION = ("G4", "C4", "E3")
G_MAJOR = ("G4", "D4", "B3", "G3")
G_SEVENTH_OVER_THIRD = ("F4", "D4", "G3", "B2")
UNIDENTIFIED = ("D4", "A3")


def analysis_with_two_phrases(second_key: LocalKey) -> HarmonicAnalysis:
    return HarmonicAnalysis(
        phrases=(
            phrase_harmony(
                1,
                0,
                3,
                key("C", Mode.MAJOR),
                surface(C_MAJOR, 0, 1, 1),
                surface(C_FIRST_INVERSION, 1, 2, 1),
                surface(G_SEVENTH_OVER_THIRD, 2, 3, 1),
            ),
            phrase_harmony(
                2, 3, 5, second_key, surface(G_MAJOR, 3, 4, 2), surface(UNIDENTIFIED, 4, 5, 2)
            ),
        )
    )


def texts(marks: tuple[ChordSymbolMark | RomanNumeralMark, ...]) -> list[tuple[Fraction, str]]:
    return [(mark.onset, mark.text) for mark in marks if isinstance(mark, RomanNumeralMark)]


def test_level_2_roman_marks_merge_inversions_and_carry_the_key_label_of_the_first_phrase() -> None:
    marks = chord_name_marks(
        analysis_with_two_phrases(key("C", Mode.MAJOR)),
        GranularityLevel.HARMONIC_RHYTHM,
        ChordNameSelection.ROMAN,
    )

    assert texts(marks)[:2] == [(Fraction(0), "C: I"), (Fraction(2), "V65")]


def test_level_1_roman_marks_name_every_surface_event() -> None:
    marks = chord_name_marks(
        analysis_with_two_phrases(key("C", Mode.MAJOR)),
        GranularityLevel.SURFACE,
        ChordNameSelection.ROMAN,
    )

    assert [text for _, text in texts(marks)][:3] == ["C: I", "I6", "V65"]


def test_the_key_label_is_repeated_only_when_the_key_changes() -> None:
    same = chord_name_marks(
        analysis_with_two_phrases(key("C", Mode.MAJOR)),
        GranularityLevel.HARMONIC_RHYTHM,
        ChordNameSelection.ROMAN,
    )
    changed = chord_name_marks(
        analysis_with_two_phrases(key("G", Mode.MAJOR)),
        GranularityLevel.HARMONIC_RHYTHM,
        ChordNameSelection.ROMAN,
    )

    assert texts(same)[2][1] == "V"
    assert texts(changed)[2][1] == "G: I"


def test_an_unidentified_sonority_is_a_question_mark() -> None:
    marks = chord_name_marks(
        analysis_with_two_phrases(key("C", Mode.MAJOR)),
        GranularityLevel.HARMONIC_RHYTHM,
        ChordNameSelection.ROMAN,
    )

    assert texts(marks)[3] == (Fraction(4), "?")


@pytest.mark.parametrize(
    ("selection", "symbols", "numerals"),
    [
        (ChordNameSelection.SYMBOLS, 3, 0),
        (ChordNameSelection.ROMAN, 0, 4),
        (ChordNameSelection.BOTH, 3, 4),
        (ChordNameSelection.NONE, 0, 0),
    ],
)
def test_the_selection_decides_which_kinds_of_mark_are_given(
    selection: ChordNameSelection, symbols: int, numerals: int
) -> None:
    marks = chord_name_marks(
        analysis_with_two_phrases(key("C", Mode.MAJOR)), GranularityLevel.HARMONIC_RHYTHM, selection
    )

    assert sum(isinstance(mark, ChordSymbolMark) for mark in marks) == symbols
    assert sum(isinstance(mark, RomanNumeralMark) for mark in marks) == numerals
