"""Criterion 15: one level 1 event per window, with its reading."""

from fractions import Fraction

from tests.analysis.harmony_scores import line
from tests.core_builders import event, part_of, score_of

from aretz_texture.analysis.chords import identify_chord
from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.harmony import analyze_harmony, analyze_surface_harmony
from aretz_texture.analysis.settings import (
    HarmonicAnalysisSettings,
    KeySettings,
    NonChordToneSettings,
    TexturalAnalysisSettings,
)
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import (
    ChordIdentity,
    GranularityLevel,
    HarmonicEvent,
    UnidentifiedSonority,
)
from aretz_texture.core.roman_numerals import roman_numeral
from aretz_texture.core.score import KeySignatureChange, Score


def events_of(score: Score) -> tuple[HarmonicEvent, ...]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return analyze_surface_harmony(score, texture, NonChordToneSettings())


def dominant_seventh_then_tonic() -> Score:
    """Return G7 over B3 for a bar, then C major over C3 for a bar, in four parts."""
    return score_of(
        part_of(line(("G4", 4), ("E5", 4))),
        part_of(line(("F4", 4), ("G4", 4))),
        part_of(line(("D4", 4), ("C4", 4))),
        part_of(line(("B3", 4), ("C3", 4))),
    )


def test_every_window_gives_one_surface_event_with_that_window_as_its_only_one() -> None:
    score = dominant_seventh_then_tonic()
    texture = analyze_texture(score, TexturalAnalysisSettings())
    windows = segment_harmony(score, texture, NonChordToneSettings())

    events = analyze_surface_harmony(score, texture, NonChordToneSettings())

    assert [event.windows for event in events] == [(window,) for window in windows]
    assert [event.span for event in events] == [window.span for window in windows]
    assert all(event.level is GranularityLevel.SURFACE and not event.children for event in events)


def test_the_reading_of_an_event_is_the_identification_of_its_window() -> None:
    events = events_of(dominant_seventh_then_tonic())

    assert [identify_chord(event.windows[0]) for event in events] == [
        event.reading for event in events
    ]


def test_the_first_event_of_the_dominant_seventh_in_first_inversion_is_g7_over_b() -> None:
    first = events_of(dominant_seventh_then_tonic())[0]

    assert isinstance(first.reading, ChordIdentity)
    assert first.reading.symbol() == "G7/B"


def test_a_window_outside_the_vocabulary_is_a_reading_and_does_not_stop_the_analysis() -> None:
    score = score_of(
        part_of([event(0, 4, "C4")]),
        part_of([event(0, 4, "C#4")]),
        part_of(line(("C3", 2), ("C3", 2))),
    )

    (only,) = events_of(score)

    assert isinstance(only.reading, UnidentifiedSonority)


type Chord = tuple[str, str, str, str]  # soprano, alto, tenor, bass

CLOSING_TONIC: Chord = ("E5", "G4", "C4", "C3")


def chorale(*phrases: tuple[Chord, ...], sharps: int = 0) -> Score:
    """Return four parts with a chord per quarter and a fermata ending every phrase."""
    chords = [
        (chord, index == len(phrase) - 1)
        for phrase in phrases
        for index, chord in enumerate(phrase)
    ]
    signature = [KeySignatureChange(onset=Fraction(0), sharps=sharps)]
    parts = [
        part_of(
            [
                event(onset, 1, chord[voice], fermata=closes)
                for onset, (chord, closes) in enumerate(chords)
            ],
            key_signatures=signature,
        )
        for voice in range(4)
    ]
    return score_of(*parts, bar_durations=(4,) * ((len(chords) + 3) // 4))


DEFAULT_SETTINGS = HarmonicAnalysisSettings()


def keys_and_numerals(
    score: Score, settings: HarmonicAnalysisSettings = DEFAULT_SETTINGS
) -> list[tuple[str, list[str]]]:
    """Return the key of each phrase in words with the Roman numerals of its level 2 events."""
    texture = analyze_texture(score, TexturalAnalysisSettings())
    analysis = analyze_harmony(score, texture, settings)
    return [
        (
            phrase.key.words(),
            [
                roman_numeral(event.reading, phrase.key).figure
                for event in phrase.events
                if isinstance(event.reading, ChordIdentity)
            ],
        )
        for phrase in analysis.phrases
    ]


E_MAJOR_LEANING: tuple[Chord, ...] = (
    ("B4", "E4", "B3", "G#3"),
    ("A4", "E4", "C#4", "A3"),
    ("B4", "E4", "G#3", "E3"),
    ("A4", "E4", "C#4", "A3"),
)


def test_without_the_cadence_the_phrase_leaning_to_the_dominant_reads_its_key() -> None:
    settings = HarmonicAnalysisSettings(keys=KeySettings(cadence_limits_key=False))

    ((key, _),) = keys_and_numerals(chorale(E_MAJOR_LEANING, sharps=3), settings)

    assert key == "E major"


def test_the_final_chord_makes_that_phrase_cadence_in_a_major() -> None:
    assert keys_and_numerals(chorale(E_MAJOR_LEANING, sharps=3)) == [
        ("A major", ["V6", "I", "V", "I"])
    ]


def test_a_picardy_third_closes_a_minor_phrase_on_i() -> None:
    phrase: tuple[Chord, ...] = (
        ("F#4", "C#4", "A3", "F#3"),
        ("G#4", "E#4", "C#4", "C#3"),
        ("F#4", "C#4", "A#3", "F#3"),
    )

    ((key, numerals),) = keys_and_numerals(chorale(phrase, sharps=3))

    assert (key, numerals[-1]) == ("f# minor", "I")


def test_a_half_cadence_keeps_the_key_of_a_phrase_that_is_not_the_last() -> None:
    phrase: tuple[Chord, ...] = (
        ("E5", "G4", "C4", "C3"),
        ("F5", "A4", "C4", "F3"),
        ("E5", "G4", "C4", "C3"),
        ("D5", "A4", "F#4", "D3"),
        ("D5", "B4", "G4", "G3"),
    )

    keys = [key for key, _ in keys_and_numerals(chorale(phrase, (CLOSING_TONIC,)))]

    assert keys == ["C major", "C major"]


def test_a_phrase_ending_on_a_dominant_seventh_keeps_the_key_of_its_notes() -> None:
    phrase: tuple[Chord, ...] = (
        ("E5", "G4", "C4", "C3"),
        ("F5", "A4", "C4", "F3"),
        ("F5", "B4", "D4", "G3"),
    )

    keys = [key for key, _ in keys_and_numerals(chorale(phrase, (CLOSING_TONIC,)))]

    assert keys == ["C major", "C major"]
