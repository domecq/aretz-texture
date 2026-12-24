"""Criteria 27 and 31: level 2 events, the key per phrase and the cuts of the analysis."""

import pytest
from tests.analysis.harmony_scores import line
from tests.core_builders import harmonic_window, part_of, score_of
from tests.corpus_scores import corpus_score, corpus_texture

from aretz_texture.analysis.chords import identify_chord
from aretz_texture.analysis.harmony import analyze_harmony, merge_harmonic_rhythm
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import (
    ChordIdentity,
    GranularityLevel,
    HarmonicAnalysis,
    HarmonicEvent,
    Mode,
)
from aretz_texture.core.score import Score


def surface(
    chord_tones: tuple[str, ...], onset: int, end: int, phrase_number: int = 1
) -> HarmonicEvent:
    window = harmonic_window(chord_tones, onset, end, phrase_number)
    return HarmonicEvent(
        level=GranularityLevel.SURFACE,
        span=window.span,
        reading=identify_chord(window),
        windows=(window,),
        children=(),
    )


C_MAJOR = ("G4", "E4", "C4")
C_MAJOR_FIRST_INVERSION = ("G4", "C4", "E3")
G_MAJOR = ("G4", "D4", "B3", "G3")
G_SEVENTH = ("F4", "D4", "B3", "G3")


def test_a_chord_and_its_inversion_make_one_event_with_two_children() -> None:
    first, second = surface(C_MAJOR, 0, 1), surface(C_MAJOR_FIRST_INVERSION, 1, 2)

    (merged,) = merge_harmonic_rhythm((first, second))

    assert merged.level is GranularityLevel.HARMONIC_RHYTHM
    assert merged.children == (first, second)
    assert merged.windows == (first.windows[0], second.windows[0])
    assert merged.span.onset == 0
    assert merged.span.end == 2
    assert merged.reading == first.reading


def test_a_triad_and_its_seventh_chord_stay_two_events() -> None:
    events = merge_harmonic_rhythm((surface(G_MAJOR, 0, 1), surface(G_SEVENTH, 1, 2)))

    assert len(events) == 2


def test_the_same_chord_of_another_root_does_not_merge() -> None:
    events = merge_harmonic_rhythm((surface(C_MAJOR, 0, 1), surface(G_MAJOR, 1, 2)))

    assert len(events) == 2


def test_an_unmerged_event_has_its_surface_event_as_only_child() -> None:
    first = surface(C_MAJOR, 0, 1)

    (event,) = merge_harmonic_rhythm((first,))

    assert event.children == (first,)


def test_an_unidentified_sonority_never_merges() -> None:
    events = merge_harmonic_rhythm((surface(("D4", "A3"), 0, 1), surface(("D4", "A3"), 1, 2)))

    assert len(events) == 2


def test_no_event_crosses_a_phrase() -> None:
    events = merge_harmonic_rhythm(
        (surface(C_MAJOR, 0, 1, phrase_number=1), surface(C_MAJOR, 1, 2, phrase_number=2))
    )

    assert [event.windows[0].phrase_number for event in events] == [1, 2]


def test_a_merged_event_keeps_the_reading_of_its_first_child() -> None:
    first, second = surface(C_MAJOR, 0, 1), surface(C_MAJOR_FIRST_INVERSION, 1, 2)

    (merged,) = merge_harmonic_rhythm((first, second))

    assert isinstance(merged.reading, ChordIdentity)
    assert merged.reading.inversion == 0


def two_chord_score() -> Score:
    return score_of(
        part_of(line(("G4", 2), ("A4", 2))),
        part_of([*line(("E4", 4))]),
        part_of(line(("C3", 4))),
        bar_durations=(4,),
    )


def analyze(score: Score) -> HarmonicAnalysis:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return analyze_harmony(score, texture, HarmonicAnalysisSettings())


def test_analysis_has_one_phrase_harmony_per_phrase_with_a_key() -> None:
    analysis = analyze(two_chord_score())

    (phrase_harmony,) = analysis.phrases
    assert phrase_harmony.phrase.number == 1
    assert phrase_harmony.key.mode in set(Mode)


def test_cut_at_level_1_gives_the_children_of_the_level_2_events() -> None:
    analysis = analyze(two_chord_score())

    surface_events = analysis.cut(GranularityLevel.SURFACE)

    assert all(event.level is GranularityLevel.SURFACE for event in surface_events)
    assert surface_events == tuple(
        child
        for event in analysis.cut(GranularityLevel.HARMONIC_RHYTHM)
        for child in event.children
    )


@pytest.mark.parametrize("level", [GranularityLevel.PROLONGATION, GranularityLevel.PHRASE])
def test_cut_refuses_levels_that_are_not_computed(level: GranularityLevel) -> None:
    with pytest.raises(ValueError, match="not computed"):
        analyze(two_chord_score()).cut(level)


def test_bwv66_6_has_six_phrases_and_level_2_has_fewer_events_than_level_1() -> None:
    score, texture = corpus_score("bach/bwv66.6"), corpus_texture("bach/bwv66.6")

    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())

    assert len(analysis.phrases) == 6
    assert len(analysis.cut(GranularityLevel.HARMONIC_RHYTHM)) < len(
        analysis.cut(GranularityLevel.SURFACE)
    )


def test_no_level_2_event_of_bwv66_6_crosses_a_phrase() -> None:
    score, texture = corpus_score("bach/bwv66.6"), corpus_texture("bach/bwv66.6")

    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())

    for phrase_harmony in analysis.phrases:
        assert all(
            phrase_harmony.phrase.span.contains(event.span) for event in phrase_harmony.events
        )


def test_the_last_level_2_event_of_a_phrase_ending_at_a_fermata_has_the_fermata_window() -> None:
    first, second = surface(C_MAJOR, 0, 1), surface(C_MAJOR_FIRST_INVERSION, 1, 2)

    (merged,) = merge_harmonic_rhythm((first, second))

    assert merged.windows[-1] is second.windows[0]


def test_the_keys_of_the_six_phrases_of_bwv66_6() -> None:
    # Criterion 38 of spec 003: the cadence of each phrase now limits its key.
    score, texture = corpus_score("bach/bwv66.6"), corpus_texture("bach/bwv66.6")

    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())

    assert [phrase.key.words() for phrase in analysis.phrases] == [
        "A major",
        "A major",
        "f# minor",
        "A major",
        "f# minor",
        "f# minor",
    ]
