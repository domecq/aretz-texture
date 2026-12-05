# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
# See ADR 0003: music21 is untyped; this module is the boundary.
"""Chord symbols as music21 `ChordSymbol` objects, so the exporter writes `<harmony>`."""

from music21 import harmony, stream

from aretz_texture.core.harmony import PitchName
from aretz_texture.core.reduction import ChordSymbolMark
from aretz_texture.core.score import Bar


def insert_chord_symbols(
    measures: list[stream.Measure], bars: tuple[Bar, ...], marks: tuple[ChordSymbolMark, ...]
) -> None:
    """Insert each chord symbol into the measure that holds its onset.

    The symbol is built from root, kind and bass, never from a figure or from pitches (ADR
    0006), and placed in the measure itself, not in a voice, which is where music21 writes
    it as a `<harmony>` of the staff (spec 003, section 7, item 3).

    Args:
        measures: The measures of the staff the symbols go above, one per bar.
        bars: The bars of the score, in the order of the measures.
        marks: The symbols to write.

    Raises:
        ValueError: A mark lies outside every bar.
    """
    for mark in marks:
        index = _bar_index(bars, mark)
        measures[index].insert(mark.onset - bars[index].onset, _build_symbol(mark))


def _bar_index(bars: tuple[Bar, ...], mark: ChordSymbolMark) -> int:
    for index, bar in enumerate(bars):
        if bar.onset <= mark.onset < bar.onset + bar.duration:
            return index
    message = f"the chord symbol at onset {mark.onset} lies outside the bars of the score"
    raise ValueError(message)


def _build_symbol(mark: ChordSymbolMark) -> harmony.ChordSymbol:
    return harmony.ChordSymbol(
        root=_music21_name(mark.root), bass=_music21_name(mark.bass), kind=mark.quality.value
    )


def _music21_name(name: PitchName) -> str:
    # music21 writes a flat as "-" and a sharp as "#".
    accidentals = "#" * name.alter if name.alter > 0 else "-" * -name.alter
    return f"{name.step}{accidentals}"
