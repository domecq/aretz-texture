"""Spec 005, criteria 14, 16 and 17: the readings of the chorales that decided the rules."""

from functools import cache

import pytest
from tests.analysis.harmony_scores import pitch_text
from tests.corpus_scores import corpus_score, corpus_texture, distinct_corpus_chorales

from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.metric_grid import tactus_position
from aretz_texture.analysis.non_chord_tones import classify_dissonances
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.core.harmony import TENSION_KINDS, ChordIdentity, HarmonicEvent

FOUR_PLANES = 4


@cache
def events_of(identifier: str) -> tuple[HarmonicEvent, ...]:
    score, texture = corpus_score(identifier), corpus_texture(identifier)
    return analyze_surface_harmony(score, texture, NonChordToneSettings())


def event_at(identifier: str, bar: int, beat: int) -> HarmonicEvent:
    """Return the level 1 event sounding at the onset of a beat."""
    score = corpus_score(identifier)

    def place(event: HarmonicEvent) -> tuple[int, int, int]:
        found_bar, found_beat, offset = tactus_position(score, event.span.onset)
        return found_bar, found_beat, bool(offset)

    return [event for event in events_of(identifier) if place(event) <= (bar, beat, False)][-1]


def symbol_at(identifier: str, bar: int, beat: int) -> str:
    reading = event_at(identifier, bar, beat).reading
    assert isinstance(reading, ChordIdentity)
    return reading.symbol()


def tensions_at(identifier: str, bar: int, beat: int) -> list[tuple[str, str, str]]:
    """Return (dissonance, resolution, kind) of the tensions that start at a beat."""
    score = corpus_score(identifier)
    return [
        (pitch_text(tone.note.pitch), pitch_text(tone.resolution), tone.kind.value)
        for event in events_of(identifier)
        for window in event.windows
        for tone in (tension.tone for tension in window.tensions)
        if tone.resolution is not None
        and tactus_position(score, tone.from_onset)[:2] == (bar, beat)
    ]


@pytest.mark.parametrize(
    ("identifier", "bar", "beat", "symbol"),
    [
        ("bach/bwv252", 4, 1, "Am7/C"),
        ("bach/bwv318", 13, 2, "D"),
        ("bach/bwv291", 3, 3, "C"),
        ("bach/bwv86.6", 4, 2, "F#7"),
        ("bach/bwv351", 9, 3, "G"),
        ("bach/bwv66.6", 4, 1, "E/G#"),
        # The seventh falls as the bass moves (Nico, December 29, 2026).
        ("bach/bwv66.6", 7, 1, "G#m7b5/B"),
        ("bach/bwv66.6", 8, 3, "Bm"),
    ],
)
def test_the_beat_reads_the_chord_of_the_resolutions(
    identifier: str, bar: int, beat: int, symbol: str
) -> None:
    assert symbol_at(identifier, bar, beat) == symbol


@pytest.mark.parametrize(
    ("identifier", "bar", "beat", "tensions"),
    [
        ("bach/bwv66.6", 4, 1, [("F#4", "E4", "suspension")]),
        ("bach/bwv66.6", 7, 1, []),
        ("bach/bwv66.6", 7, 2, [("C#4", "B3", "suspension")]),
        ("bach/bwv66.6", 8, 3, [("E4", "D4", "suspension"), ("C#4", "B3", "suspension")]),
        ("bach/bwv318", 13, 2, [("G4", "F#4", "suspension")]),
        ("bach/bwv269", 12, 1, [("A4", "G4", "suspension")]),
        ("bach/bwv269", 15, 2, [("A4", "G4", "suspension")]),
        ("bach/bwv351", 9, 3, [("C4", "B3", "suspension")]),
        # Held from beat 1 and dissonant only from beat 3 (Nico, December 26, 2026).
        ("bach/bwv184.5", 4, 3, [("D4", "C#4", "suspension")]),
    ],
)
def test_the_beat_holds_its_tensions(
    identifier: str, bar: int, beat: int, tensions: list[tuple[str, str, str]]
) -> None:
    assert tensions_at(identifier, bar, beat) == tensions


def test_the_resolution_of_bar_7_of_bwv66_6_is_a_chord_tone() -> None:
    window = event_at("bach/bwv66.6", 7, 1).windows[0]
    following = next(
        event for event in events_of("bach/bwv66.6") if event.span.onset == window.span.end
    )

    assert "E#4" in [pitch_text(pitch) for pitch in following.windows[0].chord_tones]


def test_the_final_chord_of_bwv161_6_takes_its_third_from_the_recorders_under_the_fermata() -> None:
    last = events_of("bach/bwv161.6")[-1]

    reading = last.reading
    assert isinstance(reading, ChordIdentity)
    assert reading.symbol() == "E"
    third_from = {
        (note.stream.part_name, pitch_text(note.pitch))
        for window in last.windows
        for note in window.plane_notes
    }
    assert ("Recorders", "G#5") in third_from


@pytest.mark.slow
def test_no_note_under_a_fermata_was_a_surface_ornament_in_four_planes() -> None:
    settings = NonChordToneSettings()
    removed_under_a_fermata = []
    for identifier in distinct_corpus_chorales():
        score, texture = corpus_score(identifier), corpus_texture(identifier)
        if any(len(p.configuration.leaves()) != FOUR_PLANES for p in texture.phrases):
            continue
        for phrase in texture.phrases:
            notes = tuple(
                note
                for plane in phrase.configuration.leaves()
                for stream in plane.streams
                for note in sounding_notes(score, stream, phrase.phrase.span)
            )
            removed_under_a_fermata += [
                (identifier, tone)
                for tone in classify_dissonances(score, notes, settings).non_chord_tones
                if tone.note.fermata and tone.kind not in TENSION_KINDS
            ]

    assert removed_under_a_fermata == []
