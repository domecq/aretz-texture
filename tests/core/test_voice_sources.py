"""Spec 004, section 4.6 and criterion 17: voice sources, chord members and refusals."""

from fractions import Fraction

import pytest
from pydantic import ValidationError
from tests.core_builders import spelled_pitch
from tests.texture_builders import stream

from aretz_texture.core.harmony import ChordIdentity, ChordMember, ChordQuality, PitchName
from aretz_texture.core.reduction import VoicedChord, VoiceName, VoiceSource
from aretz_texture.core.texture import TimeSpan


def voiced(*sources: VoiceSource, alto: str | None = "F4") -> VoicedChord:
    return VoicedChord(
        span=TimeSpan(onset=Fraction(0), end=Fraction(1)),
        soprano=spelled_pitch("B4"),
        alto=None if alto is None else spelled_pitch(alto),
        tenor=None,
        bass=None,
        fermata=False,
        sources=sources,
    )


def alto_source(pitch: str, octave_shift: int) -> VoiceSource:
    return VoiceSource(
        voice=VoiceName.ALTO,
        stream=stream(1),
        source_pitch=spelled_pitch(pitch),
        octave_shift=octave_shift,
    )


def test_the_new_fields_of_a_voiced_chord_default_to_empty() -> None:
    chord = voiced()

    assert (chord.sources, chord.source_lowest, chord.omitted) == ((), None, ())


def test_a_source_an_octave_above_its_voice_has_shift_minus_one() -> None:
    source = alto_source("F5", -1)

    assert voiced(source).sources == (source,)


@pytest.mark.parametrize(("pitch", "shift"), [("F5", 0), ("F#5", -1), ("E5", -1)])
def test_a_source_must_be_the_voice_pitch_moved_by_its_shift(pitch: str, shift: int) -> None:
    with pytest.raises(ValidationError, match="source"):
        voiced(alto_source(pitch, shift))


def test_a_resting_voice_has_no_source() -> None:
    with pytest.raises(ValidationError, match="rests"):
        voiced(alto_source("F4", 0), alto=None)


def test_a_voice_has_at_most_one_source() -> None:
    with pytest.raises(ValidationError, match="one source"):
        voiced(alto_source("F4", 0), alto_source("F5", -1))


def name(text: str) -> PitchName:
    pitch = spelled_pitch(f"{text}4")
    return PitchName(step=pitch.step, alter=pitch.alter)


def chord(root: str, quality: ChordQuality) -> ChordIdentity:
    return ChordIdentity(root=name(root), quality=quality, bass=name(root), inversion=0)


@pytest.mark.parametrize(
    ("note", "member"),
    [
        ("G", ChordMember.ROOT),
        ("B", ChordMember.THIRD),
        ("D", ChordMember.FIFTH),
        ("F", ChordMember.SEVENTH),
        ("A", None),
    ],
)
def test_a_chord_member_is_named_by_its_letters_above_the_root(
    note: str, member: ChordMember | None
) -> None:
    assert chord("G", ChordQuality.DOMINANT_SEVENTH).member(name(note)) is member


def test_a_triad_has_no_seventh() -> None:
    assert chord("G", ChordQuality.MAJOR).member(name("F")) is None
