"""Spec 005, criterion 27 and section 5: properties of the voiced tensions."""

from hypothesis import given, reject
from hypothesis import strategies as st
from tests.analysis.test_tension_properties import RELAXED, Inserted, scores_with_tensions

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import UnsupportedTextureError
from aretz_texture.core.harmony import GranularityLevel
from aretz_texture.core.reduction import VoicedChord
from aretz_texture.core.score import Score
from aretz_texture.voicing.planes import voice_from_planes

LEVELS = st.sampled_from([GranularityLevel.SURFACE, GranularityLevel.HARMONIC_RHYTHM])
STEP_APART = 1  # staff positions between a dissonance and its resolution


def voiced_chords(score: Score, level: GranularityLevel) -> tuple[VoicedChord, ...]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())
    try:
        return voice_from_planes(analysis.cut(level)).chords
    except UnsupportedTextureError:
        reject()  # voices an octave apart throughout are one plane (spec 002)


@RELAXED
@given(st.permutations(range(4)), scores_with_tensions(), LEVELS)
def test_permuting_the_parts_does_not_change_the_voiced_tensions(
    order: list[int], drawn: Inserted, level: GranularityLevel
) -> None:
    score = drawn.with_tension
    permuted = score.model_copy(update={"parts": tuple(score.parts[index] for index in order)})

    expected = [chord.tensions for chord in voiced_chords(score, level)]

    assert [chord.tensions for chord in voiced_chords(permuted, level)] == expected


@RELAXED
@given(scores_with_tensions(), LEVELS)
def test_the_inserted_dissonance_is_voiced_once_and_resolves_by_step(
    drawn: Inserted, level: GranularityLevel
) -> None:
    tensions = [t for chord in voiced_chords(drawn.with_tension, level) for t in chord.tensions]

    (tension,) = tensions
    positions = [
        pitch.octave * 7 + "CDEFGAB".index(pitch.step)
        for pitch in (tension.pitch, tension.resolution)
    ]
    assert abs(positions[0] - positions[1]) == STEP_APART
