"""Spec 004, section 4.9: which phrases the voicing by roles refuses, and why."""

from fractions import Fraction

from tests.analysis.ensemble_scores import ensemble, held
from tests.analysis.harmony_scores import line

from aretz_texture.analysis.settings import TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import UnsupportedTextureError, VoicingRefusal
from aretz_texture.core.reduction import PhraseRefusal
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TimeSpan
from aretz_texture.voicing.roles import refused_phrases


def refusals_of(score: Score) -> tuple[PhraseRefusal, ...]:
    return refused_phrases(analyze_texture(score, TexturalAnalysisSettings()))


def refusal(
    plane_count: int, reason: VoicingRefusal, stretch: TimeSpan | None = None
) -> PhraseRefusal:
    return PhraseRefusal(phrase_number=1, plane_count=plane_count, reason=reason, stretch=stretch)


def test_a_phrase_of_four_planes_is_not_refused() -> None:
    score = ensemble(
        ("Violin", held("G5")), ("Oboe", held("E5")), ("Viola", held("C4")), ("Cello", held("A2"))
    )

    assert refusals_of(score) == ()


def test_a_phrase_of_fewer_than_four_planes_is_refused_for_its_plane_count() -> None:
    score = ensemble(("Soprano", held("G5")), ("Alto", held("E5")), ("Bass", held("C3")))

    assert refusals_of(score) == (refusal(3, VoicingRefusal.PLANE_COUNT),)


def test_a_five_plane_phrase_without_a_vocal_soprano_is_refused() -> None:
    score = ensemble(
        ("Violin", held("G5")),
        ("Alto", held("E5")),
        ("Tenor", held("D4")),
        ("Oboe", held("B3")),
        ("Bass", held("C3")),
    )

    assert refusals_of(score) == (refusal(5, VoicingRefusal.NO_VOCAL_MELODY),)


def test_a_five_plane_phrase_without_a_vocal_or_continuo_bass_is_refused() -> None:
    score = ensemble(
        ("Soprano", held("G5")),
        ("Alto", held("E5")),
        ("Tenor", held("D4")),
        ("Oboe", held("B3")),
        ("Cello", held("C3")),
    )

    assert refusals_of(score) == (refusal(5, VoicingRefusal.NO_VOCAL_OR_CONTINUO_BASS),)


def test_an_instrumental_stretch_is_refused_and_reported_with_its_span() -> None:
    score = ensemble(
        ("Violin", line(*(("A5", 1), ("F5", 1)) * 4)),
        ("Soprano", line(("G5", 2), (None, 2), ("G5", 4))),
        ("Alto", held("E4")),
        ("Tenor", held("D4")),
        ("Bass", held("C3")),
    )

    stretch = TimeSpan(onset=Fraction(2), end=Fraction(4))
    assert refusals_of(score) == (refusal(5, VoicingRefusal.INSTRUMENTAL_STRETCH, stretch),)


def test_an_unsupported_texture_is_a_plane_count_refusal_unless_said_otherwise() -> None:
    error = UnsupportedTextureError("refused", 2, 3)

    assert error.reason is VoicingRefusal.PLANE_COUNT
