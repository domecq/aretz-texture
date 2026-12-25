"""Criterion 15: one line per phrase of more than four planes, and the committed file."""

from pathlib import Path

import pytest
from tests.analysis.ensemble_scores import ensemble, held
from tests.analysis.harmony_scores import line
from tests.corpus_scores import distinct_corpus_chorales

from aretz_texture.analysis.settings import TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.score import Score
from aretz_texture.eval.plane_roles import corpus_plane_role_lines, plane_role_lines

EXPECTED_FILE = Path(__file__).parent / "expected_plane_roles.txt"
FIRST_DIFFERENCES_REPORTED = 5


def lines_of(score: Score) -> tuple[str, ...]:
    return plane_role_lines("synthetic", score, analyze_texture(score, TexturalAnalysisSettings()))


def test_a_phrase_of_at_most_four_planes_has_no_line() -> None:
    score = ensemble(("Soprano", held("G5")), ("Bass", held("C3")))

    assert lines_of(score) == ()


def test_a_line_names_each_plane_with_its_streams_and_rule_and_marks_supporting_ones() -> None:
    score = ensemble(
        ("Cornet", held("G5")),
        ("Soprano", held("G5")),
        ("Alto", held("E5")),
        ("Tenor", held("D4")),
        ("Oboe", line(("B3", 4), ("A3", 4))),
        ("Bass", held("C3")),
        ("Timpani", held("C3")),
    )

    (only_line,) = lines_of(score)

    assert only_line == (
        "synthetic: phrase 1, bars 1 to 2: "
        "melody Soprano (part 2, voice 1) + Cornet (part 1, voice 1) (supporting) "
        "by vocal soprano | "
        "inner line Alto (part 3, voice 1) by vocal line | "
        "inner line Tenor (part 4, voice 1) by vocal line | "
        "harmonic filler Oboe (part 5, voice 1) by instrumental plane | "
        "bass Bass (part 6, voice 1) + Timpani (part 7, voice 1) (percussion) by vocal bass"
    )


def test_the_instrumental_stretches_end_the_line() -> None:
    score = ensemble(
        ("Violin", line(*(("A5", 1), ("F5", 1)) * 4)),
        ("Soprano", line(("G5", 2), (None, 2), ("G5", 4))),
        ("Alto", held("E4")),
        ("Tenor", held("D4")),
        ("Bass", held("C3")),
    )

    (only_line,) = lines_of(score)

    assert only_line.endswith(" | instrumental stretch: bar 1 to bar 1")


@pytest.mark.slow
def test_the_role_lines_of_the_corpus_are_the_committed_file() -> None:
    current = corpus_plane_role_lines(TexturalAnalysisSettings())
    expected = EXPECTED_FILE.read_text(encoding="utf-8").splitlines()

    differing = [
        f"committed: {before}\ncurrent:   {after}"
        for before, after in zip(expected, current, strict=False)
        if before != after
    ]
    assert not differing, "\n".join(differing[:FIRST_DIFFERENCES_REPORTED])
    assert len(current) == len(expected)


def test_the_committed_file_names_the_17_chorales_with_more_than_four_planes() -> None:
    lines = EXPECTED_FILE.read_text(encoding="utf-8").splitlines()

    identifiers = tuple(dict.fromkeys(text.split(": ", maxsplit=1)[0] for text in lines))

    assert len(identifiers) == 17
    assert set(identifiers) <= set(distinct_corpus_chorales())
