"""The local key of a phrase by key profile (spec 003, section 3.6, ADR 0007, reading 9)."""

from collections import defaultdict
from fractions import Fraction

from aretz_texture.analysis.settings import PITCH_CLASS_COUNT, KeySettings
from aretz_texture.core.harmony import (
    ALL_KEYS,
    KeyCandidate,
    LocalKey,
    Mode,
    PitchName,
    SoundingNote,
)
from aretz_texture.core.notation import SEMITONES_OF_STEP, STEP_NAMES, SpelledPitch
from aretz_texture.core.score import KeySignatureChange

# Semitones from a major tonic to the tonic of its relative minor, the minor third below.
RELATIVE_MAJOR_SEMITONES = 3
# Sharps of the major key on each natural note: the position of the letter on the circle of fifths.
SHARPS_OF_STEP = {"F": -1, "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5}
SHARPS_PER_ALTER = 7  # a sharp moves a key seven places along the circle of fifths
MAXIMUM_SIGNATURE_SHARPS = 7
CIRCLE_OF_FIFTHS_SIZE = 12  # keys on the circle of fifths, enharmonic spellings identified
SEMITONES_PER_FIFTH = 7
MAXIMUM_TONIC_ALTER = 1


def phrase_key(
    notes: tuple[SoundingNote, ...],
    reference_key_signature: KeySignatureChange,
    settings: KeySettings,
    *,
    candidates: tuple[KeyCandidate, ...] = ALL_KEYS,
) -> LocalKey:
    """Find the key whose profile best correlates with the durations of the pitch classes.

    Non chord tones count, since they are notes of the passage (Krumhansl 1990). The ranking
    is exact: the sign of the covariance times its square, over the variance of the profile,
    orders keys as the correlation does without square roots. Ties go to the key closest to
    the reference key signature on the circle of fifths, then major before minor, then the
    lower pitch class, so that the result never depends on the order of the notes.

    Args:
        notes: The sounding notes of the phrase, all planes.
        reference_key_signature: The key signature in effect at the phrase onset in the part
            of the lowest plane; this function sees only sounding notes.
        settings: The key profiles.
        candidates: The keys to rank, by default all 24; the cadence of the phrase may
            narrow them (spec 003, section 3.12).

    Returns:
        The key of the phrase; its tonic is spelled as the phrase spells it (ADR 0007,
        reading 9).

    Raises:
        ValueError: `candidates` is empty.
    """
    if not candidates:
        message = "a key needs at least one candidate"
        raise ValueError(message)
    durations = _durations_by_pitch_class(notes)
    best = max(
        candidates,
        key=lambda candidate: (
            _ranking(durations, candidate.tonic_pitch_class, candidate.mode, settings),
            -_signature_distance(
                candidate.tonic_pitch_class, candidate.mode, reference_key_signature.sharps
            ),
            candidate.mode is Mode.MAJOR,
            -candidate.tonic_pitch_class,
        ),
    )
    tonic = _tonic_spelling(
        notes, best.tonic_pitch_class, best.mode, reference_key_signature.sharps
    )
    return LocalKey(tonic=tonic, mode=best.mode)


def _durations_by_pitch_class(notes: tuple[SoundingNote, ...]) -> list[Fraction]:
    durations = [Fraction(0)] * PITCH_CLASS_COUNT
    for note in notes:
        durations[note.pitch.pitch_class()] += note.end - note.onset
    return durations


def _ranking(
    durations: list[Fraction], tonic_pitch_class: int, mode: Mode, settings: KeySettings
) -> Fraction:
    profile = settings.major_profile if mode is Mode.MAJOR else settings.minor_profile
    rotated = [
        profile[(pitch_class - tonic_pitch_class) % PITCH_CLASS_COUNT]
        for pitch_class in range(PITCH_CLASS_COUNT)
    ]
    count = PITCH_CLASS_COUNT
    covariance = count * sum(
        (d * w for d, w in zip(durations, rotated, strict=True)), Fraction(0)
    ) - sum(durations, Fraction(0)) * sum(rotated, Fraction(0))
    profile_variance = (
        count * sum((w * w for w in rotated), Fraction(0)) - sum(rotated, Fraction(0)) ** 2
    )
    sign = (covariance > 0) - (covariance < 0)
    return sign * covariance * covariance / profile_variance


def _signature_sharps_of_pitch_class(tonic_pitch_class: int, mode: Mode) -> int:
    """Return the position on the circle of fifths, 0 to 11, of the key signature."""
    major_pitch_class = (
        tonic_pitch_class
        if mode is Mode.MAJOR
        else (tonic_pitch_class + RELATIVE_MAJOR_SEMITONES) % PITCH_CLASS_COUNT
    )
    return (major_pitch_class * SEMITONES_PER_FIFTH) % CIRCLE_OF_FIFTHS_SIZE


def _signature_distance(tonic_pitch_class: int, mode: Mode, reference_sharps: int) -> int:
    gap = (
        _signature_sharps_of_pitch_class(tonic_pitch_class, mode) - reference_sharps
    ) % CIRCLE_OF_FIFTHS_SIZE
    return min(gap, CIRCLE_OF_FIFTHS_SIZE - gap)


def _tonic_spelling(
    notes: tuple[SoundingNote, ...], tonic_pitch_class: int, mode: Mode, reference_sharps: int
) -> PitchName:
    """Spell the tonic as the phrase does, or by the simplest key signature if it is absent."""
    spelled_durations: defaultdict[SpelledPitch, Fraction] = defaultdict(Fraction)
    for note in notes:
        if note.pitch.pitch_class() == tonic_pitch_class:
            spelling = note.pitch.model_copy(update={"octave": 0})
            spelled_durations[spelling] += note.end - note.onset
    if spelled_durations:
        longest = max(
            spelled_durations.items(),
            key=lambda item: (item[1], -abs(item[0].alter), -STEP_NAMES.index(item[0].step)),
        )[0]
        return PitchName(step=longest.step, alter=longest.alter)
    return min(
        _tonic_names(tonic_pitch_class),
        key=lambda name: (
            abs(_signature_sharps(name, mode)),
            abs(_signature_sharps(name, mode) - reference_sharps),
            -_signature_sharps(name, mode),
        ),
    )


def _tonic_names(pitch_class: int) -> list[PitchName]:
    """Return the names of a pitch class with at most one accidental."""
    return [
        PitchName(step=step, alter=alter)
        for step in STEP_NAMES
        for alter in range(-MAXIMUM_TONIC_ALTER, MAXIMUM_TONIC_ALTER + 1)
        if (SEMITONES_OF_STEP[step] + alter) % PITCH_CLASS_COUNT == pitch_class
    ]


def _signature_sharps(tonic: PitchName, mode: Mode) -> int:
    major_sharps = SHARPS_OF_STEP[tonic.step] + SHARPS_PER_ALTER * tonic.alter
    return major_sharps if mode is Mode.MAJOR else major_sharps - RELATIVE_MAJOR_SEMITONES
