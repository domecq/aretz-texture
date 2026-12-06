"""Spec 003, reduce command: the title and composer of a source."""

from pathlib import Path

import pytest
from music21 import metadata, note, stream
from tests.music21_builders import bar_of, part_of, score_of

from aretz_texture.core.score import UNTITLED
from aretz_texture.ingest.music21_conversion import convert_score
from aretz_texture.ingest.sources import read_score
from aretz_texture.ingest.titles import is_file_name, title_from_corpus_identifier


@pytest.mark.parametrize(
    ("identifier", "title"),
    [
        ("bach/bwv66.6", "BWV 66.6"),
        ("bach/bwv248.9-1", "BWV 248.9-1"),
        ("bwv66.6", "BWV 66.6"),
        ("bach/bwv269", "BWV 269"),
        ("bach/BWV269", "BWV 269"),
        ("schoenberg/opus19", "opus19"),
        ("beethoven", "beethoven"),
    ],
)
def test_corpus_identifier_becomes_a_title(identifier: str, title: str) -> None:
    assert title_from_corpus_identifier(identifier) == title


@pytest.mark.parametrize(
    ("text", "expected"),
    [("bwv66.6.mxl", True), ("a.musicxml", True), ("b.XML", True), ("Ein feste Burg", False)],
)
def test_a_music_xml_file_name_is_not_a_title(text: str, expected: bool) -> None:
    assert is_file_name(text) is expected


def scored_with(**fields: str) -> stream.Score:
    score = score_of(part_of([bar_of([note.Note("C4", quarterLength=4)])]))
    score.metadata = metadata.Metadata()
    for field, value in fields.items():
        setattr(score.metadata, field, value)
    return score


def test_work_title_of_the_metadata_is_the_title() -> None:
    ingested = convert_score(scored_with(title="Ein feste Burg"), fallback_title="x")

    assert ingested.title == "Ein feste Burg"


def test_movement_title_is_the_title_when_there_is_no_work_title() -> None:
    ingested = convert_score(scored_with(movementName="Chorale 5"), fallback_title="x")

    assert ingested.title == "Chorale 5"


def test_movement_name_that_is_a_file_name_is_not_a_title() -> None:
    ingested = convert_score(scored_with(movementName="bwv66.6.mxl"), fallback_title="BWV 66.6")

    assert ingested.title == "BWV 66.6"


def test_a_score_without_metadata_takes_the_fallback_title() -> None:
    score = score_of(part_of([bar_of([note.Note("C4", quarterLength=4)])]))

    assert convert_score(score, fallback_title="mine").title == "mine"


def test_fallback_defaults_to_untitled() -> None:
    score = score_of(part_of([bar_of([note.Note("C4", quarterLength=4)])]))

    assert convert_score(score).title == UNTITLED


def test_composer_of_the_metadata_is_read() -> None:
    ingested = convert_score(scored_with(title="T", composer="J.S. Bach"), fallback_title="x")

    assert ingested.composer == "J.S. Bach"


def test_composer_is_none_when_the_source_has_none() -> None:
    assert convert_score(scored_with(title="T"), fallback_title="x").composer is None


def test_corpus_chorale_without_a_title_is_named_by_its_identifier() -> None:
    ingested = read_score("bach/bwv66.6")

    assert ingested.title == "BWV 66.6"
    assert ingested.composer is None


def test_corpus_chorale_with_a_composer_keeps_it() -> None:
    assert read_score("bach/bwv269").composer == "J.S. Bach"


def test_file_without_a_title_is_named_by_its_stem(tmp_path: Path) -> None:
    path = tmp_path / "my_chorale.musicxml"
    score_of(part_of([bar_of([note.Note("C4", quarterLength=4)])])).write("musicxml", fp=path)
    stripped = path.read_text().replace("<work-title>Music21 Fragment</work-title>", "")
    stripped = stripped.replace("<movement-title>Music21 Fragment</movement-title>", "")
    path.write_text(stripped)

    assert read_score(str(path)).title == "my_chorale"
