"""Spec 005, section 3.8: one line per phrase with a tension or a color tone."""

from pathlib import Path

import pytest
from tests.analysis.harmony_scores import line
from tests.analysis.tension_scores import BEAT, cadential_four_three, falling_c
from tests.core_builders import part_of, score_of
from tests.corpus_scores import corpus_score, corpus_texture, distinct_corpus_chorales

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.eval.tensions import corpus_tension_lines, tension_lines

EXPECTED_FILE = Path(__file__).parent / "expected_tensions.txt"
FIRST_DIFFERENCES_REPORTED = 5


def lines_of(score: Score) -> tuple[str, ...]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return tension_lines(
        "synthetic", score, segment_harmony(score, texture, NonChordToneSettings())
    )


def test_a_tension_is_written_with_its_beat_stream_dissonance_resolution_and_kind() -> None:
    assert lines_of(cadential_four_three(prepared=True)) == (
        "synthetic: phrase 1: 2.1 unnamed (part 1, voice 1) G4 to F#4 suspension",
    )


def test_a_color_tone_is_written_with_the_rule_that_kept_it() -> None:
    score = falling_c(BEAT + 1, ("C3", "D3"), ("E4", "F4"), ("G4", "A4"))

    assert lines_of(score) == (
        "synthetic: phrase 1: 2.1 unnamed (part 1, voice 1) C4 color chord member",
    )


def test_a_phrase_without_tensions_nor_color_tones_has_no_line() -> None:
    score = score_of(part_of(line(("C4", 4))), bar_durations=(4,))

    assert lines_of(score) == ()


def test_the_tensions_of_bwv66_6_are_listed_by_phrase() -> None:
    # Spec 005, criterion 16: the double suspension of bar 8 among them.
    score, texture = corpus_score("bach/bwv66.6"), corpus_texture("bach/bwv66.6")
    windows = segment_harmony(score, texture, NonChordToneSettings())

    lines = tension_lines("bach/bwv66.6", score, windows)

    assert lines[0] == "bach/bwv66.6: phrase 4: 4.1 Alto (part 2, voice 1) F#4 to E4 suspension"
    assert lines[-1].startswith(
        "bach/bwv66.6: phrase 6: 8.3 Alto (part 2, voice 1) E4 to D4 suspension | "
        "8.3 Tenor (part 3, voice 1) C#4 to B3 suspension | "
    )


@pytest.mark.slow
def test_the_tension_lines_of_the_corpus_are_the_committed_file() -> None:
    current = corpus_tension_lines(NonChordToneSettings())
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

    assert named == tuple(name for name in distinct_corpus_chorales() if name in named)
