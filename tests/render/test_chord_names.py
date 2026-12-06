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
from aretz_texture.core.reduction import ChordSymbolMark, RomanNumeralMark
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


def roman(onset: int | Fraction, text: str) -> RomanNumeralMark:
    return RomanNumeralMark(onset=Fraction(onset), text=text)


def lyrics_of(path: Path) -> list[tuple[str, str]]:
    """Return the (pitch, lyric text) of every lyric, with the staff it is written in."""
    notes = ElementTree.parse(path).getroot().findall("part/measure/note")
    return [
        (
            f"{note.findtext('pitch/step')}{note.findtext('pitch/octave')}",
            "".join(text.text or "" for text in note.findall("lyric/text")),
        )
        for note in notes
        if note.find("lyric") is not None
    ]


def test_a_roman_numeral_is_a_lyric_on_the_bass_note_at_its_onset(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=(roman(0, "V65"),))

    assert lyrics_of(path) == [("G2", "V65")]


def test_the_lyric_is_on_staff_2_voice_2_and_no_harmony_is_written(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=(roman(0, "V65"),))

    (lyric_note,) = [
        note
        for note in ElementTree.parse(path).getroot().findall("part/measure/note")
        if note.find("lyric") is not None
    ]
    assert (lyric_note.findtext("staff"), lyric_note.findtext("voice")) == ("2", "2")
    assert harmonies_of(path) == []


def test_a_key_label_and_the_marks_of_a_numeral_are_kept_in_the_lyric(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    text = "f#: vii°7"

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=(roman(4, text),))

    assert lyrics_of(path) == [("G2", text)]


def test_symbols_and_numerals_are_written_together(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    chord_names = (
        mark(0, name("G"), ChordQuality.DOMINANT_SEVENTH, name("B")),
        roman(0, "V65"),
    )

    write_piano_score(four_bars(), PIANO_LAYOUT, path, chord_names=chord_names)

    assert len(harmonies_of(path)) == 1
    assert lyrics_of(path) == [("G2", "V65")]


def test_a_numeral_outside_every_bar_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="outside the bars"):
        write_piano_score(
            four_bars(), PIANO_LAYOUT, tmp_path / "piano.musicxml", chord_names=(roman(99, "I"),)
        )


def test_a_numeral_where_no_voice_attacks_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no note to carry"):
        write_piano_score(
            four_bars(), PIANO_LAYOUT, tmp_path / "piano.musicxml", chord_names=(roman(1, "I"),)
        )


def test_the_numeral_goes_to_the_tenor_when_the_bass_rests(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    score = score_of(
        part_of([event(0, 4, "F4")]),
        part_of([event(0, 4, "D4")]),
        part_of([event(0, 4, "B3")]),
        part_of([event(2, 2, "G2")]),
        bar_durations=(4,),
    )

    write_piano_score(score, PIANO_LAYOUT, path, chord_names=(roman(0, "V6"),))

    assert lyrics_of(path) == [("B3", "V6")]


def test_the_file_with_numerals_reads_back_as_the_file_without_them(tmp_path: Path) -> None:
    with_numerals, without = tmp_path / "with.musicxml", tmp_path / "without.musicxml"

    write_piano_score(four_bars(), PIANO_LAYOUT, with_numerals, chord_names=(roman(0, "V65"),))
    write_piano_score(four_bars(), PIANO_LAYOUT, without)

    assert read_grand_staff_file(with_numerals, PIANO_LAYOUT) == read_grand_staff_file(
        without, PIANO_LAYOUT
    )


def test_the_numeral_goes_to_the_alto_when_bass_and_tenor_rest(tmp_path: Path) -> None:
    path = tmp_path / "piano.musicxml"
    score = score_of(
        part_of([event(0, 4, "F4")]),
        part_of([event(0, 4, "D4")]),
        part_of([event(2, 2, "B3")]),
        part_of([event(2, 2, "G2")]),
        bar_durations=(4,),
    )

    write_piano_score(score, PIANO_LAYOUT, path, chord_names=(roman(0, "?"),))

    assert lyrics_of(path) == [("D4", "?")]
