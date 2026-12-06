"""Spec 003, section 7, item 3: `read_score` ignores the chord symbols of a file."""

from fractions import Fraction
from pathlib import Path

from music21 import harmony, note
from tests.core_builders import event, part_of, score_of
from tests.music21_builders import bar_of, voices_bar
from tests.music21_builders import part_of as music21_part_of
from tests.music21_builders import score_of as music21_score_of

from aretz_texture.core.grand_staff import PIANO_LAYOUT
from aretz_texture.core.harmony import ChordQuality, PitchName
from aretz_texture.core.reduction import ChordSymbolMark
from aretz_texture.ingest.sources import read_score
from aretz_texture.render.piano_score import write_piano_score

C_MAJOR = harmony.ChordSymbol(root="C", kind="major")


def test_a_chord_symbol_in_a_measure_with_voices_is_not_a_note_outside_the_voices(
    tmp_path: Path,
) -> None:
    measure = voices_bar(
        [[note.Note("E5", quarterLength=4.0)], [note.Note("C5", quarterLength=4.0)]]
    )
    measure.insert(0, C_MAJOR)
    path = tmp_path / "with_symbol.musicxml"
    music21_score_of(music21_part_of([measure])).write("musicxml", fp=path)

    ingested = read_score(str(path)).score

    assert len(ingested.parts[0].voices) == 2
    assert [len(voice.events) for voice in ingested.parts[0].voices] == [1, 1]


def test_a_chord_symbol_in_a_measure_without_voices_is_not_an_event(tmp_path: Path) -> None:
    measure = bar_of([note.Note("E5", quarterLength=4.0)])
    measure.insert(0, C_MAJOR)
    path = tmp_path / "with_symbol.musicxml"
    music21_score_of(music21_part_of([measure])).write("musicxml", fp=path)

    ingested = read_score(str(path)).score

    assert len(ingested.parts[0].voices[0].events) == 1


def test_a_piano_file_with_chord_symbols_reads_as_the_file_without_them(tmp_path: Path) -> None:
    score = score_of(
        part_of([event(0, 4, "F4")]),
        part_of([event(0, 4, "D4")]),
        part_of([event(0, 4, "B3")]),
        part_of([event(0, 4, "G2")]),
        bar_durations=(4,),
    )
    plain, named = tmp_path / "plain.musicxml", tmp_path / "named.musicxml"
    symbol = ChordSymbolMark(
        onset=Fraction(0),
        root=PitchName(step="G", alter=0),
        quality=ChordQuality.DOMINANT_SEVENTH,
        bass=PitchName(step="B", alter=0),
    )
    write_piano_score(score, PIANO_LAYOUT, plain)
    write_piano_score(score, PIANO_LAYOUT, named, chord_names=(symbol,))

    assert read_score(str(named)) == read_score(str(plain))
