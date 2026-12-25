"""Criteria 33 to 35: the keys the final chord of a phrase allows."""

from fractions import Fraction

import pytest
from tests.analysis.cadence_events import chord_events, note

from aretz_texture.analysis.cadences import cadential_keys
from aretz_texture.analysis.settings import KeySettings
from aretz_texture.core.harmony import ALL_KEYS, KeyCandidate, Mode, SoundingNote
from aretz_texture.core.score import KeySignatureChange

C, D, E, F_SHARP, G, A, B = 0, 2, 4, 6, 7, 9, 11
SETTINGS = KeySettings()


# Candidates compared as (tonic pitch class, mode).
type Key = tuple[int, Mode]


def major(pitch_class: int) -> Key:
    return (pitch_class, Mode.MAJOR)


def minor(pitch_class: int) -> Key:
    return (pitch_class, Mode.MINOR)


def as_set(keys: tuple[KeyCandidate, ...]) -> set[Key]:
    found = {(key.tonic_pitch_class, key.mode) for key in keys}
    assert len(found) == len(keys), "a key appears twice"
    return found


EVERY_KEY = as_set(ALL_KEYS)


def allowed(
    *chords: tuple[str, ...],
    sharps: int = 0,
    closes_piece: bool = False,
    settings: KeySettings = SETTINGS,
) -> set[Key]:
    events, notes = chord_events(*chords)
    signature = KeySignatureChange(onset=events[0].span.onset, sharps=sharps)
    return as_set(cadential_keys(events, notes, signature, closes_piece, settings))


@pytest.mark.parametrize(
    "final_chord",
    [
        ("E4", "C4"),  # a lone third
        ("C#4", "C4"),  # two spellings of one letter
        ("Bb4", "G4", "E4", "C4"),  # a dominant seventh
        ("Gb4", "Eb4", "C4"),  # diminished
        ("G#4", "E4", "C4"),  # augmented
    ],
)
def test_a_final_chord_that_is_not_a_major_or_minor_triad_allows_every_key(
    final_chord: tuple[str, ...],
) -> None:
    assert allowed(("G4", "E4", "C3"), final_chord) == EVERY_KEY


def test_a_final_minor_triad_allows_only_the_minor_key_on_its_root() -> None:
    assert allowed(("A4", "E4", "C#3"), ("A4", "F4", "D3")) == {minor(D)}


def test_a_final_major_triad_allows_its_root_and_the_two_keys_a_fifth_below() -> None:
    # F sharp sounds before the final D chord and F natural does not.
    assert allowed(("A4", "F#4", "D3"), ("A4", "F#4", "D3")) == {major(D), major(G), minor(G)}


F_SHARP_TRIAD = ("C#5", "A#4", "F#3")
FIFTH_WITHOUT_THIRD = ("C#4", "F#3")


@pytest.mark.parametrize(
    ("third", "tonic_reading"), [("A4", minor(F_SHARP)), ("A#4", major(F_SHARP))]
)
def test_the_longer_third_before_the_final_chord_decides_its_mode(
    third: str, tonic_reading: Key
) -> None:
    keys = allowed((third, "F#3"), F_SHARP_TRIAD, sharps=6 if third == "A4" else 3)

    assert keys - {major(B), minor(B)} == {tonic_reading}


@pytest.mark.parametrize(("sharps", "tonic_reading"), [(3, minor(F_SHARP)), (6, major(F_SHARP))])
def test_without_either_third_the_key_signature_decides(sharps: int, tonic_reading: Key) -> None:
    keys = allowed(FIFTH_WITHOUT_THIRD, F_SHARP_TRIAD, sharps=sharps)

    assert keys - {major(B), minor(B)} == {tonic_reading}


def allowed_for_notes(
    notes: tuple[SoundingNote, ...], final_chord: tuple[str, ...], sharps: int
) -> set[Key]:
    """Return the keys for a final chord at onset 2 preceded by the given notes."""
    events, final_notes = chord_events(FIFTH_WITHOUT_THIRD, FIFTH_WITHOUT_THIRD, final_chord)
    signature = KeySignatureChange(onset=events[0].span.onset, sharps=sharps)
    return as_set(cadential_keys(events, (*notes, *final_notes[4:]), signature, False, SETTINGS))


def test_a_note_held_into_the_final_chord_counts_only_up_to_its_onset() -> None:
    # A lasts 1 before the final chord and A sharp 3/2; unclipped, A would last 3.
    notes = (note("A4", 1, 4), note("A#3", 0, Fraction(3, 2)))

    assert major(F_SHARP) in allowed_for_notes(notes, F_SHARP_TRIAD, sharps=3)


def test_the_third_of_the_final_chord_does_not_decide_its_mode() -> None:
    assert minor(F_SHARP) in allowed_for_notes((), F_SHARP_TRIAD, sharps=3)


@pytest.mark.parametrize(("sharps", "tonic_reading"), [(3, minor(F_SHARP)), (6, major(F_SHARP))])
def test_in_the_last_phrase_only_the_key_signature_decides_the_mode(
    sharps: int, tonic_reading: Key
) -> None:
    # Both thirds sound, the one the signature denies for longer (open question 7).
    third = "A#4" if sharps == 3 else "A4"

    keys = allowed((third, "F#3"), F_SHARP_TRIAD, sharps=sharps, closes_piece=True)

    assert keys == {tonic_reading}


def test_the_last_phrase_has_no_half_cadence_reading() -> None:
    keys = allowed(("A4", "F#4", "D3"), ("A4", "F#4", "D3"), sharps=2, closes_piece=True)

    assert keys == {major(D)}


def test_the_last_phrase_may_end_on_a_half_cadence_when_the_setting_is_off() -> None:
    settings = KeySettings(final_phrase_closes_on_tonic=False)

    keys = allowed(("A4", "F#4", "D3"), sharps=2, closes_piece=True, settings=settings)

    assert keys == {major(D), major(G), minor(G)}


def test_with_the_cadence_setting_off_every_key_is_allowed() -> None:
    settings = KeySettings(cadence_limits_key=False)

    assert allowed(("A4", "F4", "D3"), settings=settings) == EVERY_KEY
