"""Criterion 24: the key of a phrase by the Krumhansl and Kessler profiles."""

from fractions import Fraction

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st
from pydantic import ValidationError
from tests.core_builders import spelled_pitch

from aretz_texture.analysis.keys import phrase_key
from aretz_texture.analysis.settings import KeySettings
from aretz_texture.core.harmony import (
    ALL_KEYS,
    KeyCandidate,
    LocalKey,
    Mode,
    PitchName,
    SoundingNote,
)
from aretz_texture.core.score import KeySignatureChange
from aretz_texture.core.texture import StreamReference

STREAM = StreamReference(part_number=1, voice_number=1, part_name=None)
NO_SIGNATURE = KeySignatureChange(onset=Fraction(0), sharps=0)
SETTINGS = KeySettings()


def notes_of(*pitches: tuple[str, Fraction | int]) -> tuple[SoundingNote, ...]:
    """Return consecutive notes of the given pitches and durations."""
    notes: list[SoundingNote] = []
    cursor = Fraction(0)
    for pitch, duration in pitches:
        notes.append(
            SoundingNote(
                stream=STREAM,
                pitch=spelled_pitch(pitch),
                onset=cursor,
                end=cursor + Fraction(duration),
            )
        )
        cursor += Fraction(duration)
    return tuple(notes)


def key_of(
    *pitches: tuple[str, Fraction | int], sharps: int = 0, settings: KeySettings = SETTINGS
) -> LocalKey:
    return phrase_key(
        notes_of(*pitches), KeySignatureChange(onset=Fraction(0), sharps=sharps), settings
    )


def name(text: str) -> PitchName:
    return PitchName(step=text[0], alter={"#": 1, "b": -1}.get(text[1:2], 0))  # pyright: ignore[reportArgumentType]


def test_the_c_major_scale_is_in_c_major() -> None:
    scale = [(f"{step}4", 1) for step in "CDEFGAB"]

    assert key_of(*scale) == LocalKey(tonic=name("C"), mode=Mode.MAJOR)


def test_the_a_harmonic_minor_scale_is_in_a_minor() -> None:
    scale = [("A3", 2), ("B3", 1), ("C4", 1), ("D4", 1), ("E4", 2), ("F4", 1), ("G#4", 1)]

    assert key_of(*scale) == LocalKey(tonic=name("A"), mode=Mode.MINOR)


def test_the_tonic_takes_the_spelling_of_the_pitch_class_with_the_longest_duration() -> None:
    scale = [("Db4", 3), ("Eb4", 1), ("F4", 1), ("Gb4", 1), ("Ab4", 2), ("Bb4", 1), ("C5", 1)]

    assert key_of(*scale, sharps=-5).tonic == name("Db")


def test_an_absent_tonic_takes_the_spelling_with_fewest_accidentals_in_its_key_signature() -> None:
    # Only the dominant triad sounds, a pitch class set that keys of the C major area claim.
    tonic = key_of(("G4", 4), ("B4", 2), ("D5", 2)).tonic

    assert tonic.text() in {"G", "C"}


def test_an_equal_correlation_goes_to_the_key_closest_to_the_key_signature() -> None:
    # Equal weights on all twelve pitch classes correlate with no key (zero covariance), so
    # every key ties and the reference signature decides.
    chromatic = [
        (step, 1)
        for step in ("C4", "C#4", "D4", "D#4", "E4", "F4", "F#4", "G4", "G#4", "A4", "A#4", "B4")
    ]

    assert key_of(*chromatic, sharps=2).tonic == name("D")
    assert key_of(*chromatic, sharps=-3).tonic == name("D#")  # as the phrase spells it


def test_after_the_signature_distance_major_comes_before_minor() -> None:
    chromatic = [
        (step, 1)
        for step in ("C4", "C#4", "D4", "D#4", "E4", "F4", "F#4", "G4", "G#4", "A4", "A#4", "B4")
    ]

    assert key_of(*chromatic, sharps=0).mode is Mode.MAJOR


def test_the_key_is_deterministic() -> None:
    scale = [(f"{step}4", 1) for step in "CDEFGAB"]

    assert key_of(*scale) == key_of(*scale)


def test_a_profile_needs_twelve_positive_values() -> None:
    with pytest.raises(ValidationError):
        KeySettings(major_profile=tuple(Fraction(1) for _ in range(11)))
    with pytest.raises(ValidationError):
        KeySettings(minor_profile=(Fraction(0), *(Fraction(1) for _ in range(11))))


@pytest.mark.parametrize("field", ["major_profile", "minor_profile"])
def test_a_profile_with_twelve_equal_weights_is_refused(field: str) -> None:
    # A flat profile has no variance, so no key could be ranked against it (Codex, #33).
    with pytest.raises(ValidationError, match="different weights"):
        KeySettings.model_validate({field: tuple(Fraction(1) for _ in range(12))})


def test_the_default_profiles_are_the_published_probe_tone_ratings() -> None:
    assert SETTINGS.major_profile[0] == Fraction("6.35")
    assert SETTINGS.minor_profile[3] == Fraction("5.38")


@given(
    st.lists(
        st.tuples(st.integers(min_value=0, max_value=11), st.integers(min_value=1, max_value=8)),
        min_size=3,
        max_size=14,
    ),
    st.integers(min_value=1, max_value=11),
)
def test_transposing_a_phrase_transposes_its_key(
    pitch_classes: list[tuple[int, int]], semitones: int
) -> None:
    names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    assume(len({pitch_class for pitch_class, _ in pitch_classes}) >= 2)
    # A distribution that maps onto itself when transposed, as D# and A in equal parts, ties
    # two keys, and the last tie break, the lower pitch class, cannot transpose with them.
    durations = [sum(d for pc_, d in pitch_classes if pc_ == pc) for pc in range(12)]
    assume(all(durations[shift:] + durations[:shift] != durations for shift in range(1, 12)))
    original = key_of(*[(f"{names[pc]}4", duration) for pc, duration in pitch_classes], sharps=0)
    moved_sharps = (7 * semitones) % 12  # the signature moves along the circle of fifths
    moved = key_of(
        *[(f"{names[(pc + semitones) % 12]}4", duration) for pc, duration in pitch_classes],
        sharps=moved_sharps,
    )
    pitch_class_of = {
        "C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11,
    }  # fmt: skip

    def pc(tonic: PitchName) -> int:
        return (pitch_class_of[tonic.step] + tonic.alter) % 12

    assert moved.mode is original.mode
    assert pc(moved.tonic) == (pc(original.tonic) + semitones) % 12


def test_the_key_is_chosen_among_the_candidates_only() -> None:
    scale = notes_of(*[(f"{step}4", 1) for step in "CDEFGAB"])
    candidates = (
        KeyCandidate(tonic_pitch_class=7, mode=Mode.MAJOR),
        KeyCandidate(tonic_pitch_class=2, mode=Mode.MINOR),
    )

    key = phrase_key(scale, NO_SIGNATURE, SETTINGS, candidates=candidates)

    assert key == LocalKey(tonic=name("G"), mode=Mode.MAJOR)


def test_the_default_candidates_are_all_the_keys() -> None:
    scale = notes_of(*[(f"{step}4", 1) for step in "CDEFGAB"])

    assert phrase_key(scale, NO_SIGNATURE, SETTINGS) == phrase_key(
        scale, NO_SIGNATURE, SETTINGS, candidates=ALL_KEYS
    )


def test_no_candidate_is_an_error() -> None:
    with pytest.raises(ValueError, match="candidate"):
        phrase_key(notes_of(("C4", 1)), NO_SIGNATURE, SETTINGS, candidates=())
