"""Criteria 22 to 24 of spec 001 and 27 of spec 002: the `piano` and `schema` commands."""

import tomllib
from pathlib import Path
from xml.etree import ElementTree

import pytest
from tests.analysis.ensemble_scores import ensemble, held
from tests.core_builders import event, part_of, score_of
from tests.music21_builders import parse_score

from aretz_texture.cli import main
from aretz_texture.ingest.sources import read_score
from aretz_texture.render.full_score import write_full_score

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def four_part_file_without_lyrics(directory: Path) -> Path:
    score = score_of(
        part_of([event(0, 4, "E5")]),
        part_of([event(0, 4, "C5")]),
        part_of([event(0, 4, "G3")]),
        part_of([event(0, 4, "C2")]),
    )
    path = directory / "source.musicxml"
    write_full_score(score, path)
    return path


def test_piano_command_writes_the_grand_staff_of_a_corpus_chorale(tmp_path: Path) -> None:
    output = tmp_path / "piano.musicxml"

    exit_code = main(["piano", "bwv66.6", "--output", str(output)])

    assert exit_code == 0
    assert len(parse_score(output).parts) == 2


def test_piano_command_accepts_a_musicxml_file_path_as_source(tmp_path: Path) -> None:
    source = tmp_path / "bwv66_6_full.musicxml"
    write_full_score(read_score("bwv66.6").score, source)
    output = tmp_path / "piano.musicxml"

    exit_code = main(["piano", str(source), "-o", str(output)])

    assert exit_code == 0
    assert len(parse_score(output).parts) == 2


def test_piano_command_overwrites_an_existing_output_file(tmp_path: Path) -> None:
    output = tmp_path / "piano.musicxml"
    output.write_text("old content")

    exit_code = main(["piano", "bwv66.6", "--output", str(output)])

    assert exit_code == 0
    assert "old content" not in output.read_text()


def test_piano_command_says_that_lyrics_were_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # BWV 269 has four parts and lyrics; BWV 66.6 has no lyrics in the corpus.
    main(["piano", "bach/bwv269", "--output", str(tmp_path / "piano.musicxml")])

    printed = capsys.readouterr()
    assert printed.out == "The lyrics of the source were ignored.\n"
    assert printed.err == ""


def test_piano_command_prints_nothing_when_there_are_no_lyrics(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = four_part_file_without_lyrics(tmp_path)

    exit_code = main(["piano", str(source), "--output", str(tmp_path / "piano.musicxml")])

    printed = capsys.readouterr()
    assert exit_code == 0
    assert printed.out == ""
    assert printed.err == ""


def test_piano_command_refuses_a_five_part_chorale_without_writing_a_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "piano.musicxml"

    exit_code = main(["piano", "bwv27.6", "--output", str(output)])

    printed = capsys.readouterr()
    assert exit_code == 1
    assert "this score has 5 parts: Soprano 1, Soprano 2, Alto, Tenor, Bass." in printed.err
    assert "needs the textural analysis of a later spec" in printed.err
    assert printed.out == ""
    assert not output.exists()


def test_piano_command_reports_an_unknown_source_on_standard_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "piano.musicxml"

    exit_code = main(["piano", "bwv0.0", "--output", str(output)])

    printed = capsys.readouterr()
    assert exit_code == 1
    assert "bwv0.0" in printed.err
    assert not output.exists()


def test_piano_command_without_output_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["piano", "bwv66.6"])

    assert raised.value.code == 2
    assert "--output" in capsys.readouterr().err


def test_reduce_command_writes_the_reduction_of_a_corpus_chorale_with_chord_symbols(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "reduction.musicxml"

    exit_code = main(["reduce", "bwv66.6", "--output", str(output)])

    printed = capsys.readouterr()
    assert exit_code == 0
    assert printed.out == ""
    assert printed.err == ""
    assert len(parse_score(output).parts) == 2
    assert len(ElementTree.parse(output).getroot().findall("part/measure/harmony")) > 0


def written_content(output: Path) -> tuple[list[str], list[str]]:
    """Return the notes (step and octave, with tie marks) and the lyrics of a reduction file."""
    root = ElementTree.parse(output).getroot()
    notes = [
        f"{note.findtext('pitch/step')}{note.findtext('pitch/octave')}{note.findtext('duration')}"
        for note in root.findall("part/measure/note")
    ]
    lyrics = [text.text or "" for text in root.findall("part/measure/note/lyric/text")]
    return notes, lyrics


def reduce_to(tmp_path: Path, *options: str) -> Path:
    output = tmp_path / "reduction.musicxml"
    assert main(["reduce", "bwv66.6", "--output", str(output), *options]) == 0
    return output


def test_reduce_writes_level_2_by_default(tmp_path: Path) -> None:
    default = written_content(reduce_to(tmp_path))
    (tmp_path / "reduction.musicxml").unlink()

    assert written_content(reduce_to(tmp_path, "--level", "2")) == default


def test_reduce_level_1_writes_more_chords_than_level_2(tmp_path: Path) -> None:
    level_1 = written_content(reduce_to(tmp_path, "--level", "1", "--names", "roman"))
    level_2 = written_content(reduce_to(tmp_path, "--level", "2", "--names", "roman"))

    assert len(level_1[1]) > len(level_2[1])
    assert len(level_1[0]) > len(level_2[0])


def test_reduce_names_default_to_both(tmp_path: Path) -> None:
    output = reduce_to(tmp_path)

    assert len(ElementTree.parse(output).getroot().findall("part/measure/harmony")) > 0
    assert len(written_content(output)[1]) > 0


@pytest.mark.parametrize(
    ("names", "has_symbols", "has_lyrics"),
    [
        ("symbols", True, False),
        ("roman", False, True),
        ("both", True, True),
        ("none", False, False),
    ],
)
def test_reduce_names_select_symbols_numerals_both_or_none(
    tmp_path: Path, names: str, has_symbols: bool, has_lyrics: bool
) -> None:
    output = reduce_to(tmp_path, "--names", names)

    symbols = ElementTree.parse(output).getroot().findall("part/measure/harmony")
    assert bool(symbols) is has_symbols
    assert bool(written_content(output)[1]) is has_lyrics


def test_reduce_first_numeral_carries_the_key_label(tmp_path: Path) -> None:
    lyrics = written_content(reduce_to(tmp_path, "--names", "roman"))[1]

    assert lyrics[0].startswith("A: ")
    # Phrases 1 and 2 share a key, and so do 5 and 6, so four phrases are labelled.
    assert sum(": " in lyric for lyric in lyrics) == 4


def test_reduce_level_3_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["reduce", "bwv66.6", "-o", "unused.musicxml", "--level", "3"])

    assert raised.value.code == 2
    assert "--level" in capsys.readouterr().err


def test_reduce_command_overwrites_an_existing_output_file(tmp_path: Path) -> None:
    output = tmp_path / "reduction.musicxml"
    output.write_text("old content")

    exit_code = main(["reduce", "bwv66.6", "-o", str(output)])

    assert exit_code == 0
    assert "old content" not in output.read_text()


def test_reduce_command_writes_the_reduction_of_a_five_plane_chorale(tmp_path: Path) -> None:
    output = tmp_path / "reduction.musicxml"

    exit_code = main(["reduce", "bwv27.6", "--output", str(output)])

    assert exit_code == 0
    assert len(parse_score(output).parts) == 2


def test_reduce_command_refuses_a_chorale_with_an_instrumental_stretch_without_writing_a_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "reduction.musicxml"

    exit_code = main(["reduce", "bach/bwv41.6", "--output", str(output)])

    printed = capsys.readouterr()
    assert exit_code == 1
    assert printed.err == (
        "aretz-texture reduce: phrase 3 (bars 4 to 7) has an instrumental stretch in bars 4 to "
        "5, where the choir is silent; voicing it needs a later spec.\n"
    )
    assert printed.out == ""
    assert not output.exists()


@pytest.mark.parametrize(
    ("names", "said"),
    [
        (("Soprano", "Alto", "Bass"), "has 3 planes; this version voices only phrases of four"),
        (("Violin", "Alto", "Tenor", "Oboe", "Bass"), "has no vocal soprano"),
        (("Soprano", "Alto", "Tenor", "Oboe", "Cello"), "has no vocal or continuo bass"),
    ],
)
def test_reduce_command_words_each_refusal(
    names: tuple[str, ...], said: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "source.musicxml"
    pitches = ["G5", "E5", "D4", "B3", "C3"]
    score = ensemble(*((name, held(pitch)) for name, pitch in zip(names, pitches, strict=False)))
    write_full_score(score, source)

    exit_code = main(["reduce", str(source), "--output", str(tmp_path / "out.musicxml")])

    assert exit_code == 1
    assert f"aretz-texture reduce: phrase 1 (bars 1 to 2) {said}" in capsys.readouterr().err


def test_reduce_command_reports_an_unknown_source_on_standard_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "reduction.musicxml"

    exit_code = main(["reduce", "bwv0.0", "--output", str(output)])

    printed = capsys.readouterr()
    assert exit_code == 1
    assert "bwv0.0" in printed.err
    assert not output.exists()


def test_reduce_command_says_that_lyrics_were_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["reduce", "bach/bwv269", "--output", str(tmp_path / "reduction.musicxml")])

    printed = capsys.readouterr()
    assert exit_code == 0
    assert printed.out == "The lyrics of the source were ignored.\n"


def test_reduce_command_without_output_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["reduce", "bwv66.6"])

    assert raised.value.code == 2
    assert "--output" in capsys.readouterr().err


def test_schema_command_writes_one_block_per_phrase_of_a_corpus_chorale(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["schema", "bwv66.6"])

    printed = capsys.readouterr()
    assert exit_code == 0
    assert printed.err == ""
    assert printed.out.endswith("\n")
    headings = [line for line in printed.out.splitlines() if line.startswith("Phrase ")]
    assert len(headings) == 6
    assert headings[0] == "Phrase 1, bars 0 to 1, closing: fermata"
    assert printed.out.count("Compact: ") == 6


def test_schema_command_with_explain_adds_the_decisions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(["schema", "bwv66.6"])
    plain = capsys.readouterr().out

    exit_code = main(["schema", "bwv66.6", "--explain"])

    explained = capsys.readouterr().out
    assert exit_code == 0
    assert len(explained) > len(plain)
    assert "P +: plane_count: 4 planes below this configuration." in explained
    assert "bar 0, tactus 4" in explained


def test_schema_command_accepts_a_musicxml_file_path_as_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = four_part_file_without_lyrics(tmp_path)

    exit_code = main(["schema", str(source)])

    assert exit_code == 0
    assert "closing: no fermatas" in capsys.readouterr().out


def test_schema_command_reports_an_unknown_source_on_standard_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["schema", "bwv0.0"])

    printed = capsys.readouterr()
    assert exit_code == 1
    assert "bwv0.0" in printed.err
    assert printed.out == ""


def test_schema_command_without_a_source_is_a_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["schema"])

    assert raised.value.code == 2
    assert "source" in capsys.readouterr().err


def test_the_script_entry_point_is_declared() -> None:
    pyproject = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text())

    assert pyproject["project"]["scripts"] == {"aretz-texture": "aretz_texture.cli:main"}


def titles_of(path: Path) -> tuple[str | None, str | None, str | None]:
    root = ElementTree.parse(path).getroot()
    return (
        root.findtext("work/work-title"),
        root.findtext("movement-title"),
        root.findtext("identification/creator[@type='composer']") or None,
    )


def test_reduce_command_writes_the_source_title_with_the_reduction_subtitle(
    tmp_path: Path,
) -> None:
    output = tmp_path / "reduction.musicxml"

    main(["reduce", "bwv66.6", "--output", str(output)])

    assert titles_of(output) == ("BWV 66.6", "Harmonic reduction", None)


def test_reduce_command_writes_the_composer_when_the_source_has_one(tmp_path: Path) -> None:
    output = tmp_path / "reduction.musicxml"

    main(["reduce", "bach/bwv269", "--output", str(output)])

    assert titles_of(output)[2] == "J.S. Bach"


def test_piano_command_writes_the_source_title_only(tmp_path: Path) -> None:
    output = tmp_path / "piano.musicxml"

    main(["piano", "bach/bwv269", "--output", str(output)])

    assert titles_of(output) == ("BWV 269", "BWV 269", "J.S. Bach")
