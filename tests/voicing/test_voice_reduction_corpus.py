"""Spec 004, criteria 18, 21 to 26: voicing by roles on the corpus chorales."""

from functools import cache
from itertools import pairwise

import pytest
from tests.analysis.harmony_scores import pitch_text
from tests.corpus_scores import corpus_score, corpus_texture, distinct_corpus_chorales
from tests.voicing.test_voice_reduction import sources_of, voices_of

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.metric_grid import tactus_position, tactus_spans
from aretz_texture.analysis.settings import HarmonicAnalysisSettings
from aretz_texture.core.harmony import GranularityLevel, HarmonicAnalysis
from aretz_texture.core.reduction import VoicedChord, VoiceName
from aretz_texture.core.texture import TimeSpan
from aretz_texture.voicing.planes import voice_from_planes
from aretz_texture.voicing.roles import refused_phrases, voice_reduction

RHYTHM = GranularityLevel.HARMONIC_RHYTHM
SURFACE = GranularityLevel.SURFACE
INNER = (VoiceName.ALTO, VoiceName.TENOR)
# The chorales of spec 004, section 2: 004a voices them all.
CHORALES_OF_004A = tuple(
    f"bach/bwv{number}"
    for number in [
        "27.6",
        "161.6",
        "172.6",
        "136.6",
        "19.7",
        "91.6",
        "250",
        "112.5",
        "251",
        "252",
        "190.7",
        "70.11",
        "29.8",
    ]
)
CHORALES_OF_004B = ("bach/bwv41.6", "bach/bwv248.9-1", "bach/bwv248.23-2", "bach/bwv248.42-4")


@cache
def analysis_of(identifier: str) -> HarmonicAnalysis:
    score, texture = corpus_score(identifier), corpus_texture(identifier)
    return analyze_harmony(score, texture, HarmonicAnalysisSettings())


@cache
def chords_of(identifier: str, level: GranularityLevel) -> tuple[VoicedChord, ...]:
    reduction = voice_reduction(analysis_of(identifier), corpus_texture(identifier), level)
    return reduction.chords


def chord_at(identifier: str, bar: int, beat: int, level: GranularityLevel = RHYTHM) -> VoicedChord:
    """Return the chord sounding at a beat."""
    score = corpus_score(identifier)
    whole = TimeSpan(onset=score.bars[0].onset, end=score.end())
    (onset,) = [
        span.onset
        for span in tactus_spans(score, whole)
        if tactus_position(score, span.onset)[:2] == (bar, beat)
    ]
    (chord,) = [
        chord
        for chord in chords_of(identifier, level)
        if chord.span.onset <= onset < chord.span.end
    ]
    return chord


def inner_voices(chord: VoicedChord) -> list[tuple[str, str | None, int]]:
    return [
        (pitch_text(pitch), *sources_of(chord)[voice])
        for voice in INNER
        if (pitch := chord.pitch_of(voice)) is not None
    ]


def test_bwv27_6_sings_the_second_soprano_in_the_alto() -> None:
    chord = chord_at("bach/bwv27.6", 2, 2, SURFACE)

    assert inner_voices(chord)[0] == ("Bb4", "Soprano 2", 0)


def test_bwv251_takes_the_seventh_from_the_cornett_and_omits_the_fifth() -> None:
    chord = chord_at("bach/bwv251", 1, 2)

    assert voices_of(chord) == ["D5", "C5", "F#4", "D3"]
    assert sources_of(chord)[VoiceName.ALTO] == ("Cornet 2", 0)
    assert [name.text() for name in chord.omitted] == ["A"]


def test_bwv70_11_moves_the_seventh_of_the_violin_down_an_octave() -> None:
    chord = chord_at("bach/bwv70.11", 2, 2)

    assert voices_of(chord)[0] == "B4"
    assert ("F4", "Violin 1", -1) in inner_voices(chord)


@pytest.mark.parametrize(
    ("identifier", "bar", "beat", "expected"),
    [
        ("bach/bwv29.8", 6, 3, ("A4", "Trumpet 3", 0)),
        ("bach/bwv19.7", 11, 1, ("C5", "Horn 2", 0)),
        ("bach/bwv136.6", 1, 4, ("B4", "Violin", -1)),
    ],
    ids=["29.8", "19.7", "136.6"],
)
def test_an_inner_voice_takes_the_decisive_note_of_an_instrument(
    identifier: str, bar: int, beat: int, expected: tuple[str, str, int]
) -> None:
    assert expected in inner_voices(chord_at(identifier, bar, beat))


def test_bwv29_8_keeps_the_bass_of_the_choir_at_bar_6() -> None:
    assert voices_of(chord_at("bach/bwv29.8", 6, 3))[3] == "G3"


@pytest.mark.parametrize(
    ("identifier", "bar", "beat", "bass", "lowest"),
    [
        ("bach/bwv250", 7, 4, "B3", "G3"),
        ("bach/bwv136.6", 9, 2, "D4", "A3"),
        ("bach/bwv190.7", 1, 2, "C4", "A3"),
    ],
    ids=["250", "136.6", "190.7"],
)
def test_the_bass_keeps_its_line_and_records_the_lower_note(
    identifier: str, bar: int, beat: int, bass: str, lowest: str
) -> None:
    chord = chord_at(identifier, bar, beat)

    assert voices_of(chord)[3] == bass
    assert chord.source_lowest is not None
    assert pitch_text(chord.source_lowest) == lowest


def test_bwv29_8_keeps_the_choir_in_the_inner_voices_across_plane_counts() -> None:
    texture = corpus_texture("bach/bwv29.8")
    starts = {phrase.phrase.span.onset: len(phrase.roles.planes) for phrase in texture.phrases}
    chords = chords_of("bach/bwv29.8", RHYTHM)
    boundaries = [
        (before, after) for before, after in pairwise(chords) if after.span.onset in starts
    ]

    streams = [
        {(s.voice, s.stream.part_name) for s in chord.sources if s.voice in INNER}
        for pair in boundaries
        for chord in pair
    ]
    assert set(starts.values()) == {4, 8}
    assert all(
        voices == {(VoiceName.ALTO, "Alto"), (VoiceName.TENOR, "Tenor")} for voices in streams
    )


@pytest.mark.parametrize("identifier", CHORALES_OF_004A)
def test_no_voice_of_a_chorale_of_004a_comes_from_a_percussion_plane(identifier: str) -> None:
    drums = {
        (stream.part_number, stream.voice_number)
        for phrase in corpus_texture(identifier).phrases
        for plane in phrase.roles.planes
        for stream in plane.percussion_streams
    }

    sung = {
        (source.stream.part_number, source.stream.voice_number)
        for chord in chords_of(identifier, SURFACE)
        for source in chord.sources
    }

    assert not sung & drums


def test_the_chorales_of_004a_are_voiced_and_those_of_004b_refused() -> None:
    refused = [
        identifier
        for identifier in (*CHORALES_OF_004A, *CHORALES_OF_004B)
        if refused_phrases(corpus_texture(identifier))
    ]

    assert refused == list(CHORALES_OF_004B)


@pytest.mark.slow
def test_the_four_plane_chorales_are_voiced_as_from_their_planes() -> None:
    differing = []
    for identifier in distinct_corpus_chorales():
        texture = corpus_texture(identifier)
        if any(len(phrase.roles.planes) != 4 for phrase in texture.phrases):
            continue
        for level in (SURFACE, RHYTHM):
            events = analysis_of(identifier).cut(level)
            expected = voice_from_planes(events)
            reduction = voice_reduction(analysis_of(identifier), texture, level)
            plain = [
                chord.model_copy(update={"sources": (), "source_lowest": None, "omitted": ()})
                for chord in reduction.chords
            ]
            streams = [[source.stream for source in chord.sources] for chord in reduction.chords]
            planes = [[note.stream for note in event.windows[0].plane_notes] for event in events]
            if (
                plain != list(expected.chords)
                or streams != planes
                or reduction.lowest_plane_part_number != expected.lowest_plane_part_number
            ):
                differing.append(f"{identifier} level {int(level)}")

    assert not differing
