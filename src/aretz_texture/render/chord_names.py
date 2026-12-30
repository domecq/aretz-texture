# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
# See ADR 0003: music21 is untyped; this module is the boundary.
"""Chord names for the exporter: `ChordSymbol` objects for `<harmony>`, Roman numerals as lyrics."""

from fractions import Fraction

from music21 import harmony, note, stream

from aretz_texture.core.harmony import PitchName
from aretz_texture.core.reduction import ChordSymbolMark, RomanNumeralMark
from aretz_texture.core.score import Bar

# Staff voices of the reduction on the grand staff, from the lowest voice up.
BASS_VOICE_ID = "6"  # lower staff, voice 2 (MusicXML voice 6)
TENOR_VOICE_ID = "5"  # lower staff, voice 1 (MusicXML voice 5)
ALTO_VOICE_ID = "2"  # upper staff, voice 2
SOPRANO_VOICE_ID = "1"  # upper staff, voice 1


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
        index = _bar_index(bars, mark.onset, "the chord symbol")
        measures[index].insert(mark.onset - bars[index].onset, _build_symbol(mark))


def insert_roman_numerals(
    lower_measures: list[stream.Measure],
    upper_measures: list[stream.Measure],
    bars: tuple[Bar, ...],
    marks: tuple[RomanNumeralMark, ...],
) -> None:
    """Write each Roman numeral as a lyric on the lowest note that is attacked at its onset.

    music21 drops `RomanNumeral` objects on export, so the numeral is a lyric, which sits
    below the staff, aligns with the note and is edited as text in Sibelius (spec 003,
    section 3.8). The carrier is the bass, staff voice 2 of the lower staff. A sonority made
    only of non chord tones in the lower voices has no bass note in the reduction, so then
    the numeral goes to the next voice up: tenor, alto, soprano (decided by Claude on
    December 6, 2026, pending Nico's confirmation).

    Args:
        lower_measures: The measures of the lower staff, one per bar.
        upper_measures: The measures of the upper staff, one per bar.
        bars: The bars of the score, in the order of the measures.
        marks: The numerals to write.

    Raises:
        ValueError: A mark lies outside every bar, or no voice attacks a note at its onset.
    """
    for mark in marks:
        index = _bar_index(bars, mark.onset, f"the Roman numeral {mark.text!r}")
        offset = mark.onset - bars[index].onset
        carrier = _carrier_note(
            [
                (lower_measures[index], BASS_VOICE_ID),
                (lower_measures[index], TENOR_VOICE_ID),
                (upper_measures[index], ALTO_VOICE_ID),
                (upper_measures[index], SOPRANO_VOICE_ID),
            ],
            offset,
        )
        if carrier is None:
            message = f"no note to carry the Roman numeral {mark.text!r} at onset {mark.onset}"
            raise ValueError(message)
        carrier.addLyric(mark.text, applyRaw=True)


def _carrier_note(
    voices: list[tuple[stream.Measure, str]], offset: Fraction
) -> note.GeneralNote | None:
    for measure, voice_id in voices:
        voice = next(voice for voice in measure.voices if voice.id == voice_id)
        attacked = [element for element in voice.notes if element.offset == offset]
        if attacked:
            return attacked[0]
    return None


def _bar_index(bars: tuple[Bar, ...], onset: Fraction, subject: str) -> int:
    for index, bar in enumerate(bars):
        if bar.onset <= onset < bar.onset + bar.duration:
            return index
    message = f"{subject} at onset {onset} lies outside the bars of the score"
    raise ValueError(message)


def _build_symbol(mark: ChordSymbolMark) -> harmony.ChordSymbol:
    return harmony.ChordSymbol(
        root=_music21_name(mark.root), bass=_music21_name(mark.bass), kind=mark.quality.value
    )


def _music21_name(name: PitchName) -> str:
    # music21 writes a flat as "-" and a sharp as "#".
    accidentals = "#" * name.alter if name.alter > 0 else "-" * -name.alter
    return f"{name.step}{accidentals}"
