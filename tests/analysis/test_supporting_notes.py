"""The supporting note rule, percussion and plane notes: criteria 5 and 9 to 11 of spec 004."""

from fractions import Fraction

import pytest
from tests.analysis.ensemble_scores import Events, ensemble, held
from tests.analysis.harmony_scores import EIGHTH, line, pitch_text
from tests.core_builders import event

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import ChordIdentity, HarmonicWindow, NonChordToneKind
from aretz_texture.core.score import Score

SIXTEENTH = Fraction(1, 4)
# A voice that repeats its pitch keeps three times the attacks of the voice that shares its
# pitch class, so the two do not fuse and the phrase keeps five planes (issue #22).
CHOIR = (
    ("Soprano", line(("G4", 1), ("G4", 1), ("G4", 2))),
    ("Alto", held("D4", 4)),
    ("Tenor", held("B3", 4)),
    ("Bass", held("G3", 4)),
)


def over_the_choir(name: str, events: Events) -> Score:
    """Return the held G major choir under one instrument: a phrase of five planes."""
    return ensemble((name, events), *CHOIR, bars=1)


def windows_of(score: Score, settings: NonChordToneSettings | None = None) -> list[HarmonicWindow]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return list(segment_harmony(score, texture, settings or NonChordToneSettings()))


def symbols_of(score: Score) -> list[str]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    events = analyze_surface_harmony(score, texture, NonChordToneSettings())
    return [
        event.reading.symbol() if isinstance(event.reading, ChordIdentity) else "?"
        for event in events
    ]


def ornaments_of(windows: list[HarmonicWindow]) -> list[tuple[str, Fraction, Fraction]]:
    """Describe each supporting ornament as (pitch, from, until)."""
    return [
        (pitch_text(tone.note.pitch), tone.from_onset, tone.until or Fraction(0))
        for window in windows
        for tone in window.non_chord_tones
        if tone.kind is NonChordToneKind.SUPPORTING_ORNAMENT
    ]


def chord_pitches(windows: list[HarmonicWindow]) -> set[str]:
    return {pitch_text(pitch) for window in windows for pitch in window.chord_tones}


@pytest.mark.parametrize(
    ("notes", "counting"),
    [
        pytest.param([(None, 1), ("F5", 1)], "F5", id="a quarter counts by duration"),
        pytest.param(
            [(None, 1), ("F5", EIGHTH), ("E5", EIGHTH)], "F5", id="a seventh resolving by step"
        ),
        pytest.param([(None, 1), ("D6", SIXTEENTH)], "D6", id="a doubling"),
        pytest.param([(None, 1), ("A4", 2), ("B4", SIXTEENTH)], "A4", id="a half note"),
        pytest.param([(None, 1), ("D5", EIGHTH), ("D5", EIGHTH)], "D5", id="repetitions add up"),
        pytest.param([(None, 1), ("A4", EIGHTH), ("A4", EIGHTH)], "A4", id="repeated foreign"),
    ],
)
def test_a_supporting_note_counts(notes: list[tuple[str | None, Fraction]], counting: str) -> None:
    windows = windows_of(over_the_choir("Violin", line(*notes)))

    assert counting not in {pitch for pitch, _, _ in ornaments_of(windows)}


def test_a_seventh_that_rises_is_a_supporting_ornament_and_the_window_reads_the_choir() -> None:
    score = over_the_choir("Violin", line((None, 1), ("F5", EIGHTH), ("G5", EIGHTH)))

    assert ornaments_of(windows_of(score)) == [("F5", 1, Fraction(3, 2))]
    assert symbols_of(score) == ["G"]


@pytest.mark.parametrize(("minimum", "counts"), [(Fraction(1, 2), True), (Fraction(1), False)])
def test_the_shortest_counting_duration_is_a_setting(minimum: Fraction, counts: bool) -> None:
    score = over_the_choir("Violin", line((None, 1), ("F5", EIGHTH), ("C5", EIGHTH)))
    settings = NonChordToneSettings(minimum_supporting_chord_tone_duration=minimum)

    assert ("F5" in chord_pitches(windows_of(score, settings))) is counts


def test_a_held_over_note_is_judged_again_in_the_next_tactus() -> None:
    score = over_the_choir("Horn", line((None, 1), ("A4", Fraction(3, 2)), ("D4", EIGHTH)))

    windows = windows_of(score)

    assert ornaments_of(windows) == [("A4", 2, Fraction(5, 2))]
    assert [(window.span.onset, len(window.chord_tones)) for window in windows] == [(0, 4), (1, 5)]


def test_a_note_that_stops_counting_while_it_is_the_lowest_opens_a_window() -> None:
    score = over_the_choir("Horn", line((None, 1), ("A2", Fraction(3, 2))))

    windows = windows_of(score)

    assert [(window.span.onset, pitch_text(window.bass())) for window in windows] == [
        (0, "G3"),
        (1, "A2"),
        (2, "G3"),
    ]


def test_a_note_that_starts_counting_before_the_first_read_attack_opens_the_first_window() -> None:
    score = ensemble(
        ("Violin", line((None, EIGHTH), ("A5", 3 * EIGHTH), (None, 2))),
        ("Soprano", line((None, 2), ("G4", EIGHTH), ("G4", EIGHTH), ("G4", 1))),
        ("Alto", line((None, 2), ("D4", 2))),
        ("Tenor", line((None, 2), ("B3", 2))),
        ("Bass", line((None, 2), ("G3", 2))),
        bars=1,
    )

    windows = windows_of(score)

    assert [pitch_text(pitch) for pitch in windows[0].chord_tones] == ["A5"]
    assert (windows[0].span.onset, windows[0].span.end) == (1, 2)


def test_a_note_counts_where_the_kept_streams_complete_its_beat_of_that_pitch_class() -> None:
    # The shape of BWV 252 bar 4 beat 1: the horn holds G over the barline of the beat for
    # half a beat and the alto takes the same G for the other half (spec 004, section 4.4).
    score = ensemble(
        ("Horn", line((None, EIGHTH), ("G4", 1))),
        ("Soprano", line(("C5", 1), ("C5", 1), ("C5", 2))),
        ("Alto", line(("A4", 1), ("C4", EIGHTH), ("G4", EIGHTH), ("A4", 2))),
        ("Tenor", held("E4", 4)),
        ("Bass", held("C3", 4)),
        bars=1,
    )

    windows = windows_of(score)

    assert ornaments_of(windows) == [("G4", Fraction(1, 2), Fraction(1))]
    at_beat_two = [window for window in windows if window.span.onset == 1]
    assert "G4" in chord_pitches(at_beat_two)


def test_an_ornament_running_over_a_beat_is_no_reading_instant_at_the_beat() -> None:
    score = ensemble(
        ("Violin", line((None, EIGHTH), ("F#5", 1), (None, Fraction(5, 2)))),
        ("Soprano", line(("G4", SIXTEENTH), ("G4", SIXTEENTH), ("G4", Fraction(7, 2)))),
        ("Alto", held("D4", 4)),
        ("Tenor", held("B3", 4)),
        ("Bass", line(("G3", 3 * SIXTEENTH), ("A3", EIGHTH), ("B3", 11 * SIXTEENTH))),
        bars=1,
    )

    windows = windows_of(score)

    assert [window.span.onset for window in windows] == [0, Fraction(5, 4)]


def test_a_phrase_of_percussion_planes_alone_has_no_window() -> None:
    score = ensemble(
        *(
            (
                "Timpani",
                line((None, number * SIXTEENTH), (pitch, 1), (None, 3 - number * SIXTEENTH)),
            )
            for number, pitch in enumerate(("C3", "D3", "E3", "F3", "G3"))
        ),
        bars=1,
    )

    assert windows_of(score) == []


def test_a_kept_passing_tone_does_not_complete_the_beat_of_a_supporting_note() -> None:
    score = ensemble(
        ("Horn", line((None, EIGHTH), ("G4", 1))),
        ("Soprano", line(("C5", 1), ("C5", 1), ("C5", 2))),
        ("Alto", line(("A4", 1), ("F4", EIGHTH), ("G4", EIGHTH), ("A4", 2))),
        # From beat 2 the alto's F4 is the root of F major, so it is no appoggiatura and the G4
        # after it stays a passing tone (spec 005, section 3.3).
        ("Tenor", line(("E4", 1), ("A3", 3))),
        ("Bass", line(("C3", 1), ("F3", 3))),
        bars=1,
    )

    windows = windows_of(score)

    assert ornaments_of(windows) == [("G4", Fraction(1, 2), 1), ("G4", 1, Fraction(3, 2))]


def test_an_instrument_can_double_the_resolution_of_a_suspension() -> None:
    # The shape of BWV 252 bar 9 beat 3: the alto suspends B into the beat and resolves to an A
    # that it repeats on the next beat. A resolution is a chord tone and no anticipation (spec
    # 005, section 3.3), so the horn's A doubles it.
    score = ensemble(
        ("Horn", line((None, 3 * EIGHTH), ("A4", EIGHTH))),
        ("Soprano", line(("D5", 1), ("C5", 1), ("C5", 2))),
        ("Alto", line(("B4", 3 * EIGHTH), ("A4", EIGHTH), ("A4", 2))),
        ("Tenor", line(("D4", 1), ("E4", 3))),
        ("Bass", line(("G3", 1), ("C3", 3))),
        bars=1,
    )

    windows = windows_of(score)

    assert ornaments_of(windows) == []


def test_a_pedal_counts_only_where_it_doubles_the_choir() -> None:
    score = over_the_choir("Horn", held("A4", 4))

    assert "A4" not in chord_pitches(windows_of(score))


def test_the_passing_tones_of_spec_003_are_not_judged_again() -> None:
    score = over_the_choir("Violin", line(("G5", Fraction(3, 2)), ("A5", EIGHTH), ("B5", 1)))

    (tone,) = [tone for window in windows_of(score) for tone in window.non_chord_tones]

    assert tone.kind is NonChordToneKind.PASSING


A_MINOR = (
    ("Soprano", held("C5", 4)),
    ("Alto", line(("A4", 1), ("A4", 1), ("A4", 2))),
    ("Tenor", held("E4", 4)),
    ("Bass", held("A2", 4)),
    ("Violin", line(("C6", 1), ("E6", 1), ("C6", 1), ("E6", 1))),
)


def under_timpani(*notes: tuple[str | None, int]) -> list[HarmonicWindow]:
    return windows_of(ensemble(*A_MINOR, ("Timpani", line(*notes)), bars=1))


def test_a_timpani_note_is_recorded_as_reinforcing_or_as_an_accent() -> None:
    windows = under_timpani(("A2", 1), ("D3", 1))

    recorded = [
        (pitch_text(drum.note.pitch), drum.reinforces)
        for window in windows
        for drum in window.percussion_notes
    ]
    assert recorded == [("A2", True), ("D3", False)]


def test_a_timpani_note_is_no_chord_tone_opens_no_window_and_is_no_plane_note() -> None:
    windows = under_timpani(("D3", 1), ("G1", 1), ("D3", 2))

    assert [window.span.onset for window in windows] == [0]
    assert chord_pitches(windows) == {"C6", "C5", "A4", "E4", "A2"}
    assert [pitch_text(note.pitch) for note in windows[0].plane_notes][-1] == "A2"


def test_a_timpani_fused_with_the_vocal_bass_never_sets_the_bass() -> None:
    bass = ["C3", "D3", "E3", "F3", "G3", "A3", "B3", "C4", "D4", "E4"]
    timpani = [*bass[:4], "C2", *bass[5:]]
    score = ensemble(
        ("Soprano", held("G5", 10)),
        ("Alto", held("E5", 10)),
        ("Tenor", held("C5", 10)),
        ("Oboe", held("A4", 10)),
        ("Bass", line(*((pitch, 1) for pitch in bass))),
        ("Timpani", line(*((pitch, 1) for pitch in timpani))),
        bars=3,
    )

    windows = windows_of(score)

    texture = analyze_texture(score, TexturalAnalysisSettings())
    assert len(texture.phrases[0].configuration.leaves()) == 5
    assert "C2" not in chord_pitches(windows)
    assert "C2" not in {pitch_text(note.pitch) for w in windows for note in w.plane_notes}


def test_the_melody_plane_takes_its_soprano_where_an_instrument_of_it_is_higher() -> None:
    soprano = ["A4", "B4", "C5", "D5", "E5", "F5", "G5", "A4", "B4", "C5"]
    cornet = [*soprano[:4], "B5", *soprano[5:]]
    score = ensemble(
        ("Cornet", line(*((pitch, 1) for pitch in cornet))),
        ("Soprano", line(*((pitch, 1) for pitch in soprano))),
        ("Alto", held("E4", 10)),
        ("Tenor", held("C4", 10)),
        ("Oboe", held("G3", 10)),
        ("Bass", held("A2", 10)),
        bars=3,
    )

    window = next(window for window in windows_of(score) if window.span.onset == 4)

    assert "B5" in {pitch_text(pitch) for pitch in window.chord_tones}
    assert pitch_text(window.plane_notes[0].pitch) == "E5"


def test_an_instrument_doubling_an_appoggiatura_adds_no_chord_seventh() -> None:
    # The alto's E4 on beat 2 is an appoggiatura to F4. The flute doubling it keeps the rules
    # of spec 003 (spec 005, section 3.3), so only this keeps its E from counting as the
    # seventh of F major resolving to the D of the last beat.
    score = ensemble(
        ("Soprano", line(("C5", 1), ("F5", 1), (None, 5), ("C5", 1))),
        ("Alto", line(("C5", 1), ("E4", EIGHTH), ("F4", EIGHTH), (None, 5), ("D4", 1))),
        ("Tenor", line(("C5", 1), (None, 5), ("C3", 1), ("C3", 1))),
        ("Bass", line(("C5", 1), ("A3", 1), (None, 5), ("C3", 1))),
        ("Violin", line(("C5", 1))),
        ("Flute", line(("C6", 1), ("E5", EIGHTH), ("F5", EIGHTH), (None, 5), ("D5", 1))),
    )

    windows = windows_of(score)

    assert ("E5", Fraction(1), Fraction(3, 2)) in ornaments_of(windows)


def test_a_later_kept_note_does_not_complete_the_beat_of_a_doubled_appoggiatura() -> None:
    # The alto's E4 is an appoggiatura to D4 and the flute doubles it. The oboe's E2 sounds the
    # rest of the beat, which must not make the flute's eighth count (spec 004: an octave
    # doubling adds no pitch class).
    rest = (None, 6)
    score = ensemble(
        ("Soprano", line(("C5", 1), (None, 5), ("C5", 1), ("C5", 1))),
        ("Alto", line(("E4", EIGHTH), ("D4", EIGHTH))),
        ("Tenor", line(("C5", 1))),
        ("Bass", line(("C5", 1))),
        ("Violin", line(("C5", 1), (None, 5), ("C2", 1), ("D2", 1))),
        ("Horn", line(("D2", 1), rest)),
        ("Oboe", line(("C5", EIGHTH), ("E2", EIGHTH))),
        ("Flute", line(("E5", EIGHTH), ("D5", EIGHTH))),
    )

    assert ("E5", Fraction(0), EIGHTH) in ornaments_of(windows_of(score))


def test_a_supporting_note_under_a_fermata_counts() -> None:
    last = event(1, EIGHTH, "F5", fermata=True)
    score = over_the_choir("Violin", [last])

    assert "F5" in chord_pitches(windows_of(score))
    assert ornaments_of(windows_of(score)) == []
