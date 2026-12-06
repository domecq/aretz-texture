"""Spec 003, reduce command: title, subtitle and composer of the written piano score."""

from pathlib import Path

from tests.core_builders import event, part_of, score_of

from aretz_texture.core.grand_staff import PIANO_LAYOUT
from aretz_texture.core.score import Score, ScoreHeading
from aretz_texture.render.piano_score import write_piano_score


def four_part_score() -> Score:
    return score_of(
        part_of([event(0, 4, "E5")]),
        part_of([event(0, 4, "C5")]),
        part_of([event(0, 4, "G3")]),
        part_of([event(0, 4, "C2")]),
    )


def written_text(path: Path, heading: ScoreHeading | None = None) -> str:
    if heading is None:
        write_piano_score(four_part_score(), PIANO_LAYOUT, path)
    else:
        write_piano_score(four_part_score(), PIANO_LAYOUT, path, heading=heading)
    return path.read_text(encoding="utf-8")


def test_title_is_written_as_work_title_and_movement_title(tmp_path: Path) -> None:
    text = written_text(tmp_path / "a.musicxml", ScoreHeading(title="BWV 66.6"))

    assert "<work-title>BWV 66.6</work-title>" in text
    assert "<movement-title>BWV 66.6</movement-title>" in text


def test_subtitle_is_written_as_movement_title(tmp_path: Path) -> None:
    text = written_text(
        tmp_path / "a.musicxml", ScoreHeading(title="BWV 66.6", subtitle="Harmonic reduction")
    )

    assert "<work-title>BWV 66.6</work-title>" in text
    assert "<movement-title>Harmonic reduction</movement-title>" in text


def test_composer_is_written_as_creator(tmp_path: Path) -> None:
    text = written_text(tmp_path / "a.musicxml", ScoreHeading(title="T", composer="J.S. Bach"))

    assert '<creator type="composer">J.S. Bach</creator>' in text


def test_no_composer_does_not_write_music21_as_the_composer(tmp_path: Path) -> None:
    assert ">Music21<" not in written_text(tmp_path / "a.musicxml", ScoreHeading(title="T"))


def test_default_call_does_not_write_the_music21_default_title(tmp_path: Path) -> None:
    assert "Music21 Fragment" not in written_text(tmp_path / "a.musicxml")
