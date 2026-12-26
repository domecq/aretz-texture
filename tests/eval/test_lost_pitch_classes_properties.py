"""Spec 005, criterion 27: the guard does not depend on the order of the parts."""

import re

import pytest
from hypothesis import given, reject, settings
from hypothesis import strategies as st
from tests.strategies import scores

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import SilentPhraseError
from aretz_texture.core.score import Score
from aretz_texture.eval.lost_pitch_classes import LostPitchClassSettings, lost_pitch_class_lines

# The labels name the place of a part in the score, which a permutation changes.
STREAM_LABEL = re.compile(r"(?<=: |; )[^;:]*? \(part \d+, voice \d+\) ")


def unlabelled_lines(score: Score, *, with_windows: bool) -> list[tuple[str, list[str]]]:
    """Return each line as its place and name, and its carriers without their streams.

    Without windows nothing is taken, so every strong pitch class of the score has a line.
    """
    try:
        texture = analyze_texture(score, TexturalAnalysisSettings())
    except SilentPhraseError:
        reject()
    windows = segment_harmony(score, texture, NonChordToneSettings()) if with_windows else ()
    lines = lost_pitch_class_lines("any", score, texture, windows, LostPitchClassSettings())
    split = [STREAM_LABEL.sub("", text).rsplit(": ", maxsplit=1) for text in lines]
    return [(place, sorted(carriers.split("; "))) for place, carriers in split]


@pytest.mark.parametrize("with_windows", [True, False], ids=["lost", "strong"])
@settings(deadline=None)
@given(data=st.data(), score=scores())
def test_permuting_the_parts_does_not_change_the_guard_lines(
    with_windows: bool, data: st.DataObject, score: Score
) -> None:
    order = data.draw(st.permutations(range(len(score.parts))))
    permuted = score.model_copy(update={"parts": tuple(score.parts[index] for index in order)})

    assert unlabelled_lines(permuted, with_windows=with_windows) == unlabelled_lines(
        score, with_windows=with_windows
    )
