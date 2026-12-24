"""The keys the final chord of a phrase allows (spec 003, section 3.12, ADR 0008)."""

from fractions import Fraction

from aretz_texture.analysis.settings import KeySettings
from aretz_texture.core.harmony import (
    ALL_KEYS,
    ChordIdentity,
    ChordQuality,
    HarmonicEvent,
    KeyCandidate,
    Mode,
    PitchName,
    SoundingNote,
)
from aretz_texture.core.notation import (
    SEMITONES_OF_STEP,
    SEMITONES_PER_OCTAVE,
    STEP_NAMES,
    StepName,
)
from aretz_texture.core.score import KeySignatureChange

# A cadence closes on a stable consonant triad (Caplin 2004, p. 70; ADR 0008).
READABLE_QUALITIES = frozenset({ChordQuality.MAJOR, ChordQuality.MINOR})
PERFECT_FIFTH_SEMITONES = 7
MINOR_THIRD_SEMITONES = 3
MAJOR_THIRD_SEMITONES = 4
LETTERS_TO_A_THIRD = 2
# The order in which a key signature adds sharps; flats follow it backwards.
SHARP_ORDER: tuple[StepName, ...] = ("F", "C", "G", "D", "A", "E", "B")


def cadential_keys(
    phrase_events: tuple[HarmonicEvent, ...],
    notes: tuple[SoundingNote, ...],
    reference_key_signature: KeySignatureChange,
    closes_piece: bool,
    settings: KeySettings,
) -> tuple[KeyCandidate, ...]:
    """Find the keys a phrase may be in, given the chord it ends on.

    The final chord filters the keys and adds no weight: the key profile chooses among them.

    Args:
        phrase_events: The level 1 events of the phrase, in order.
        notes: The sounding notes of the phrase, all planes.
        reference_key_signature: The key signature in effect at the phrase onset in the part
            of the lowest plane.
        closes_piece: Whether the phrase is the last of the score.
        settings: Whether the cadence limits the key and how the last phrase is read.

    Returns:
        The candidate keys, never empty and without repeats.
    """
    reading = phrase_events[-1].reading
    if (
        not settings.cadence_limits_key
        or not isinstance(reading, ChordIdentity)
        or reading.quality not in READABLE_QUALITIES
    ):
        return ALL_KEYS
    if reading.quality is ChordQuality.MINOR:
        return (KeyCandidate(tonic_pitch_class=_pitch_class(reading.root), mode=Mode.MINOR),)
    root = _pitch_class(reading.root)
    # The mode of a piece is a fact of the whole score, not of the thirds of its last bars,
    # so the key signature alone decides it there (ADR 0008).
    picardy = (
        _signature_spells_a_minor_third(reading.root, reference_key_signature)
        if closes_piece
        else _is_picardy_third(
            reading.root, notes, phrase_events[-1].span.onset, reference_key_signature
        )
    )
    tonic_reading = KeyCandidate(tonic_pitch_class=root, mode=Mode.MINOR if picardy else Mode.MAJOR)
    if closes_piece and settings.final_phrase_closes_on_tonic:
        return (tonic_reading,)
    return (tonic_reading, *_half_cadence_readings(root))


def _is_picardy_third(
    root: PitchName,
    notes: tuple[SoundingNote, ...],
    final_onset: Fraction,
    reference_key_signature: KeySignatureChange,
) -> bool:
    """Return whether the major third of the final chord raises a minor key (ADR 0008)."""
    minor_third = _duration_before(notes, _pitch_class(root) + MINOR_THIRD_SEMITONES, final_onset)
    major_third = _duration_before(notes, _pitch_class(root) + MAJOR_THIRD_SEMITONES, final_onset)
    if minor_third != major_third:
        return minor_third > major_third
    return _signature_spells_a_minor_third(root, reference_key_signature)


def _duration_before(
    notes: tuple[SoundingNote, ...], pitch_class: int, final_onset: Fraction
) -> Fraction:
    # The final chord is left out: its own third is what the Picardy test asks about.
    return sum(
        (
            min(note.end, final_onset) - note.onset
            for note in notes
            if note.onset < final_onset
            and note.pitch.pitch_class() == pitch_class % SEMITONES_PER_OCTAVE
        ),
        Fraction(0),
    )


def _signature_spells_a_minor_third(
    root: PitchName, reference_key_signature: KeySignatureChange
) -> bool:
    letter = STEP_NAMES[(STEP_NAMES.index(root.step) + LETTERS_TO_A_THIRD) % len(STEP_NAMES)]
    sharps = reference_key_signature.sharps
    alter = (sharps + len(STEP_NAMES) - 1 - SHARP_ORDER.index(letter)) // len(STEP_NAMES)
    third = SEMITONES_OF_STEP[letter] + alter
    return (third - _pitch_class(root)) % SEMITONES_PER_OCTAVE == MINOR_THIRD_SEMITONES


def _half_cadence_readings(root: int) -> tuple[KeyCandidate, ...]:
    """Return the keys of which a major triad on `root` is the dominant (ADR 0008)."""
    tonic = (root - PERFECT_FIFTH_SEMITONES) % SEMITONES_PER_OCTAVE
    return tuple(KeyCandidate(tonic_pitch_class=tonic, mode=mode) for mode in Mode)


def _pitch_class(name: PitchName) -> int:
    return (SEMITONES_OF_STEP[name.step] + name.alter) % SEMITONES_PER_OCTAVE
