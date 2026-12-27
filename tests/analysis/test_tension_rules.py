"""Spec 005, section 3.3: the fate of a dissonance (criteria 9 to 13)."""

from fractions import Fraction

import pytest
from tests.analysis.harmony_scores import EIGHTH, suspension_score
from tests.analysis.tension_scores import (
    BEAT,
    RESOLVED,
    cadential_four_three,
    classification,
    colors_of,
    falling_c,
    g_chord_with,
    held,
    tied,
    tones_of,
    voices,
)
from tests.core_builders import event

from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.harmony import ColorRule, NonChordToneKind

SUSPENSION, APPOGGIATURA = NonChordToneKind.SUSPENSION, NonChordToneKind.APPOGGIATURA


def test_the_root_of_a_six_four_prepares_a_four_three() -> None:
    result = classification(cadential_four_three(prepared=True))

    assert tones_of(result) == [("G4", SUSPENSION, BEAT)]


def test_the_same_fourth_attacked_unprepared_on_the_beat_is_an_appoggiatura() -> None:
    result = classification(cadential_four_three(prepared=False))

    assert tones_of(result) == [("G4", APPOGGIATURA, BEAT)]


@pytest.mark.parametrize("resolution", ["E4", "G4"])
def test_an_unprepared_dissonance_on_the_beat_resolving_by_step_is_an_appoggiatura(
    resolution: str,
) -> None:
    upper = [event(BEAT, EIGHTH, "F4"), event(RESOLVED, 8 - RESOLVED, resolution)]

    result = classification(g_chord_with(upper))

    assert tones_of(result) == [("F4", APPOGGIATURA, BEAT)]
    (tone,) = result.non_chord_tones
    assert tone.resolution is not None
    assert tone.resolution.step == resolution[0]


@pytest.mark.parametrize(
    ("duration", "resolution"),
    [(Fraction(1), "E4"), (EIGHTH, "C4")],
    ids=["resolves after a quarter", "leaps away"],
)
def test_a_slow_or_leaping_dissonance_on_the_beat_is_a_chord_tone(
    duration: Fraction, resolution: str
) -> None:
    upper = [event(BEAT, duration, "F4"), event(BEAT + duration, 4 - duration, resolution)]

    assert tones_of(classification(g_chord_with(upper))) == []


def test_a_dissonance_attacked_off_the_beat_is_no_appoggiatura() -> None:
    upper = [event(RESOLVED, EIGHTH, "F4"), event(BEAT + 1, 3, "E4")]

    assert tones_of(classification(g_chord_with(upper))) == []


def test_a_longer_appoggiatura_limit_admits_the_quarter() -> None:
    upper = [event(BEAT, 1, "F4"), event(BEAT + 1, 3, "E4")]
    settings = NonChordToneSettings(maximum_appoggiatura_duration=Fraction(1))

    result = classification(g_chord_with(upper), settings)

    assert tones_of(result) == [("F4", APPOGGIATURA, BEAT)]


def test_a_prepared_root_of_a_six_four_stays_a_chord_tone() -> None:
    score = falling_c(RESOLVED, ("C3", "G2"), ("E4", "E4"), ("G4", "G4"), bass_moves_at=Fraction(8))

    result = classification(score)

    assert (tones_of(result), colors_of(result)) == ([], [])


def test_a_suspension_whose_pitch_class_another_voice_still_sounds_is_color() -> None:
    score = suspension_score([*tied("C4", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "B3")])
    soprano_c = voices(*[list(part.voices[0].events) for part in score.parts], [event(0, 8, "C5")])

    result = classification(soprano_c)

    assert tones_of(result) == []
    assert colors_of(result) == [("C4", ColorRule.SUSTAINED_PITCH_CLASS, BEAT)]


def test_a_seventh_that_falls_when_the_bass_moves_on_is_color() -> None:
    score = falling_c(BEAT + 1, ("C3", "D3"), ("E4", "F4"), ("G4", "A4"))

    result = classification(score)

    assert tones_of(result) == []
    assert colors_of(result) == [("C4", ColorRule.CHORD_MEMBER, BEAT)]


def test_the_same_seventh_over_a_bass_that_stays_is_a_suspension() -> None:
    score = falling_c(BEAT + 1, ("C3", "D3"), ("E4", "F4"), ("G4", "A4"), bass_moves_at=Fraction(8))

    result = classification(score)

    assert tones_of(result) == [("C4", SUSPENSION, BEAT)]
    assert colors_of(result) == []


def test_a_dissonance_over_no_seventh_chord_that_falls_with_the_bass_is_a_suspension() -> None:
    score = voices(
        [*tied("C4", 3, BEAT + 1), event(BEAT + 1, 3, "B3")],
        [event(0, 4, "E4"), event(4, 4, "D4")],
        [event(0, 4, "C3"), event(4, 1, "G2"), event(5, 3, "E3")],
    )

    assert tones_of(classification(score)) == [("C4", SUSPENSION, BEAT)]


def test_the_resolution_of_a_suspension_is_no_neighbor_tone() -> None:
    alto = [
        *tied("C4", 3, RESOLVED),
        event(RESOLVED, EIGHTH, "B3"),
        event(BEAT + 1, 3, "C4"),
    ]

    result = classification(suspension_score(alto))

    assert tones_of(result) == [("C4", SUSPENSION, BEAT)]


def test_a_supporting_stream_has_no_appoggiatura() -> None:
    upper = [event(BEAT, EIGHTH, "F4"), event(RESOLVED, 8 - RESOLVED, "E4")]
    kept = frozenset({(2, 1), (3, 1), (4, 1)})

    result = classification(g_chord_with(upper), tension_streams=kept)

    assert tones_of(result) == []


def test_a_supporting_stream_keeps_the_suspension_of_spec_003() -> None:
    score = falling_c(BEAT + 1, ("C3", "D3"), ("E4", "F4"), ("G4", "A4"))
    kept = frozenset({(2, 1), (3, 1), (4, 1)})

    result = classification(score, tension_streams=kept)

    assert (tones_of(result), colors_of(result)) == ([("C4", SUSPENSION, BEAT)], [])


def test_a_supporting_stream_is_not_prepared_by_a_chord_member() -> None:
    score = cadential_four_three(prepared=True)
    kept = frozenset({(2, 1), (3, 1), (4, 1)})

    assert tones_of(classification(score, tension_streams=kept)) == []


def test_the_partner_of_a_suspension_is_no_appoggiatura() -> None:
    # The shape of BWV 66.6 bar 4 beat 1: a third of the harmony steps away under a suspension.
    score = voices(
        [*tied("D4", 3, BEAT + 1), event(BEAT + 1, 3, "C4")],
        [event(0, 8, "G4")],
        [event(0, 8, "G3")],
        [
            event(0, 4, "G2"),
            event(BEAT, EIGHTH, "E3"),
            event(RESOLVED, EIGHTH, "D3"),
            event(BEAT + 1, 3, "E3"),
        ],
    )

    # The bass's D3 between two E3 is an ordinary neighbor tone.
    assert tones_of(classification(score)) == [
        ("D4", SUSPENSION, BEAT),
        ("D3", NonChordToneKind.NEIGHBOR, RESOLVED),
    ]


def test_the_root_under_a_seventh_is_no_appoggiatura() -> None:
    score = voices(
        [event(0, 8, "F5")],
        *held("D4", "B3"),
        [event(0, 4, "G2"), event(BEAT, EIGHTH, "G2"), event(RESOLVED, 8 - RESOLVED, "A2")],
    )

    assert tones_of(classification(score)) == []


def test_a_percussion_note_makes_no_appoggiatura() -> None:
    upper = [event(BEAT, EIGHTH, "C5"), event(RESOLVED, 8 - RESOLVED, "B4")]
    score = voices(upper, *held("E4", "A3", "A2", "D3"))

    result = classification(score, percussion_streams=frozenset({(5, 1)}))

    assert tones_of(result) == []


def test_a_pitch_class_that_arrives_with_the_resolution_does_not_make_a_color_tone() -> None:
    score = voices(
        [*tied("C4", 3, BEAT + 1), event(BEAT + 1, 3, "B3")],
        [event(0, 4, "E4"), event(4, 4, "G4")],
        [event(0, 4, "G3"), event(4, 4, "D4")],
        [event(0, 4, "C3"), event(4, 1, "G2"), event(5, 3, "C3")],
    )

    result = classification(score)

    assert (tones_of(result), colors_of(result)) == ([("C4", SUSPENSION, BEAT)], [])


def test_two_voices_taking_the_pitch_class_in_turn_do_not_make_a_color_tone() -> None:
    # One voice has the C only at the beat and another only at the resolution, as when an
    # octave doubling of the suspending voice meets a voice that arrives with the resolution.
    score = suspension_score([*tied("C4", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "B3")])
    leaving = [event(0, RESOLVED, "C5"), event(RESOLVED, 8 - RESOLVED, "D5")]
    arriving = [event(0, RESOLVED, "A4"), event(RESOLVED, 8 - RESOLVED, "C6")]
    upper = [list(part.voices[0].events) for part in score.parts]

    result = classification(voices(*upper, leaving, arriving))

    assert colors_of(result) == []
    assert ("C4", SUSPENSION, BEAT) in tones_of(result)


def test_a_held_note_is_judged_at_the_first_tactus_onset_where_it_is_dissonant() -> None:
    alto = [*tied("C4", 2, RESOLVED), event(RESOLVED, 8 - RESOLVED, "B3")]

    result = classification(suspension_score(alto))

    assert tones_of(result) == [("C4", SUSPENSION, BEAT)]


def test_a_percussion_note_sustains_no_pitch_class() -> None:
    score = suspension_score([*tied("C4", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "B3")])
    with_timpani = voices(
        *[list(part.voices[0].events) for part in score.parts], [event(0, 8, "C2")]
    )

    result = classification(with_timpani, percussion_streams=frozenset({(5, 1)}))

    assert colors_of(result) == []


def test_a_dissonance_too_early_to_resolve_does_not_hide_a_later_suspension() -> None:
    # The shape of BWV 184.5 bar 4: held from beat 1, clashing with the passing bass of beat 2,
    # consonant again, and clashing on beat 3, from where it resolves within a beat.
    score = voices(
        [*tied("D4", 2, BEAT + 1), event(BEAT + 1, 3, "C#4")],
        [event(0, BEAT, "F#5"), event(BEAT, BEAT, "E5")],
        [
            event(0, 3, "B2"),
            event(3, EIGHTH, "A2"),
            event(BEAT - EIGHTH, EIGHTH, "G2"),
            event(BEAT, 4, "A2"),
        ],
    )

    result = classification(score)

    # The bass's passing G2 is an ordinary neighbor tone between two A2.
    assert tones_of(result) == [
        ("G2", NonChordToneKind.NEIGHBOR, BEAT - EIGHTH),
        ("D4", SUSPENSION, BEAT),
    ]


def test_a_fifth_above_the_lowest_beside_a_suspension_is_no_suspension() -> None:
    # A4 and G4 are both held over beat 2 and fall by step. Once the G is read as the F# it
    # resolves to, the A is the fifth of D major (Nico, December 26, 2026).
    score = voices(
        [*tied("A4", 3, BEAT + 1), event(BEAT + 1, 3, "G4")],
        [*tied("G4", 3, RESOLVED), event(RESOLVED, 8 - RESOLVED, "F#4")],
        [event(0, 3, "E3"), event(3, 1, "C3"), event(BEAT, 4, "D3")],
    )

    result = classification(score)

    assert tones_of(result) == [("G4", SUSPENSION, BEAT)]
