"""Hypothesis properties of the cadential keys (spec 003, section 5, slice 003e)."""

from collections.abc import Sequence
from fractions import Fraction

from hypothesis import assume, given
from hypothesis import strategies as st
from hypothesis.strategies import DrawFn
from tests.analysis.cadence_events import chord_events, note
from tests.chord_strategies import spelled_chords
from tests.core_builders import spelled_pitch

from aretz_texture.analysis.cadences import cadential_keys
from aretz_texture.analysis.keys import phrase_key
from aretz_texture.analysis.settings import KeySettings
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordQuality,
    HarmonicEvent,
    KeyCandidate,
    LocalKey,
    Mode,
    PitchName,
    SoundingNote,
)
from aretz_texture.core.notation import SEMITONES_OF_STEP, STEP_NAMES, SpelledPitch
from aretz_texture.core.roman_numerals import roman_numeral
from aretz_texture.core.score import KeySignatureChange

SETTINGS = KeySettings()
READABLE = (ChordQuality.MAJOR, ChordQuality.MINOR)
# Sharps of the major key on each natural note.
SHARPS_OF_STEP = {"F": -1, "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5}

type Chords = list[tuple[str, ...]]
type Phrase = tuple[tuple[HarmonicEvent, ...], tuple[SoundingNote, ...]]


def text(pitch: SpelledPitch) -> str:
    accidentals = "#" * pitch.alter + "b" * -pitch.alter
    return f"{pitch.step}{accidentals}{pitch.octave}"


@st.composite
def chord_lists(draw: DrawFn) -> Chords:
    """Generate one to four chords of any quality, each highest pitch first."""
    chords = draw(st.lists(spelled_chords(), min_size=1, max_size=4))
    return [tuple(text(pitch) for pitch in chord.pitches) for chord in chords]


# A natural collection with F sharp and B flat: every pitch class has one spelling, and each
# transposition below stays within double accidentals.
POOL = [
    f"{name}{octave}"
    for name in ("C", "D", "E", "F", "F#", "G", "A", "Bb", "B")
    for octave in (3, 4)
]
# C major and C minor, highest pitch first, to be moved to any natural root.
TRIADS = (("G4", "E4", "C3"), ("G4", "Eb4", "C3"))
SEMITONES_OF_LETTER = tuple(SEMITONES_OF_STEP.values())


def highest_first(pitches: Sequence[str]) -> tuple[str, ...]:
    return tuple(sorted(pitches, key=lambda p: spelled_pitch(p).highest_first_key()))


@st.composite
def readable_triads(draw: DrawFn) -> tuple[str, ...]:
    """Generate a major or minor triad on a natural root."""
    letters = draw(st.integers(min_value=0, max_value=6))
    triad = draw(st.sampled_from(TRIADS))
    return tuple(transposed(pitch, letters, SEMITONES_OF_LETTER[letters]) for pitch in triad)


@st.composite
def cadencing_chord_lists(draw: DrawFn) -> Chords:
    """Generate any chords closed by a major or minor triad."""
    return [*draw(chord_lists())[:-1], draw(readable_triads())]


@st.composite
def pool_chord_lists(draw: DrawFn) -> Chords:
    """Generate chords of the pool closed by a major or minor triad.

    Only a readable cadence moves with the music: among all 24 keys, an exact tie of the
    profile goes to the lower pitch class (section 3.6), which transposition does not keep.
    The keys a cadence allows never tie that far.
    """
    sonorities = st.lists(st.sampled_from(POOL), min_size=1, max_size=4, unique=True).map(
        highest_first
    )
    chords = draw(st.lists(sonorities, min_size=0, max_size=3))
    return [*chords, draw(readable_triads())]


signatures = st.integers(min_value=-7, max_value=7).map(
    lambda sharps: KeySignatureChange(onset=Fraction(0), sharps=sharps)
)


def keys_of(
    phrase: Phrase, signature: KeySignatureChange, closes_piece: bool
) -> tuple[tuple[KeyCandidate, ...], LocalKey]:
    events, notes = phrase
    candidates = cadential_keys(events, notes, signature, closes_piece, SETTINGS)
    return candidates, phrase_key(notes, signature, SETTINGS, candidates=candidates)


def pitch_class(name: PitchName) -> int:
    return (SEMITONES_OF_STEP[name.step] + name.alter) % 12


def as_pairs(candidates: Sequence[KeyCandidate]) -> set[tuple[int, Mode]]:
    return {(key.tonic_pitch_class, key.mode) for key in candidates}


@given(chord_lists(), signatures, st.booleans())
def test_the_cadence_only_overrides_a_contradicting_key(
    chords: Chords, signature: KeySignatureChange, closes_piece: bool
) -> None:
    phrase = chord_events(*chords)
    plain = phrase_key(phrase[1], signature, SETTINGS)
    candidates, key = keys_of(phrase, signature, closes_piece)

    assume((pitch_class(plain.tonic), plain.mode) in as_pairs(candidates))

    assert key == plain


@given(cadencing_chord_lists(), signatures, st.booleans())
def test_with_a_readable_final_chord_the_key_is_a_candidate(
    chords: Chords, signature: KeySignatureChange, closes_piece: bool
) -> None:
    phrase = chord_events(*chords)
    final = phrase[0][-1].reading
    assert isinstance(final, ChordIdentity)

    candidates, key = keys_of(phrase, signature, closes_piece)

    assert (pitch_class(key.tonic), key.mode) in as_pairs(candidates)
    if final.quality is ChordQuality.MINOR:
        assert (pitch_class(key.tonic), key.mode) == (pitch_class(final.root), Mode.MINOR)


@given(chord_lists(), signatures, st.booleans())
def test_without_a_readable_cadence_the_key_is_the_plain_one(
    chords: Chords, signature: KeySignatureChange, closes_piece: bool
) -> None:
    phrase = chord_events(*chords)
    final = phrase[0][-1].reading
    assume(not (isinstance(final, ChordIdentity) and final.quality in READABLE))

    _, key = keys_of(phrase, signature, closes_piece)

    assert key == phrase_key(phrase[1], signature, SETTINGS)


def transposed(pitch: str, letters: int, semitones: int) -> str:
    """Move a pitch text up by letters and semitones, spelled by the new letter."""
    step, octave = pitch[0], int(pitch[-1])
    alter = pitch.count("#") - pitch[1:-1].count("b")
    index = STEP_NAMES.index(step) + letters  # pyright: ignore[reportArgumentType]
    new_step, new_octave = STEP_NAMES[index % 7], octave + index // 7
    target = octave * 12 + SEMITONES_OF_STEP[step] + alter + semitones  # pyright: ignore[reportArgumentType]
    new_alter = target - new_octave * 12 - SEMITONES_OF_STEP[new_step]
    assume(abs(new_alter) <= 2)
    return text(SpelledPitch(step=new_step, alter=new_alter, octave=new_octave))


def numerals(events: tuple[HarmonicEvent, ...], key: LocalKey) -> list[str]:
    return [
        roman_numeral(event.reading, key).figure
        for event in events
        if isinstance(event.reading, ChordIdentity)
    ]


# Minor second, major second, minor third, major third, perfect fourth, perfect fifth.
INTERVALS = ((1, 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, 7))


@given(
    pool_chord_lists(),
    # Signatures that stay within seven sharps or flats after any of the intervals.
    st.integers(min_value=-2, max_value=2),
    st.booleans(),
    st.sampled_from(INTERVALS),
)
def test_transposing_a_phrase_transposes_its_candidates_and_key_and_keeps_the_numerals(
    chords: Chords,
    sharps: int,
    closes_piece: bool,
    interval: tuple[int, int],
) -> None:
    letters, semitones = interval
    moved_chords = [tuple(transposed(p, letters, semitones) for p in chord) for chord in chords]
    phrase, moved = chord_events(*chords), chord_events(*moved_chords)
    tonic = transposed("C4", letters, semitones)
    fifths = SHARPS_OF_STEP[tonic[0]] + 7 * (tonic.count("#") - tonic[1:-1].count("b"))
    signature = KeySignatureChange(onset=Fraction(0), sharps=sharps)
    moved_signature = KeySignatureChange(onset=Fraction(0), sharps=sharps + fifths)

    candidates, key = keys_of(phrase, signature, closes_piece)
    moved_candidates, moved_key = keys_of(moved, moved_signature, closes_piece)

    # An absent tonic is named by the simplest spelling, which does not move with the music
    # (section 3.6).
    assume(pitch_class(key.tonic) in {n.pitch.pitch_class() for n in phrase[1]})
    assert as_pairs(moved_candidates) == {
        ((tonic_class + semitones) % 12, mode) for tonic_class, mode in as_pairs(candidates)
    }
    assert pitch_class(moved_key.tonic) == (pitch_class(key.tonic) + semitones) % 12
    assert moved_key.mode is key.mode
    assert numerals(moved[0], moved_key) == numerals(phrase[0], key)


@given(st.data(), chord_lists(), signatures, st.booleans())
def test_the_order_of_the_notes_changes_neither_candidates_nor_key(
    data: st.DataObject, chords: Chords, signature: KeySignatureChange, closes_piece: bool
) -> None:
    events, notes = chord_events(*chords)
    permuted = tuple(data.draw(st.permutations(notes)))

    assert keys_of((events, permuted), signature, closes_piece) == keys_of(
        (events, notes), signature, closes_piece
    )


# Thirds of the final F sharp major chord, at any time before it starts at 4.
third_notes = st.lists(
    st.tuples(
        st.sampled_from(["A4", "A#4"]),
        st.integers(min_value=0, max_value=3),
        st.integers(min_value=1, max_value=8),
    ),
    max_size=6,
)


def tonic_mode(notes: Sequence[tuple[str, int, int]], signature: KeySignatureChange) -> Mode:
    final = ("C#5", "A#4", "F#3")
    events, _ = chord_events(*[("C#4", "F#3")] * 4, final)
    sounding = tuple(note(pitch, onset, onset + length) for pitch, onset, length in notes)
    keys = cadential_keys(events, sounding, signature, False, SETTINGS)
    (tonic,) = [key for key in keys if key.tonic_pitch_class == 6]
    return tonic.mode


@given(third_notes, signatures, st.integers(min_value=1, max_value=8))
def test_lengthening_the_minor_third_never_turns_a_minor_reading_major(
    notes: list[tuple[str, int, int]], signature: KeySignatureChange, longer: int
) -> None:
    before = [("A4", 0, 1), *notes]
    after = [("A4", 0, 1 + longer), *notes]

    assume(tonic_mode(before, signature) is Mode.MINOR)

    assert tonic_mode(after, signature) is Mode.MINOR
