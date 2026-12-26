from fractions import Fraction

import pytest
from pydantic import ValidationError

from aretz_texture.analysis.settings import (
    DoublingSettings,
    FeatureSettings,
    KeySettings,
    NonChordToneSettings,
    PhraseSegmentationSettings,
    TexturalAnalysisSettings,
)


def test_defaults_are_those_of_spec_002() -> None:
    settings = TexturalAnalysisSettings()

    assert settings.phrases.minimum_fermata_voices == 1
    assert settings.doublings.minimum_coinciding_attack_proportion == Fraction(9, 10)
    assert settings.features.linear_interval_classes == frozenset({0, 3, 4, 5, 7, 8, 9})
    assert settings.features.minimum_parallel_motion_proportion == Fraction(9, 10)
    assert settings.features.minimum_linear_attack_proportion == Fraction(1)
    assert settings.features.minimum_divergent_tactus_spans == 1


def test_phrase_settings_are_immutable() -> None:
    settings = PhraseSegmentationSettings()

    with pytest.raises(ValidationError):
        settings.minimum_fermata_voices = 2  # pyright: ignore[reportAttributeAccessIssue]


def test_doubling_settings_are_immutable() -> None:
    settings = DoublingSettings()

    with pytest.raises(ValidationError):
        settings.minimum_coinciding_attack_proportion = Fraction(1)  # pyright: ignore[reportAttributeAccessIssue]


def test_feature_settings_are_immutable() -> None:
    settings = FeatureSettings()

    with pytest.raises(ValidationError):
        settings.minimum_divergent_tactus_spans = 2  # pyright: ignore[reportAttributeAccessIssue]


def test_the_bundle_of_settings_is_immutable() -> None:
    settings = TexturalAnalysisSettings()

    with pytest.raises(ValidationError):
        settings.phrases = PhraseSegmentationSettings(minimum_fermata_voices=2)  # pyright: ignore[reportAttributeAccessIssue]


def test_settings_can_be_overridden_by_name() -> None:
    settings = DoublingSettings(minimum_coinciding_attack_proportion=Fraction(1))

    assert settings.minimum_coinciding_attack_proportion == 1


@pytest.mark.parametrize(
    "proportion", [Fraction(0), Fraction(-1, 10), Fraction(11, 10), Fraction(9)]
)
def test_doubling_proportion_outside_zero_to_one_is_rejected(proportion: Fraction) -> None:
    with pytest.raises(ValidationError):
        DoublingSettings(minimum_coinciding_attack_proportion=proportion)


@pytest.mark.parametrize(
    "field", ["minimum_parallel_motion_proportion", "minimum_linear_attack_proportion"]
)
@pytest.mark.parametrize("proportion", [Fraction(0), Fraction(-1, 10), Fraction(11, 10)])
def test_feature_proportion_outside_zero_to_one_is_rejected(
    field: str, proportion: Fraction
) -> None:
    with pytest.raises(ValidationError):
        FeatureSettings.model_validate({field: proportion})


@pytest.mark.parametrize("count", [0, -1])
def test_minimum_fermata_voices_below_one_is_rejected(count: int) -> None:
    with pytest.raises(ValidationError):
        PhraseSegmentationSettings(minimum_fermata_voices=count)


@pytest.mark.parametrize("count", [0, -1])
def test_minimum_divergent_tactus_spans_below_one_is_rejected(count: int) -> None:
    with pytest.raises(ValidationError):
        FeatureSettings(minimum_divergent_tactus_spans=count)


@pytest.mark.parametrize("interval_class", [-1, 12])
def test_interval_class_outside_the_octave_is_rejected(interval_class: int) -> None:
    with pytest.raises(ValidationError):
        FeatureSettings(linear_interval_classes=frozenset({0, interval_class}))


def test_proportion_of_exactly_one_is_accepted() -> None:
    settings = FeatureSettings(minimum_parallel_motion_proportion=Fraction(1))

    assert settings.minimum_parallel_motion_proportion == 1


def test_non_chord_tone_defaults_are_those_of_spec_003() -> None:
    settings = NonChordToneSettings()

    assert settings.maximum_unaccented_duration == Fraction(1, 2)
    assert settings.maximum_suspension_duration == Fraction(1)
    assert settings.maximum_melodic_step_semitones == 2


def test_non_chord_tone_settings_are_immutable() -> None:
    settings = NonChordToneSettings()

    with pytest.raises(ValidationError):
        settings.maximum_melodic_step_semitones = 1  # pyright: ignore[reportAttributeAccessIssue]


@pytest.mark.parametrize("field", ["maximum_unaccented_duration", "maximum_suspension_duration"])
@pytest.mark.parametrize("proportion", [Fraction(0), Fraction(-1, 10), Fraction(11, 10)])
def test_non_chord_tone_duration_outside_zero_to_one_is_rejected(
    field: str, proportion: Fraction
) -> None:
    with pytest.raises(ValidationError):
        NonChordToneSettings.model_validate({field: proportion})


@pytest.mark.parametrize("semitones", [0, 4])
def test_a_melodic_step_outside_one_to_three_semitones_is_rejected(semitones: int) -> None:
    with pytest.raises(ValidationError):
        NonChordToneSettings(maximum_melodic_step_semitones=semitones)


def test_the_cadence_limits_the_key_by_default_and_the_last_phrase_closes_on_its_tonic() -> None:
    settings = KeySettings()

    assert settings.cadence_limits_key
    assert settings.final_phrase_closes_on_tonic


def test_key_settings_are_immutable() -> None:
    settings = KeySettings()

    with pytest.raises(ValidationError):
        settings.cadence_limits_key = False  # pyright: ignore[reportAttributeAccessIssue]


@pytest.mark.parametrize("proportion", [Fraction(0), Fraction(11, 10), Fraction(2)])
def test_a_supporting_note_duration_outside_zero_to_one_tactus_is_rejected(
    proportion: Fraction,
) -> None:
    with pytest.raises(ValidationError):
        NonChordToneSettings(minimum_supporting_chord_tone_duration=proportion)


@pytest.mark.parametrize(
    "field", ["maximum_appoggiatura_duration", "minimum_sustained_pitch_class_duration"]
)
def test_the_dissonance_durations_are_half_a_tactus_by_default(field: str) -> None:
    assert getattr(NonChordToneSettings(), field) == Fraction(1, 2)


@pytest.mark.parametrize(
    "field", ["maximum_appoggiatura_duration", "minimum_sustained_pitch_class_duration"]
)
@pytest.mark.parametrize("duration", [Fraction(0), Fraction(3, 2)])
def test_a_dissonance_duration_outside_zero_to_one_tactus_is_rejected(
    field: str, duration: Fraction
) -> None:
    with pytest.raises(ValidationError):
        NonChordToneSettings.model_validate({field: duration})
