"""Spec 004, section 4.10 and criteria 28 and 29: the lines of the voiced chords."""

from pathlib import Path

import pytest
from tests.analysis.ensemble_scores import ensemble, held
from tests.analysis.harmony_scores import line
from tests.voicing.test_voice_reduction import choir, suspended_alto

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.eval.voicings import corpus_voicing_lines, voicing_lines

EXPECTED_FILE = Path(__file__).parent / "expected_voicings.txt"
FIRST_DIFFERENCES_REPORTED = 5
SETTINGS = HarmonicAnalysisSettings()


def lines_of(score: Score) -> tuple[str, ...]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return voicing_lines("synthetic", score, analyze_harmony(score, texture, SETTINGS), texture)


def test_a_line_names_the_chord_each_voice_with_its_stream_and_the_omissions() -> None:
    first = lines_of(choir(("Cornetto", "C5")))[0]

    assert first == (
        "synthetic: phrase 1, 1.1 D7: S D5 Soprano (part 1, voice 1) | "
        "A C5 Cornetto (part 5, voice 1) | T F#4 Alto (part 2, voice 1) | "
        "B D3 Bass (part 4, voice 1) | omits A"
    )


def test_a_resting_voice_says_rest() -> None:
    score = ensemble(
        ("Soprano", held("C5")),
        ("Alto", line((None, 4), ("E4", 4))),
        ("Tenor", held("G3")),
        ("Trumpet", line((None, 4), ("C4", 4))),
        ("Bass", line(*(("C3", 1),) * 8)),
        ("Timpani", line(*(("C2", 2),) * 4)),
    )

    first = lines_of(score)[0]

    assert "| T rest |" in first


def test_a_transferred_voice_names_its_source_pitch() -> None:
    score = choir(("Violin", "F5"), soprano="B4", alto="D4", tenor="G3")

    assert "A F4 Violin (part 5, voice 1) from F5 |" in lines_of(score)[0]


def test_the_tensions_of_a_voice_follow_it_with_their_position() -> None:
    lines = lines_of(suspended_alto())

    assert any("(F4 to E4 at 2.1)" in line_ for line_ in lines)


def test_a_phrase_of_four_planes_has_no_line() -> None:
    score = ensemble(
        ("Violin", held("G5")), ("Oboe", held("E5")), ("Viola", held("C4")), ("Cello", held("A2"))
    )

    assert lines_of(score) == ()


def test_a_score_that_cannot_be_voiced_has_no_line() -> None:
    score = ensemble(
        ("Violin", held("G5")),
        ("Alto", held("E5")),
        ("Tenor", held("D4")),
        ("Oboe", held("B3")),
        ("Bass", held("C3")),
    )

    assert lines_of(score) == ()


@pytest.mark.slow
def test_the_voicing_lines_of_the_corpus_are_the_committed_file() -> None:
    current = corpus_voicing_lines(SETTINGS)
    expected = EXPECTED_FILE.read_text(encoding="utf-8").splitlines()

    differing = [
        f"committed: {before}\ncurrent:   {after}"
        for before, after in zip(expected, current, strict=False)
        if before != after
    ]
    assert not differing, "\n".join(differing[:FIRST_DIFFERENCES_REPORTED])
    assert len(current) == len(expected)
