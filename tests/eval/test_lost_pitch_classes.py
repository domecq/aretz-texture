"""Spec 005, slice 005a: the guard that lists the strong pitch classes the reading loses."""

from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import ValidationError
from tests.analysis.ensemble_scores import ensemble
from tests.analysis.harmony_scores import line, suspension_score, tied_alto
from tests.core_builders import event, part_of, score_of
from tests.corpus_scores import corpus_score, corpus_texture, distinct_corpus_chorales

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.notation import TieType
from aretz_texture.core.score import Score
from aretz_texture.eval.lost_pitch_classes import (
    LostPitchClassSettings,
    corpus_lost_pitch_class_lines,
    lost_pitch_class_lines,
)

EXPECTED_FILE = Path(__file__).parent / "expected_lost_pitch_classes.txt"
FIRST_DIFFERENCES_REPORTED = 5
EIGHTH = Fraction(1, 2)
SIXTEENTH = Fraction(1, 4)


def strong_lines(score: Score) -> tuple[str, ...]:
    """Write the lines against no window at all, so every strong pitch class is listed."""
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return lost_pitch_class_lines("synthetic", score, texture, (), LostPitchClassSettings())


def lines_of(score: Score) -> tuple[str, ...]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    windows = segment_harmony(score, texture, NonChordToneSettings())
    return lost_pitch_class_lines("synthetic", score, texture, windows, LostPitchClassSettings())


def corpus_lines(identifier: str) -> tuple[str, ...]:
    score, texture = corpus_score(identifier), corpus_texture(identifier)
    windows = segment_harmony(score, texture, NonChordToneSettings())
    return lost_pitch_class_lines(identifier, score, texture, windows, LostPitchClassSettings())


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
        "synthetic: phrase 1, 1.1 C: Soprano (part 1, voice 1) C5 no window",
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
        "synthetic: phrase 1, 1.1 C: Soprano (part 1, voice 1) C5 no window",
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
        "synthetic: phrase 1, 1.1 C: Soprano (part 2, voice 1) C5 no window; "
        "Alto (part 1, voice 1) C4 no window",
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


def test_the_chord_tones_of_the_window_give_no_line() -> None:
    score = ensemble(
        ("Soprano", line(("G4", 4))),
        ("Alto", line(("E4", 4))),
        ("Bass", line(("C3", 4))),
        bars=1,
    )

    assert lines_of(score) == ()


def test_the_dissonance_of_a_tension_is_taken() -> None:
    score = suspension_score(tied_alto("B3", Fraction(9, 2)))

    assert lines_of(score) == ()


def test_a_suspension_of_a_supporting_stream_is_listed_with_its_own_reason() -> None:
    oboe = [
        event(3, 1, "C5", tie=TieType.START),
        event(4, EIGHTH, "C5", tie=TieType.STOP),
        event(Fraction(9, 2), Fraction(7, 2), "B4"),
    ]
    score = ensemble(
        ("Soprano", line(("G5", 4), ("G5", 4))),
        ("Alto", line(("E4", 4), ("D4", 4))),
        ("Tenor", line(("C4", 4), ("B3", 4))),
        ("Oboe", oboe),
        ("Bass", line(("C3", 4), ("G2", 4))),
    )

    assert lines_of(score) == (
        "synthetic: phrase 1, 2.1 C: Oboe (part 4, voice 1) C5 "
        "suspension of a supporting stream, judged by spec 004",
    )


def test_a_kind_is_written_with_spaces() -> None:
    score = ensemble(
        ("Soprano", line(("G5", 4))),
        ("Alto", line(("E5", 4))),
        ("Tenor", line(("D4", 4))),
        ("Oboe", line((None, 1), ("F#4", EIGHTH))),
        ("Bass", line(("C3", 4))),
        bars=1,
    )

    assert lines_of(score) == (
        "synthetic: phrase 1, 1.2 F#: Oboe (part 4, voice 1) F#4 supporting ornament",
    )


def test_bwv66_6_loses_no_strong_pitch_class() -> None:
    # Spec 005, criterion 16: its suspensions are tensions, so none is lost.
    assert corpus_lines("bach/bwv66.6") == ()


def test_bwv252_keeps_the_g_of_bar_4_beat_1() -> None:
    # Spec 004, section 4.4 as amended: the time of the alto's G counts for the horn's.
    lines = corpus_lines("bach/bwv252")

    assert not [text for text in lines if text.startswith("bach/bwv252: phrase 2, 4.1 G:")]


@pytest.mark.slow
def test_the_lost_pitch_class_lines_of_the_corpus_are_the_committed_file() -> None:
    current = corpus_lost_pitch_class_lines(LostPitchClassSettings())
    expected = EXPECTED_FILE.read_text(encoding="utf-8").splitlines()

    differing = [
        f"committed: {before}\ncurrent:   {after}"
        for before, after in zip(expected, current, strict=False)
        if before != after
    ]
    assert not differing, "\n".join(differing[:FIRST_DIFFERENCES_REPORTED])
    assert len(current) == len(expected)


def test_the_committed_file_names_only_distinct_chorales_in_the_order_of_the_listing() -> None:
    lines = EXPECTED_FILE.read_text(encoding="utf-8").splitlines()
    named = tuple(dict.fromkeys(text.split(": ", maxsplit=1)[0] for text in lines))

    listed = tuple(name for name in distinct_corpus_chorales() if name in named)

    assert named == listed


def test_a_note_at_a_beat_no_window_holds_is_not_called_a_chord_tone() -> None:
    # BWV 41.6, bar 4, beat 4: instruments alone, none of them a chord tone, open no window.
    score = ensemble(("Soprano", line(("C5", 1))), bars=1)

    assert strong_lines(score) == (
        "synthetic: phrase 1, 1.1 C: Soprano (part 1, voice 1) C5 no window",
    )


def test_a_phrase_that_starts_between_beats_has_no_strong_pitch_class_there() -> None:
    soprano = [event(0, Fraction(3, 2), "C5", fermata=True), event(Fraction(3, 2), EIGHTH, "F5")]
    score = score_of(part_of(soprano, name="Soprano"), bar_durations=(4,))

    assert not any(" F:" in text for text in strong_lines(score))
