"""Criterion 19: the four part score written from a reduction."""

from fractions import Fraction

from tests.core_builders import event, part_of, plane_event, score_of, spelled_pitch
from tests.corpus_scores import corpus_score, corpus_texture

from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.grand_staff import piano_layout
from aretz_texture.core.notation import NoteEvent, TieType
from aretz_texture.core.reduction import Reduction, VoicedChord, reduction_score
from aretz_texture.core.score import KeySignatureChange, Score
from aretz_texture.core.texture import TimeSpan
from aretz_texture.voicing.planes import voice_from_planes

BWV66_6 = "bach/bwv66.6"


def chord(
    onset: Fraction | int,
    end: Fraction | int,
    *voices: str | None,
    fermata: bool = False,
) -> VoicedChord:
    soprano, alto, tenor, bass = [None if name is None else spelled_pitch(name) for name in voices]
    return VoicedChord(
        span=TimeSpan(onset=Fraction(onset), end=Fraction(end)),
        soprano=soprano,
        alto=alto,
        tenor=tenor,
        bass=bass,
        fermata=fermata,
    )


def source_of(*bar_durations: int, sharps: int = 0) -> Score:
    key = [KeySignatureChange(onset=Fraction(0), sharps=sharps)]
    return score_of(
        *(part_of([event(0, 1, "C4")], key_signatures=key) for _ in range(4)),
        bar_durations=bar_durations,
    )


def events_of(score: Score, part_number: int) -> tuple[NoteEvent, ...]:
    return score.parts[part_number - 1].voices[0].events


def without_tensions(reduction: Reduction) -> Reduction:
    """Return the reduction with plain chords, whose attacks and ties are those of spec 003.

    A chord with a tension attacks inside its span and may be tied into (spec 005, criteria 22
    to 24), so the two corpus tests of spec 003 read the chords without them.
    """
    chords = tuple(c.model_copy(update={"tensions": ()}) for c in reduction.chords)
    return reduction.model_copy(update={"chords": chords})


def test_the_score_has_four_unnamed_parts_with_one_notated_voice_each() -> None:
    reduction = Reduction(chords=(chord(0, 4, "G4", "D4", "B3", "G2"),), lowest_plane_part_number=4)

    reduced = reduction_score(reduction, source_of(4, 4))

    assert len(reduced.parts) == 4
    assert [part.name for part in reduced.parts] == [None] * 4
    assert [len(part.voices) for part in reduced.parts] == [1] * 4


def test_the_bars_and_time_signatures_are_those_of_the_source() -> None:
    source = source_of(1, 4, 3)
    reduction = Reduction(chords=(chord(0, 1, "G4", "D4", "B3", "G2"),), lowest_plane_part_number=4)

    reduced = reduction_score(reduction, source)

    assert reduced.bars == source.bars
    assert reduced.time_signatures == source.time_signatures


def test_each_sounding_voice_attacks_at_every_chord_onset_even_on_a_repeated_pitch() -> None:
    reduction = Reduction(
        chords=(
            chord(0, 1, "G4", "D4", "B3", "G2"),
            chord(1, 2, "G4", "E4", "C4", "C3"),
        ),
        lowest_plane_part_number=4,
    )

    reduced = reduction_score(reduction, source_of(4))

    soprano = events_of(reduced, 1)
    assert [(e.onset, e.duration) for e in soprano] == [(0, 1), (1, 1)]
    assert [e.pitches[0].tie for e in soprano] == [None, None]


def test_a_resting_voice_has_no_event_during_the_chord() -> None:
    reduction = Reduction(chords=(chord(0, 2, "G4", "D4", None, "G2"),), lowest_plane_part_number=4)

    reduced = reduction_score(reduction, source_of(4))

    assert events_of(reduced, 3) == ()
    assert len(events_of(reduced, 4)) == 1


def test_a_chord_crossing_a_bar_line_is_tied_across_it() -> None:
    reduction = Reduction(chords=(chord(2, 6, "G4", "D4", "B3", "G2"),), lowest_plane_part_number=4)

    reduced = reduction_score(reduction, source_of(4, 4))

    soprano = events_of(reduced, 1)
    assert [(e.onset, e.duration) for e in soprano] == [(2, 2), (4, 2)]
    assert [e.pitches[0].tie for e in soprano] == [TieType.START, TieType.STOP]


def test_a_chord_over_three_bars_continues_the_tie_in_the_middle_bar() -> None:
    reduction = Reduction(
        chords=(chord(2, 10, "G4", "D4", "B3", "G2"),), lowest_plane_part_number=4
    )

    reduced = reduction_score(reduction, source_of(4, 4, 4))

    assert [e.pitches[0].tie for e in events_of(reduced, 4)] == [
        TieType.START,
        TieType.CONTINUE,
        TieType.STOP,
    ]


def test_a_duration_that_is_not_one_note_value_is_split_and_tied() -> None:
    reduction = Reduction(
        chords=(chord(Fraction(3, 4), 4, "G4", "D4", "B3", "G2"),), lowest_plane_part_number=4
    )

    reduced = reduction_score(reduction, source_of(4))

    soprano = events_of(reduced, 1)
    assert [(e.onset, e.duration) for e in soprano] == [
        (Fraction(3, 4), Fraction(3)),
        (Fraction(15, 4), Fraction(1, 4)),
    ]
    assert [e.pitches[0].tie for e in soprano] == [TieType.START, TieType.STOP]


def test_dotted_and_double_dotted_durations_stay_in_one_piece() -> None:
    reduction = Reduction(
        chords=(
            chord(0, Fraction(3, 2), "G4", "D4", "B3", "G2"),
            chord(Fraction(3, 2), Fraction(13, 4), "G4", "D4", "B3", "G2"),
        ),
        lowest_plane_part_number=4,
    )

    reduced = reduction_score(reduction, source_of(4))

    assert [e.duration for e in events_of(reduced, 1)] == [Fraction(3, 2), Fraction(7, 4)]


def test_the_fermata_goes_on_every_sounding_voice_of_the_chord() -> None:
    reduction = Reduction(
        chords=(chord(0, 4, "G4", "D4", None, "G2", fermata=True),), lowest_plane_part_number=4
    )

    reduced = reduction_score(reduction, source_of(4))

    assert [events_of(reduced, n)[0].fermata for n in (1, 2, 4)] == [True, True, True]


def test_the_key_signatures_are_those_of_the_part_of_the_lowest_plane() -> None:
    sharps = [KeySignatureChange(onset=Fraction(0), sharps=3)]
    source = score_of(
        part_of([event(0, 4, "C4")]),
        part_of([event(0, 4, "C4")]),
        part_of([event(0, 4, "C4")]),
        part_of([event(0, 4, "C4")], key_signatures=sharps),
    )
    reduction = Reduction(chords=(chord(0, 4, "G4", "D4", "B3", "G2"),), lowest_plane_part_number=4)

    reduced = reduction_score(reduction, source)

    assert all(part.key_signatures == tuple(sharps) for part in reduced.parts)


def test_the_reduction_of_a_voiced_event_keeps_its_span() -> None:
    reduction = voice_from_planes((plane_event(1, 3, "G4", "D4", "B3", "G2"),))

    reduced = reduction_score(reduction, source_of(4))

    assert [(e.onset, e.end()) for e in events_of(reduced, 2)] == [(1, 3)]


def test_bwv66_6_reduction_is_accepted_by_the_piano_layout() -> None:
    score = corpus_score(BWV66_6)
    events = analyze_surface_harmony(score, corpus_texture(BWV66_6), NonChordToneSettings())

    reduced = reduction_score(voice_from_planes(events), score)

    assert piano_layout(reduced).placement(1).voice_number == 1


def test_bwv66_6_reduction_attacks_every_sounding_voice_at_every_chord_onset_and_nowhere_else() -> (
    None
):
    score = corpus_score(BWV66_6)
    events = analyze_surface_harmony(score, corpus_texture(BWV66_6), NonChordToneSettings())
    reduction = without_tensions(voice_from_planes(events))

    reduced = reduction_score(reduction, score)

    for part_number, voice in enumerate(("soprano", "alto", "tenor", "bass"), start=1):
        chord_onsets = {c.span.onset for c in reduction.chords if getattr(c, voice) is not None}
        # A tie stop is not an attack.
        attacks = {
            e.onset for e in events_of(reduced, part_number) if e.pitches[0].tie != TieType.STOP
        }
        assert attacks == chord_onsets


def test_bwv66_6_reduction_ties_exactly_where_a_chord_crosses_a_bar_line() -> None:
    score = corpus_score(BWV66_6)
    events = analyze_surface_harmony(score, corpus_texture(BWV66_6), NonChordToneSettings())
    reduction = without_tensions(voice_from_planes(events))
    bar_onsets = {bar.onset for bar in score.bars}

    reduced = reduction_score(reduction, score)

    for part_number, voice in enumerate(("soprano", "alto", "tenor", "bass"), start=1):
        crossings = {
            bar_onset
            for c in reduction.chords
            if getattr(c, voice) is not None
            for bar_onset in bar_onsets
            if c.span.onset < bar_onset < c.span.end
        }
        stops = {
            e.onset
            for e in events_of(reduced, part_number)
            if e.pitches[0].tie is not None and e.pitches[0].tie is not TieType.START
        }
        assert stops == crossings
