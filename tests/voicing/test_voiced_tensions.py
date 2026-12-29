"""Spec 005, criterion 22: the tensions each voice takes from its plane."""

from fractions import Fraction

from tests.core_builders import plane_event, spelled_pitch

from aretz_texture.core.harmony import (
    GranularityLevel,
    HarmonicEvent,
    HarmonicWindow,
    NonChordTone,
    NonChordToneKind,
    PlaneTension,
    SoundingNote,
)
from aretz_texture.core.reduction import VoicedTension, VoiceName
from aretz_texture.core.texture import StreamReference, TimeSpan
from aretz_texture.voicing.planes import voice_from_planes


def suspension(
    plane_number: int,
    onset: int,
    end: int,
    pitches: tuple[str, str] = ("F4", "E4"),
) -> PlaneTension:
    """Return a suspension judged and attacked at `onset`, of the stream of the plane."""
    note = SoundingNote(
        stream=StreamReference(part_number=plane_number, voice_number=1, part_name=None),
        pitch=spelled_pitch(pitches[0]),
        onset=Fraction(onset),
        end=Fraction(end),
    )
    tone = NonChordTone(
        note=note,
        kind=NonChordToneKind.SUSPENSION,
        from_onset=Fraction(onset),
        resolution=spelled_pitch(pitches[1]),
    )
    return PlaneTension(plane_number=plane_number, tone=tone)


def with_note(tension: PlaneTension, **changes: object) -> PlaneTension:
    """Return the tension with fields of its sounding note changed."""
    note = tension.tone.note.model_copy(update=changes)
    tone = tension.tone.model_copy(update={"note": note})
    return tension.model_copy(update={"tone": tone})


def window_with(event: HarmonicEvent, *tensions: PlaneTension) -> HarmonicEvent:
    window = event.windows[0]
    holding = HarmonicWindow.model_validate(
        dict(window) | {"tensions": tensions, "non_chord_tones": tuple(t.tone for t in tensions)}
    )
    return HarmonicEvent.model_validate(dict(event) | {"windows": (holding,)})


def chord_event(onset: int, end: int, *tensions: PlaneTension) -> HarmonicEvent:
    return window_with(plane_event(onset, end, "C5", "E4", "G3", "C3"), *tensions)


def voiced_tensions(*events: HarmonicEvent) -> tuple[VoicedTension, ...]:
    return voice_from_planes(events).chords[0].tensions


def test_a_voice_takes_the_tension_of_its_plane_note_stream() -> None:
    held = suspension(2, onset=1, end=2)

    assert voiced_tensions(chord_event(1, 3, held)) == (
        VoicedTension(
            voice=VoiceName.ALTO,
            pitch=spelled_pitch("F4"),
            onset=Fraction(1),
            resolution=spelled_pitch("E4"),
            resolution_onset=Fraction(2),
            tied_into=False,
        ),
    )


def test_a_dissonance_attacked_before_its_tactus_onset_is_tied_into() -> None:
    held = with_note(suspension(2, onset=1, end=2), onset=Fraction(0))

    assert voiced_tensions(chord_event(1, 3, held))[0].tied_into


def test_a_tension_of_another_stream_of_the_plane_is_not_shown() -> None:
    other = StreamReference(part_number=5, voice_number=1, part_name=None)
    fused = with_note(suspension(2, onset=1, end=2), stream=other)

    assert voiced_tensions(chord_event(1, 3, fused)) == ()


def test_a_tension_that_resolves_after_the_chord_is_cut_at_its_end() -> None:
    held = suspension(2, onset=1, end=4)

    assert voiced_tensions(chord_event(1, 3, held))[0].resolution_onset == Fraction(3)


def test_a_merged_event_takes_the_tensions_of_every_window_by_voice_then_onset() -> None:
    later_alto = suspension(2, onset=2, end=3)
    soprano = suspension(1, onset=2, end=3, pitches=("D5", "C5"))
    first = chord_event(1, 2)
    second = chord_event(2, 4, soprano, later_alto)
    merged = HarmonicEvent(
        level=GranularityLevel.HARMONIC_RHYTHM,
        span=TimeSpan(onset=Fraction(1), end=Fraction(4)),
        reading=first.reading,
        windows=(*first.windows, *second.windows),
        children=(first, second),
    )

    shown = voiced_tensions(merged)

    assert [(t.voice, t.onset) for t in shown] == [(VoiceName.SOPRANO, 2), (VoiceName.ALTO, 2)]
