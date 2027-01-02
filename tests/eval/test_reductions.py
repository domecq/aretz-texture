"""Criterion 16: one line per phrase, and the committed file of the whole corpus."""

from fractions import Fraction
from pathlib import Path

import pytest
from tests.analysis.ensemble_scores import ensemble, held
from tests.analysis.harmony_scores import line
from tests.core_builders import event, part_of, score_of
from tests.corpus_scores import corpus_score, corpus_texture

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.eval.reductions import corpus_reduction_lines, reduction_lines
from aretz_texture.ingest.sources import list_distinct_corpus_chorales

EXPECTED_FILE = Path(__file__).parent / "expected_reductions.txt"
PHRASE_COUNT = 2143
NOT_VOICED_COUNT = 4
FIRST_DIFFERENCES_REPORTED = 5
SETTINGS = HarmonicAnalysisSettings()


def synthetic_lines(score: Score) -> tuple[str, ...]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    analysis = analyze_harmony(score, texture, SETTINGS)
    return reduction_lines("synthetic", score, analysis, texture)


def phrase_line(score: Score) -> str:
    """Return the line of the only phrase of a synthetic score."""
    return synthetic_lines(score)[0]


def corpus_lines(identifier: str) -> tuple[str, ...]:
    score, texture = corpus_score(identifier), corpus_texture(identifier)
    return reduction_lines(identifier, score, analyze_harmony(score, texture, SETTINGS), texture)


def test_a_chord_on_the_beat_is_written_as_bar_dot_tactus_and_its_symbol() -> None:
    score = score_of(
        part_of(line(("G4", 2), ("A4", 2))),
        part_of([event(0, 4, "E4")]),
        part_of([event(0, 4, "C3")]),
        bar_durations=(4,),
    )

    # The phrase ends on a minor triad, which puts it in a minor (ADR 0008).
    assert (
        phrase_line(score) == "synthetic: phrase 1, bars 1 to 1, a minor: 1.1 C III | 1.3 Am/C i6"
    )


def test_a_chord_off_the_beat_adds_the_quarter_lengths_after_the_tactus_onset() -> None:
    score = score_of(
        part_of(line(("G4", Fraction(3, 2)), ("A4", Fraction(5, 2)))),
        part_of([event(0, 4, "E4")]),
        part_of([event(0, 4, "C3")]),
        bar_durations=(4,),
    )

    assert (
        phrase_line(score)
        == "synthetic: phrase 1, bars 1 to 1, a minor: 1.1 C III | 1.2+1/2 Am/C i6"
    )


def test_an_unidentified_sonority_is_written_with_its_pitch_names() -> None:
    score = score_of(
        part_of([event(0, 4, "C4")]), part_of([event(0, 4, "C#4")]), bar_durations=(4,)
    )

    assert phrase_line(score) == "synthetic: phrase 1, bars 1 to 1, c# minor: 1.1 ?(C,C#) ?(C,C#)"


def test_bwv66_6_has_a_line_per_phrase_the_first_with_its_key_and_the_pickup_chord() -> None:
    lines = corpus_lines("bach/bwv66.6")

    assert len(lines) == 6
    assert lines[0].startswith(
        "bach/bwv66.6: phrase 1, bars 0 to 1, A major: 0.4 A I | 1.1 F#m vi | "
    )


def test_a_chord_and_its_inversion_are_one_level_2_chord_in_the_line() -> None:
    score = score_of(
        part_of(line(("G4", 2), ("G4", 2))),
        part_of(line(("E4", 2), ("C4", 2))),
        part_of(line(("C3", 2), ("E3", 2))),
        bar_durations=(4,),
    )

    assert phrase_line(score) == "synthetic: phrase 1, bars 1 to 1, C major: 1.1 C I"


def test_every_phrase_of_bwv66_6_names_its_key_in_words() -> None:
    # Criterion 38 of spec 003: the cadence of each phrase now limits its key.
    keys = [line.split(", ")[2].split(":")[0] for line in corpus_lines("bach/bwv66.6")]

    assert keys == ["A major", "A major", "f# minor", "A major", "f# minor", "f# minor"]


def test_a_chorale_with_four_planes_in_every_phrase_has_no_not_voiced_line() -> None:
    assert not any("not voiced" in line for line in corpus_lines("bach/bwv66.6"))


def test_a_chorale_of_five_planes_that_can_be_voiced_has_no_not_voiced_line() -> None:
    lines = corpus_lines("bach/bwv27.6")

    assert not any("not voiced" in line for line in lines)


@pytest.mark.parametrize(
    ("identifier", "reason"),
    [
        ("bach/bwv41.6", "phrase 3 has an instrumental stretch, bars 4 to 5"),
        ("bach/bwv248.9-1", "phrase 2 has an instrumental stretch, bars 2 to 4"),
    ],
)
def test_a_refused_chorale_ends_with_a_line_that_names_the_phrase_and_reason(
    identifier: str, reason: str
) -> None:
    lines = corpus_lines(identifier)

    assert lines[-1] == f"{identifier}: not voiced: {reason}"


@pytest.mark.parametrize(
    ("parts", "reason"),
    [
        (("Soprano", "Alto", "Bass"), "has 3 planes"),
        (("Violin", "Alto", "Tenor", "Oboe", "Bass"), "has no vocal soprano"),
        (("Soprano", "Alto", "Tenor", "Oboe", "Cello"), "has no vocal or continuo bass"),
    ],
)
def test_each_refusal_reason_has_its_words(parts: tuple[str, ...], reason: str) -> None:
    pitches = ["G5", "E5", "D4", "B3", "C3"]
    score = ensemble(*((name, held(pitch)) for name, pitch in zip(parts, pitches, strict=False)))

    assert synthetic_lines(score)[-1] == f"synthetic: not voiced: phrase 1 {reason}"


def committed_lines() -> list[str]:
    return EXPECTED_FILE.read_text(encoding="utf-8").splitlines()


@pytest.mark.slow
def test_the_reduction_lines_of_the_corpus_are_the_committed_file() -> None:
    current = corpus_reduction_lines(SETTINGS)
    expected = committed_lines()

    differing = [
        f"committed: {before}\ncurrent:   {after}"
        for before, after in zip(expected, current, strict=False)
        if before != after
    ]
    assert not differing, "\n".join(differing[:FIRST_DIFFERENCES_REPORTED])
    assert len(current) == len(expected)


def test_the_committed_file_has_a_line_per_phrase_and_one_per_chorale_not_voiced() -> None:
    lines = committed_lines()

    assert sum("not voiced" in line for line in lines) == NOT_VOICED_COUNT
    assert len(lines) == PHRASE_COUNT + NOT_VOICED_COUNT


def test_the_committed_file_names_the_350_distinct_chorales_in_the_order_of_the_listing() -> None:
    identifiers = [line.split(": ", maxsplit=1)[0] for line in committed_lines()]

    assert tuple(dict.fromkeys(identifiers)) == list_distinct_corpus_chorales()
