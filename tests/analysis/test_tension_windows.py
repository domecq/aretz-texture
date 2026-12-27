"""Spec 005, section 3.6: the windows of a phrase with tensions and color tones."""

from tests.analysis.harmony_scores import EIGHTH, pitch_text
from tests.analysis.tension_scores import (
    BEAT,
    RESOLVED,
    cadential_four_three,
    falling_c,
    g_chord_with,
)
from tests.core_builders import event

from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import ChordIdentity, ColorRule, HarmonicEvent
from aretz_texture.core.score import Score


def event_at_the_beat(score: Score) -> HarmonicEvent:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    events = analyze_surface_harmony(score, texture, NonChordToneSettings())
    return next(event for event in events if event.span.onset <= BEAT < event.span.end)


def symbol_at_the_beat(score: Score) -> str:
    reading = event_at_the_beat(score).reading
    assert isinstance(reading, ChordIdentity)
    return reading.symbol()


def tensions_at_the_beat(score: Score) -> list[tuple[int, str]]:
    (window,) = event_at_the_beat(score).windows
    return [
        (tension.plane_number, pitch_text(tension.tone.note.pitch)) for tension in window.tensions
    ]


def test_a_four_three_prepared_by_a_six_four_reads_the_chord_of_its_resolution() -> None:
    score = cadential_four_three(prepared=True)

    assert symbol_at_the_beat(score) == "D"


def test_an_appoggiatura_reads_the_chord_of_its_resolution() -> None:
    score = cadential_four_three(prepared=False)

    assert symbol_at_the_beat(score) == "D"


def test_a_window_records_its_tensions_with_the_plane_that_sounds_them() -> None:
    upper = [event(BEAT, EIGHTH, "F4"), event(RESOLVED, 8 - RESOLVED, "E4")]

    assert tensions_at_the_beat(g_chord_with(upper)) == [(1, "F4")]


def test_a_window_records_its_color_tones_and_names_them_in_the_chord() -> None:
    score = falling_c(BEAT + 1, ("C3", "D3"), ("E4", "F4"), ("G4", "A4"))

    (window,) = event_at_the_beat(score).windows

    assert symbol_at_the_beat(score) == "Dm7"
    assert [tone.rule for tone in window.color_tones] == [ColorRule.CHORD_MEMBER]
