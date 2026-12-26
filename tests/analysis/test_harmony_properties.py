"""Criterion 31 for readings: determinism and independence of the order of the parts."""

from hypothesis import HealthCheck, given, reject, settings
from hypothesis import strategies as st
from tests.strategies import scores

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.harmony import analyze_harmony, analyze_surface_harmony
from aretz_texture.analysis.settings import (
    HarmonicAnalysisSettings,
    NonChordToneSettings,
    TexturalAnalysisSettings,
)
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import SilentPhraseError
from aretz_texture.core.harmony import HarmonicAnalysis, HarmonicEvent
from aretz_texture.core.score import Score

HEAVY_EXAMPLES = 50  # the examples of these properties analyze two scores each
# As in the segmentation properties: the score is drawn and then analyzed twice inside the
# test, so the too_slow health check fires at random on a loaded machine; examples are capped.
HEAVY_SETTINGS = settings(
    max_examples=HEAVY_EXAMPLES, suppress_health_check=[HealthCheck.too_slow], deadline=None
)
# Above four planes the analysis assigns roles and judges supporting notes, so a large random
# score can pass the default deadline on a loaded machine; timing is not what is tested.
NO_DEADLINE = settings(deadline=None)


def surface_events(score: Score) -> tuple[HarmonicEvent, ...]:
    """Read the surface harmony of a score, discarding the generated ones without an attack."""
    try:
        texture = analyze_texture(score, TexturalAnalysisSettings())
    except SilentPhraseError:
        reject()
    return analyze_surface_harmony(score, texture, NonChordToneSettings())


@NO_DEADLINE
@given(scores())
def test_every_window_of_any_score_has_exactly_one_surface_event(score: Score) -> None:
    try:
        texture = analyze_texture(score, TexturalAnalysisSettings())
    except SilentPhraseError:
        reject()
    windows = segment_harmony(score, texture, NonChordToneSettings())

    events = analyze_surface_harmony(score, texture, NonChordToneSettings())

    assert [event.windows for event in events] == [(window,) for window in windows]


@NO_DEADLINE
@given(scores())
def test_two_runs_give_equal_events(score: Score) -> None:
    assert surface_events(score) == surface_events(score)


@HEAVY_SETTINGS
@given(st.data())
def test_permuting_the_parts_does_not_change_the_readings_or_the_spans(
    data: st.DataObject,
) -> None:
    score = data.draw(scores())
    order = data.draw(st.permutations(range(len(score.parts))))
    permuted = score.model_copy(update={"parts": tuple(score.parts[index] for index in order)})

    assert [(event.span, event.reading) for event in surface_events(permuted)] == [
        (event.span, event.reading) for event in surface_events(score)
    ]


def harmonic_analysis(score: Score) -> HarmonicAnalysis:
    """Analyze the harmony of a score, discarding the generated ones without an attack."""
    try:
        texture = analyze_texture(score, TexturalAnalysisSettings())
    except SilentPhraseError:
        reject()
    return analyze_harmony(score, texture, HarmonicAnalysisSettings())


@NO_DEADLINE
@given(scores())
def test_two_runs_give_equal_harmonic_analyses(score: Score) -> None:
    assert harmonic_analysis(score) == harmonic_analysis(score)


@HEAVY_SETTINGS
@given(st.data())
def test_permuting_the_parts_does_not_change_the_keys_or_the_level_2_events(
    data: st.DataObject,
) -> None:
    score = data.draw(scores())
    order = data.draw(st.permutations(range(len(score.parts))))
    permuted = score.model_copy(update={"parts": tuple(score.parts[index] for index in order)})

    def summary(analysis: HarmonicAnalysis) -> list[object]:
        return [
            (phrase.key, [(event.span, event.reading) for event in phrase.events])
            for phrase in analysis.phrases
        ]

    assert summary(harmonic_analysis(permuted)) == summary(harmonic_analysis(score))
