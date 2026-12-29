"""Roles and readings of the corpus: criteria 2, 6, 8, 11, 12 and 13 of spec 004."""

from fractions import Fraction
from functools import cache

import pytest
from tests.analysis.harmony_scores import pitch_text
from tests.corpus_scores import corpus_score, corpus_texture, distinct_corpus_chorales

from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.metric_grid import tactus_position
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.harmony import ChordIdentity, HarmonicEvent, NonChordToneKind
from aretz_texture.core.texture import PlaneRole, RoleRule, register_roles

# The 13 chorales whose choir sings throughout, and the four that need a later slice.
CHOIR_NUMBERS = (
    ("27.6", "161.6", "172.6", "136.6", "19.7", "91.6", "250"),  # voices and instruments
    ("112.5", "251", "252", "190.7", "70.11", "29.8"),  # with doublings or brass
)
CHOIR_THROUGHOUT = tuple(f"bach/bwv{number}" for group in CHOIR_NUMBERS for number in group)
WITH_STRETCHES = tuple(
    f"bach/bwv{number}" for number in ("248.23-2", "248.9-1", "248.42-4", "41.6")
)
FALLBACKS = {RoleRule.HIGHEST_PLANE, RoleRule.LOWEST_PLANE}


@cache
def surface_events(identifier: str) -> tuple[HarmonicEvent, ...]:
    return analyze_surface_harmony(
        corpus_score(identifier), corpus_texture(identifier), NonChordToneSettings()
    )


def event_at(identifier: str, bar: int, tactus: int) -> HarmonicEvent:
    """Return the level 1 event sounding at the onset of a tactus."""
    score = corpus_score(identifier)
    onsets = [
        (tactus_position(score, event.span.onset), event) for event in surface_events(identifier)
    ]
    return [event for position, event in onsets if position <= (bar, tactus, Fraction(0))][-1]


def symbol_at(identifier: str, bar: int, tactus: int) -> str:
    reading = event_at(identifier, bar, tactus).reading
    assert isinstance(reading, ChordIdentity), reading
    return reading.symbol()


def parts_with_role(identifier: str, role: PlaneRole) -> set[str]:
    """Return the names of the parts that have a role in some phrase of more than four planes."""
    return {
        stream.part_name or ""
        for phrase in corpus_texture(identifier).phrases
        if len(phrase.roles.planes) > 4
        for plane, leaf in zip(phrase.roles.planes, phrase.configuration.leaves(), strict=True)
        if plane.role is role
        for stream in leaf.streams
    }


@pytest.mark.slow
def test_every_phrase_of_at_most_four_planes_takes_its_roles_by_register() -> None:
    for identifier in distinct_corpus_chorales():
        for phrase in corpus_texture(identifier).phrases:
            if len(phrase.configuration.leaves()) <= 4:
                assert phrase.roles == register_roles(phrase.configuration), identifier


def test_bwv27_6_has_soprano_1_as_melody_and_soprano_2_as_an_inner_line() -> None:
    assert parts_with_role("bach/bwv27.6", PlaneRole.MELODY) == {"Soprano 1"}
    assert "Soprano 2" in parts_with_role("bach/bwv27.6", PlaneRole.INNER_LINE)


@pytest.mark.parametrize("identifier", ["bach/bwv161.6", "bach/bwv172.6", "bach/bwv70.11"])
def test_a_descant_above_the_soprano_is_never_the_melody(identifier: str) -> None:
    assert parts_with_role(identifier, PlaneRole.MELODY) == {"Soprano"}


@pytest.mark.parametrize(
    ("identifier", "doubling"),
    [("bach/bwv112.5", "Cornet 1"), ("bach/bwv251", "Cornet 1"), ("bach/bwv252", "Horn 1")],
)
def test_the_wind_fused_with_the_soprano_is_a_supporting_stream(
    identifier: str, doubling: str
) -> None:
    for phrase in corpus_texture(identifier).phrases:
        melody = next(p for p in phrase.roles.planes if p.role is PlaneRole.MELODY)
        assert phrase.roles.melody_stream is not None
        assert phrase.roles.melody_stream.part_name == "Soprano"
        assert doubling not in {stream.part_name for stream in melody.kept_streams}


@pytest.mark.parametrize(
    "identifier", ["bach/bwv29.8", "bach/bwv91.6", "bach/bwv19.7", "bach/bwv190.7"]
)
def test_timpani_are_percussion_wherever_they_sound(identifier: str) -> None:
    for phrase in corpus_texture(identifier).phrases:
        for plane, leaf in zip(phrase.roles.planes, phrase.configuration.leaves(), strict=True):
            drums = [s for s in leaf.streams if s.part_name == "Timpani"]
            if drums and len(phrase.roles.planes) > 4:
                assert plane.role is PlaneRole.PERCUSSION


@pytest.mark.parametrize("identifier", CHOIR_THROUGHOUT)
def test_a_choir_chorale_has_a_vocal_melody_and_bass_and_no_instrumental_stretch(
    identifier: str,
) -> None:
    for phrase in corpus_texture(identifier).phrases:
        assert phrase.roles.instrumental_stretches == ()
        assert not FALLBACKS & {plane.rule for plane in phrase.roles.planes}


@pytest.mark.parametrize("identifier", WITH_STRETCHES)
def test_a_chorale_of_a_later_slice_has_an_instrumental_stretch(identifier: str) -> None:
    assert any(phrase.roles.instrumental_stretches for phrase in corpus_texture(identifier).phrases)


def test_the_soprano_gives_the_melody_plane_note_where_the_cornett_differs() -> None:
    window = event_at("bach/bwv112.5", 6, 2).windows[0]

    # The A4 falls as the bass leaves D, so it is the seventh of the chord that sounds.
    assert symbol_at("bach/bwv112.5", 6, 2) == "Bm7b5/D"
    assert pitch_text(window.plane_notes[0].pitch) == "A4"


@pytest.mark.parametrize(
    ("identifier", "bar", "tactus", "symbol"),
    [
        ("bach/bwv251", 1, 2, "D7"),
        ("bach/bwv172.6", 6, 2, "C7"),
        ("bach/bwv19.7", 11, 1, "C7/E"),
        ("bach/bwv91.6", 5, 1, "D7/A"),
        ("bach/bwv190.7", 6, 1, "Bm"),
        ("bach/bwv136.6", 1, 4, "C#m7b5/G"),
        ("bach/bwv70.11", 2, 2, "G7"),
        ("bach/bwv161.6", 2, 1, "Dm7/F"),
        ("bach/bwv29.8", 6, 3, "A7/G"),
        ("bach/bwv91.6", 8, 1, "Am"),
        ("bach/bwv252", 4, 1, "Am7/C"),
    ],
)
def test_the_readings_of_the_cases_of_the_draft(
    identifier: str, bar: int, tactus: int, symbol: str
) -> None:
    assert symbol_at(identifier, bar, tactus) == symbol


def test_the_timpani_d_of_bwv91_6_bar_8_is_an_accent() -> None:
    window = event_at("bach/bwv91.6", 8, 1).windows[0]

    accents = [
        pitch_text(drum.note.pitch) for drum in window.percussion_notes if not drum.reinforces
    ]
    assert accents == ["D3"]


def test_the_horn_g_of_bwv252_bar_4_counts_with_the_alto_that_takes_it_over() -> None:
    window = event_at("bach/bwv252", 4, 1).windows[0]

    ornaments = [
        pitch_text(tone.note.pitch)
        for tone in window.non_chord_tones
        if tone.kind is NonChordToneKind.SUPPORTING_ORNAMENT
    ]
    assert "G4" not in ornaments
