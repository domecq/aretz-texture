"""Spec 005, criterion 7: the models of tensions and color tones."""

from fractions import Fraction

import pytest
from pydantic import ValidationError
from tests.core_builders import harmonic_window, spelled_pitch

from aretz_texture.core.harmony import (
    TENSION_KINDS,
    ColorRule,
    ColorTone,
    DissonanceClassification,
    HarmonicWindow,
    NonChordTone,
    NonChordToneKind,
    PlaneTension,
    SoundingNote,
)
from aretz_texture.core.texture import StreamReference


def note(onset: int = 0, end: int = 1, pitch: str = "F4") -> SoundingNote:
    stream = StreamReference(part_number=1, voice_number=1, part_name=None)
    return SoundingNote(
        stream=stream, pitch=spelled_pitch(pitch), onset=Fraction(onset), end=Fraction(end)
    )


def tension(onset: int = 0, kind: NonChordToneKind = NonChordToneKind.APPOGGIATURA) -> NonChordTone:
    return NonChordTone(
        note=note(onset, onset + 1),
        kind=kind,
        from_onset=Fraction(onset),
        resolution=spelled_pitch("E4"),
    )


def window_with(*tensions: PlaneTension, tones: tuple[NonChordTone, ...]) -> HarmonicWindow:
    fields = harmonic_window(("E4",), end=4).model_dump()
    return HarmonicWindow.model_validate({**fields, "non_chord_tones": tones, "tensions": tensions})


def test_the_tension_kinds_are_the_suspension_and_the_appoggiatura() -> None:
    assert {NonChordToneKind.SUSPENSION, NonChordToneKind.APPOGGIATURA} == TENSION_KINDS


def test_an_appoggiatura_needs_a_resolution() -> None:
    with pytest.raises(ValidationError):
        NonChordTone(
            note=note(), kind=NonChordToneKind.APPOGGIATURA, from_onset=Fraction(0), resolution=None
        )


@pytest.mark.parametrize("kind", [NonChordToneKind.PASSING, NonChordToneKind.NEIGHBOR])
def test_a_resolution_outside_the_tension_kinds_is_rejected(kind: NonChordToneKind) -> None:
    with pytest.raises(ValidationError):
        tension(kind=kind)


def test_a_note_carries_no_fermata_unless_said() -> None:
    assert not note().fermata


def test_a_window_has_no_tensions_nor_color_tones_by_default() -> None:
    window = harmonic_window(("E4",))

    assert (window.tensions, window.color_tones) == ((), ())


def test_a_window_tension_must_be_one_of_its_non_chord_tones() -> None:
    with pytest.raises(ValidationError):
        window_with(PlaneTension(plane_number=1, tone=tension()), tones=())


def test_a_window_tension_must_have_a_tension_kind() -> None:
    passing = NonChordTone(
        note=note(), kind=NonChordToneKind.PASSING, from_onset=Fraction(0), resolution=None
    )

    with pytest.raises(ValidationError):
        window_with(PlaneTension(plane_number=1, tone=passing), tones=(passing,))


def test_a_window_tension_lies_on_a_plane_of_the_window() -> None:
    tone = tension()

    with pytest.raises(ValidationError):
        window_with(PlaneTension(plane_number=2, tone=tone), tones=(tone,))


def test_window_tensions_are_ordered_by_the_onset_they_start_at() -> None:
    first, second = tension(0), tension(1)

    with pytest.raises(ValidationError):
        window_with(
            PlaneTension(plane_number=1, tone=second),
            PlaneTension(plane_number=1, tone=first),
            tones=(first, second),
        )


@pytest.mark.parametrize(
    "model",
    [
        ColorTone(note=note(), rule=ColorRule.CHORD_MEMBER, onset=Fraction(0)),
        DissonanceClassification(non_chord_tones=(), color_tones=()),
        PlaneTension(plane_number=1, tone=tension()),
    ],
)
def test_the_new_models_are_immutable(
    model: ColorTone | DissonanceClassification | PlaneTension,
) -> None:
    field = next(iter(type(model).model_fields))

    with pytest.raises(ValidationError):
        setattr(model, field, None)
