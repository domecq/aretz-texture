"""Criteria 20 and 21: chord symbols written as <harmony> above the upper staff."""

from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree

import pytest
from music21 import harmony, stream
from tests.core_builders import event, part_of, score_of
from tests.music21_builders import parse_score

from aretz_texture.core.grand_staff import PIANO_LAYOUT
from aretz_texture.core.harmony import ChordQuality, PitchName
from aretz_texture.core.reduction import ChordSymbolMark
from aretz_texture.core.score import Score
from aretz_texture.ingest.sources import read_grand_staff_file
from aretz_texture.render.piano_score import write_piano_score


def name(step: str, alter: int = 0) -> PitchName:
    return PitchName.model_validate({"step": step, "alter": alter})


def mark(
    onset: int | Fraction, root: PitchName, quality: ChordQuality, bass: PitchName
) -> ChordSymbolMark:
    return ChordSymbolMark(onset=Fraction(onset), root=root, quality=quality, bass=bass)


def four_bars() -> Score:
    return score_of(
        part_of([event(0, 4, "F4"), event(4, 4, "F4")]),
        part_of([event(0, 4, "D4"), event(4, 4, "D4")]),
        part_of([event(0, 4, "B3"), event(4, 4, "B3")]),
        part_of([event(0, 4, "G2"), event(4, 4, "G2")]),
        bar_durations=(4, 4),
    )


def harmonies_of(path: Path) -> list[ElementTree.Element]:
    return ElementTree.parse(path).getroot().findall("part/measure/harmony")


def test_a_dominant_seventh_over_its_third_writes_root_kind_inversion_and_bass(
    tmp_path: Path,
) -> None:
    path = tmp_path / "piano.musicxml"
    chord_names = (mark(0, name("G"), ChordQuality.DOMINANT_SEVENTH, name("B")),)

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=chord_names)

    (harmony,) = harmonies_of(path)
    assert harmony.findtext("root/root-step") == "G"
    assert harmony.findtext("kind") == "dominant"
    assert harmony.findtext("inversion") == "1"
    assert harmony.findtext("bass/bass-step") == "B"


def test_the_symbol_is_written_for_the_upper_staff(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    chord_names = (mark(0, name("G"), ChordQuality.DOMINANT_SEVENTH, name("B")),)

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=chord_names)

    (harmony,) = harmonies_of(path)
    assert harmony.findtext("staff") == "1"


def test_without_chord_names_no_harmony_is_written(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"

    write_piano_score(four_bars(), PIANO_LAYOUT, path)

    assert harmonies_of(path) == []


def test_a_symbol_lands_in_the_bar_that_holds_its_onset(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    chord_names = (
        mark(0, name("C"), ChordQuality.MAJOR, name("C")),
        mark(6, name("F"), ChordQuality.MAJOR, name("F")),
    )

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=chord_names)

    upper = parse_score(path).parts[0]
    placed = [
        (measure.number, symbol.offset, symbol.root().name)
        for measure in upper.getElementsByClass(stream.Measure)
        for symbol in measure.getElementsByClass(harmony.ChordSymbol)
    ]
    assert placed == [(1, 0, "C"), (2, 2, "F")]


@pytest.mark.parametrize(
    ("quality", "kind"),
    [
        (ChordQuality.MAJOR, "major"),
        (ChordQuality.MINOR, "minor"),
        (ChordQuality.DIMINISHED, "diminished"),
        (ChordQuality.AUGMENTED, "augmented"),
        (ChordQuality.DOMINANT_SEVENTH, "dominant"),
        (ChordQuality.MAJOR_SEVENTH, "major-seventh"),
        (ChordQuality.MINOR_SEVENTH, "minor-seventh"),
        (ChordQuality.HALF_DIMINISHED_SEVENTH, "half-diminished"),
        (ChordQuality.DIMINISHED_SEVENTH, "diminished-seventh"),
        (ChordQuality.AUGMENTED_MAJOR_SEVENTH, "augmented-major-seventh"),
    ],
)
def test_every_quality_is_written_with_its_musicxml_kind(
    tmp_path: Path, quality: ChordQuality, kind: str
) -> None:
    path = tmp_path / "piano.musicxml"

    write_piano_score(
        four_bars(), PIANO_LAYOUT, path, chord_names=(mark(0, name("C"), quality, name("C")),)
    )

    (harmony,) = harmonies_of(path)
    assert harmony.findtext("kind") == kind
    assert harmony.findtext("inversion") is None


def test_flat_and_sharp_roots_and_basses_are_written_with_their_alter(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    chord_names = (mark(0, name("B", -1), ChordQuality.MAJOR, name("D")),)
    chord_names += (mark(4, name("F", 1), ChordQuality.MINOR, name("A")),)

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=chord_names)

    flat, sharp = harmonies_of(path)
    assert (flat.findtext("root/root-step"), flat.findtext("root/root-alter")) == ("B", "-1")
    assert (sharp.findtext("root/root-step"), sharp.findtext("root/root-alter")) == ("F", "1")
    assert flat.findtext("bass/bass-step") == "D"


def test_the_reader_ignores_the_symbols(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    score = four_bars()
    chord_names = (mark(0, name("G"), ChordQuality.DOMINANT_SEVENTH, name("B")),)
    write_piano_score(score, PIANO_LAYOUT, path, chord_names=chord_names)

    read_back = read_grand_staff_file(path, PIANO_LAYOUT)

    assert [part.voices[0].events for part in read_back.parts] == [
        part.voices[0].events for part in score.parts
    ]
