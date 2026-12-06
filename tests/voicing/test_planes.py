"""Criteria 17 and 18: voicing four plane events from their plane notes."""

from fractions import Fraction

import pytest
from tests.core_builders import plane_event, spelled_pitch
from tests.corpus_scores import corpus_score, corpus_texture

from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.errors import AretzTextureError, UnsupportedTextureError
from aretz_texture.core.harmony import GranularityLevel, HarmonicEvent
from aretz_texture.core.texture import TimeSpan
from aretz_texture.voicing.planes import voice_from_planes


def test_a_chord_takes_its_span_and_the_plane_notes_as_soprano_to_bass() -> None:
    events = (plane_event(0, 2, "G4", "D4", "B3", "G2"),)

    voiced = voice_from_planes(events).chords[0]

    assert (voiced.span.onset, voiced.span.end) == (0, 2)
    assert voiced.soprano == spelled_pitch("G4")
    assert voiced.alto == spelled_pitch("D4")
    assert voiced.tenor == spelled_pitch("B3")
    assert voiced.bass == spelled_pitch("G2")


def test_a_plane_without_a_plane_note_rests() -> None:
    events = (plane_event(0, 2, "G4", "D4", None, "G2"),)

    voiced = voice_from_planes(events).chords[0]

    assert voiced.tenor is None
    assert voiced.bass == spelled_pitch("G2")


def test_the_fermata_of_the_window_goes_to_the_chord() -> None:
    events = (plane_event(0, 2, "G4", "D4", "B3", "G2", fermata=True),)

    assert voice_from_planes(events).chords[0].fermata


def test_a_merged_event_takes_the_fermata_of_its_last_window_and_the_notes_of_its_first() -> None:
    first = plane_event(0, 1, "G4", "D4", "B3", "G2")
    last = plane_event(1, 3, "G4", "D4", "B3", "B2", fermata=True)
    merged = HarmonicEvent(
        level=GranularityLevel.HARMONIC_RHYTHM,
        span=TimeSpan(onset=Fraction(0), end=Fraction(3)),
        reading=first.reading,
        windows=(*first.windows, *last.windows),
        children=(first, last),
    )

    voiced = voice_from_planes((merged,)).chords[0]

    assert voiced.fermata
    assert voiced.bass == spelled_pitch("G2")
    assert voiced.span.end == Fraction(3)


def test_one_chord_per_event_in_order() -> None:
    events = (
        plane_event(0, 1, "G4", "D4", "B3", "G2"),
        plane_event(1, 3, "A4", "E4", "C4", "A2"),
    )

    reduction = voice_from_planes(events)

    assert [chord.span.onset for chord in reduction.chords] == [0, 1]
    assert reduction.chords[1].span.end == Fraction(3)


def test_the_key_signature_part_is_the_part_of_the_lowest_plane() -> None:
    events = (plane_event(0, 1, "G4", "D4", "B3", None), plane_event(1, 2, "G4", "D4", "B3", "G2"))

    assert voice_from_planes(events).lowest_plane_part_number == 4


def test_a_phrase_with_five_planes_is_refused_naming_phrase_and_count() -> None:
    events = (
        plane_event(0, 1, "G4", "D4", "B3", "G2"),
        plane_event(1, 2, "G4", "D4", "B3", "G2", "G1", plane_count=5, phrase_number=2),
    )

    with pytest.raises(UnsupportedTextureError, match=r"phrase 2.*5 planes") as raised:
        voice_from_planes(events)

    assert raised.value.phrase_number == 2
    assert raised.value.plane_count == 5
    assert isinstance(raised.value, AretzTextureError)


def test_bwv27_6_is_refused_for_its_five_planes() -> None:
    events = analyze_surface_harmony(
        corpus_score("bach/bwv27.6"), corpus_texture("bach/bwv27.6"), NonChordToneSettings()
    )

    with pytest.raises(UnsupportedTextureError, match="5 planes"):
        voice_from_planes(events)
