"""Spec 005, criterion 23: the voices of a chord with a tension, written as segments."""

from fractions import Fraction

from tests.core_builders import event, part_of, score_of, spelled_pitch

from aretz_texture.core.notation import NoteEvent, TieType
from aretz_texture.core.reduction import (
    Reduction,
    VoicedChord,
    VoicedTension,
    VoiceName,
    reduction_score,
)
from aretz_texture.core.texture import TimeSpan

SOPRANO, ALTO, TENOR, BASS = 1, 2, 3, 4
HALF_BEAT = Fraction(1, 2)


def four_three(
    onset: Fraction | int, resolution_onset: Fraction | int, *, tied_into: bool = False
) -> VoicedTension:
    """Return an alto F4 resolving to E4."""
    return VoicedTension(
        voice=VoiceName.ALTO,
        pitch=spelled_pitch("F4"),
        onset=Fraction(onset),
        resolution=spelled_pitch("E4"),
        resolution_onset=Fraction(resolution_onset),
        tied_into=tied_into,
    )


def chord(
    onset: Fraction | int,
    end: Fraction | int,
    *tensions: VoicedTension,
    alto: str = "E4",
    fermata: bool = False,
) -> VoicedChord:
    """Return a C major chord with the given alto and tensions."""
    return VoicedChord(
        span=TimeSpan(onset=Fraction(onset), end=Fraction(end)),
        soprano=spelled_pitch("C5"),
        alto=spelled_pitch(alto),
        tenor=spelled_pitch("G3"),
        bass=spelled_pitch("C3"),
        fermata=fermata,
        tensions=tensions,
    )


def written(*chords: VoicedChord) -> dict[int, tuple[NoteEvent, ...]]:
    """Return the events of each voice of the reduced score, over three bars of 4/4."""
    source = score_of(*(part_of([event(0, 1, "C4")]) for _ in range(4)), bar_durations=(4, 4, 4))
    reduced = reduction_score(Reduction(chords=chords, lowest_plane_part_number=4), source)
    return {number: reduced.parts[number - 1].voices[0].events for number in range(1, 5)}


def described(events: tuple[NoteEvent, ...]) -> list[tuple[str, Fraction, Fraction, str]]:
    return [
        (
            f"{e.pitches[0].pitch.step}{e.pitches[0].pitch.octave}",
            e.onset,
            e.duration,
            str(e.pitches[0].tie or "attack"),
        )
        for e in events
    ]


def test_a_four_three_in_eighths_is_two_attacked_eighths_while_the_others_hold() -> None:
    voices = written(chord(0, 1, four_three(0, HALF_BEAT)))

    assert described(voices[ALTO]) == [
        ("F4", 0, HALF_BEAT, "attack"),
        ("E4", HALF_BEAT, HALF_BEAT, "attack"),
    ]
    assert [e.duration for n in (SOPRANO, TENOR, BASS) for e in voices[n]] == [1, 1, 1]


def test_a_quarter_of_suspension_in_a_half_note_chord_is_two_quarters() -> None:
    voices = written(chord(0, 2, four_three(0, 1)))

    assert described(voices[ALTO]) == [("F4", 0, 1, "attack"), ("E4", 1, 1, "attack")]


def test_the_chord_pitch_sounds_up_to_the_tension() -> None:
    voices = written(chord(0, 3, four_three(1, 2), alto="G4"))

    assert described(voices[ALTO]) == [
        ("G4", 0, 1, "attack"),
        ("F4", 1, 1, "attack"),
        ("E4", 2, 1, "attack"),
    ]


def test_a_tension_crossing_a_bar_line_is_split_and_tied_there() -> None:
    voices = written(chord(3, 6, four_three(3, 5)))

    assert described(voices[ALTO]) == [
        ("F4", 3, 1, TieType.START),
        ("F4", 4, 1, TieType.STOP),
        ("E4", 5, 1, "attack"),
    ]


def test_a_tied_dissonance_is_tied_to_the_chord_pitch_before_it_in_the_chord() -> None:
    voices = written(chord(0, 3, four_three(1, 2, tied_into=True), alto="F4"))

    assert described(voices[ALTO])[:2] == [("F4", 0, 1, TieType.START), ("F4", 1, 1, TieType.STOP)]


def test_a_repeated_dissonance_is_attacked_again() -> None:
    voices = written(chord(0, 3, four_three(1, 2), alto="F4"))

    assert described(voices[ALTO])[:2] == [("F4", 0, 1, "attack"), ("F4", 1, 1, "attack")]


def test_a_tied_dissonance_is_tied_to_the_same_pitch_of_the_previous_chord() -> None:
    voices = written(chord(0, 1, alto="F4"), chord(1, 3, four_three(1, 2, tied_into=True)))

    assert described(voices[ALTO])[:2] == [("F4", 0, 1, TieType.START), ("F4", 1, 1, TieType.STOP)]
    assert [e.pitches[0].tie for e in voices[BASS]] == [None, None]


def test_a_tie_into_a_tied_chord_continues_it() -> None:
    voices = written(chord(3, 5, alto="F4"), chord(5, 7, four_three(5, 6, tied_into=True)))

    assert [e.pitches[0].tie for e in voices[ALTO]][:3] == [
        TieType.START,
        TieType.CONTINUE,
        TieType.STOP,
    ]


def test_a_tied_dissonance_is_attacked_when_no_other_voice_attacks_at_the_chord_onset() -> None:
    before = VoicedChord(
        span=TimeSpan(onset=Fraction(0), end=Fraction(1)),
        soprano=None,
        alto=spelled_pitch("F4"),
        tenor=None,
        bass=None,
        fermata=False,
    )
    after = VoicedChord(
        span=TimeSpan(onset=Fraction(1), end=Fraction(3)),
        soprano=None,
        alto=spelled_pitch("E4"),
        tenor=None,
        bass=None,
        fermata=False,
        tensions=(four_three(1, 2, tied_into=True),),
    )

    voices = written(before, after)

    assert [e.pitches[0].tie for e in voices[ALTO]] == [None, None, None]


def test_a_tied_dissonance_is_attacked_after_another_pitch() -> None:
    voices = written(chord(0, 1, alto="G4"), chord(1, 3, four_three(1, 2, tied_into=True)))

    assert [e.pitches[0].tie for e in voices[ALTO]] == [None, None, None]


def test_the_fermata_is_on_the_first_piece_of_each_voice_a_dissonance_included() -> None:
    voices = written(chord(0, 2, four_three(0, 1), fermata=True))

    assert [e.fermata for e in voices[ALTO]] == [True, False]
    assert [voices[n][0].fermata for n in (SOPRANO, TENOR, BASS)] == [True, True, True]
