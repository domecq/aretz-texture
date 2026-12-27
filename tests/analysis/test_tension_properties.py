"""Spec 005, section 4: properties of the dissonance rules (criteria 19, 27, 30 to 32)."""

from dataclasses import dataclass
from fractions import Fraction

from hypothesis import HealthCheck, given, reject, settings
from hypothesis import strategies as st
from hypothesis.strategies import DrawFn
from tests.analysis.harmony_scores import pitch_text
from tests.analysis.tension_scores import classification, notes_of
from tests.core_builders import event, part_of, score_of, spelled_pitch
from tests.strategies import four_part_scores, scores

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.non_chord_tones import classify_dissonances
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import SilentPhraseError
from aretz_texture.core.harmony import HarmonicWindow
from aretz_texture.core.notation import STEP_NAMES, NoteEvent, SpelledPitch, TieType
from aretz_texture.core.score import Score
from aretz_texture.eval.lost_pitch_classes import LostPitchClassSettings, lost_pitch_class_lines

DEFAULTS = NonChordToneSettings()
# Whole scores are drawn and analyzed, so the time of an example is not what is tested.
RELAXED = settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.too_slow])

type Chord = tuple[str, str, str, str]

# Root position triads as (soprano, alto, tenor, bass): no dissonance sounds in any of them.
C_MAJOR: Chord = ("C5", "E4", "G3", "C3")
F_MAJOR: Chord = ("C5", "F4", "A3", "F3")
G_MAJOR: Chord = ("B4", "D4", "G3", "G2")
TRIADS = (C_MAJOR, F_MAJOR, G_MAJOR)
G_MAJOR_UNDER_D: Chord = ("D5", "B3", "G3", "G2")
# (preparing chord, voice, dissonance over C major, its resolution, tied over)
SHAPES = {
    "four three, tied": (F_MAJOR, 1, "F4", "E4", True),
    "four three, repeated": (F_MAJOR, 1, "F4", "E4", False),
    # In the soprano, whose root the bass keeps, so the third stays in the alto.
    "nine eight": (G_MAJOR_UNDER_D, 0, "D5", "C5", True),
    "appoggiatura": (C_MAJOR, 1, "F4", "E4", False),
}
# (letters, semitones) of a transposition: unison, major second, perfect fourth and fifth.
TRANSPOSITIONS = ((0, 0), (1, 2), (3, 5), (4, 7))


@dataclass(frozen=True)
class Inserted:
    """A score of quarter note triads and the same score with one tension inserted."""

    plain: Score
    with_tension: Score
    transposed: Score  # the score with the tension, transposed
    transposition: tuple[int, int]


def transposed(pitch: str, transposition: tuple[int, int]) -> str:
    letters, semitones = transposition
    start = spelled_pitch(pitch)
    index = STEP_NAMES.index(start.step) + letters
    step = STEP_NAMES[index % len(STEP_NAMES)]
    octave = start.octave + index // len(STEP_NAMES)
    natural = SpelledPitch(step=step, alter=0, octave=octave)
    alter = start.sounding_semitones() + semitones - natural.sounding_semitones()
    return f"{step}{'#' * alter}{'b' * -alter}{octave}"


def chord_score(
    chords: list[Chord],
    insertion: tuple[int, int, str, str, bool] | None,
    transposition: tuple[int, int] = (0, 0),
) -> Score:
    """Return four voices of quarter notes, with one voice's dissonance inserted at a beat."""
    voices: list[list[NoteEvent]] = [[], [], [], []]
    for beat, chord in enumerate(chords):
        for voice, pitch in zip(voices, chord, strict=True):
            voice.append(event(beat, 1, transposed(pitch, transposition)))
    if insertion is not None:
        beat, number, dissonance, resolution, is_tied = insertion
        half = Fraction(1, 2)
        dissonance = transposed(dissonance, transposition)
        start, stop = (TieType.START, TieType.STOP) if is_tied else (None, None)
        voice = voices[number]
        if is_tied:
            voice[beat - 1] = event(beat - 1, 1, dissonance, tie=start)
        voice[beat : beat + 1] = [
            event(beat, half, dissonance, tie=stop),
            event(beat + half, half, transposed(resolution, transposition)),
        ]
    bars = -(-len(chords) // 4)
    return score_of(*(part_of(voice) for voice in voices), bar_durations=(4,) * bars)


@st.composite
def scores_with_tensions(draw: DrawFn) -> Inserted:
    """Return triads into which one suspension or appoggiatura is inserted at a beat."""
    shape = SHAPES[draw(st.sampled_from(sorted(SHAPES)))]
    preparing, number, dissonance, resolution, is_tied = shape
    before = draw(st.lists(st.sampled_from(TRIADS), max_size=3))
    after = draw(st.lists(st.sampled_from(TRIADS), max_size=3))
    chords = [*before, preparing, C_MAJOR, *after]
    chords += [C_MAJOR] * (-len(chords) % 4)
    insertion = (len(before) + 1, number, dissonance, resolution, is_tied)
    transposition = draw(st.sampled_from(TRANSPOSITIONS))
    return Inserted(
        plain=chord_score(chords, None),
        with_tension=chord_score(chords, insertion),
        transposed=chord_score(chords, insertion, transposition),
        transposition=transposition,
    )


def windows_of(score: Score) -> tuple[HarmonicWindow, ...]:
    try:
        texture = analyze_texture(score, TexturalAnalysisSettings())
    except SilentPhraseError:
        reject()
    return segment_harmony(score, texture, DEFAULTS)


def held_classes(windows: tuple[HarmonicWindow, ...]) -> list[tuple[object, ...]]:
    return [
        (window.span, frozenset(pitch.pitch_class() for pitch in window.chord_tones))
        for window in windows
    ]


@RELAXED
@given(scores_with_tensions())
def test_a_tension_does_not_change_the_harmony(drawn: Inserted) -> None:
    windows = windows_of(drawn.with_tension)

    assert held_classes(windows) == held_classes(windows_of(drawn.plain))
    assert sum(len(window.tensions) for window in windows) == 1


@RELAXED
@given(scores_with_tensions())
def test_the_resolution_of_a_tension_is_a_chord_tone_and_its_dissonance_is_not(
    drawn: Inserted,
) -> None:
    for window in windows_of(drawn.with_tension):
        held = {pitch.pitch_class() for pitch in window.chord_tones}
        for tension in window.tensions:
            assert tension.tone.resolution is not None
            assert tension.tone.resolution.pitch_class() in held
            assert tension.tone.note.pitch.pitch_class() not in held


@RELAXED
@given(scores_with_tensions())
def test_transposing_a_score_transposes_its_tensions_and_keeps_their_kinds(
    drawn: Inserted,
) -> None:
    def described(score: Score, transposition: tuple[int, int]) -> list[tuple[str, ...]]:
        return [
            (
                tone.kind,
                transposed(pitch_text(tone.note.pitch), transposition),
                transposed(pitch_text(tone.resolution), transposition),
            )
            for tone in classification(score).non_chord_tones
            if tone.resolution is not None
        ]

    expected = described(drawn.with_tension, drawn.transposition)

    assert described(drawn.transposed, (0, 0)) == expected


@RELAXED
@given(st.data(), scores())
def test_permuting_the_notes_does_not_change_the_classification(
    data: st.DataObject, score: Score
) -> None:
    notes = notes_of(score)
    permuted = tuple(data.draw(st.permutations(notes)))

    assert classify_dissonances(score, permuted, DEFAULTS) == classify_dissonances(
        score, notes, DEFAULTS
    )


@RELAXED
@given(st.data(), scores())
def test_permuting_the_parts_does_not_change_tensions_nor_color_tones(
    data: st.DataObject, score: Score
) -> None:
    def summary(windows: tuple[HarmonicWindow, ...]) -> list[str]:
        return [
            str(
                sorted(
                    (t.tone.note.pitch.highest_first_key(), t.tone.from_onset, t.tone.kind)
                    for t in window.tensions
                )
                + sorted(
                    (c.note.pitch.highest_first_key(), c.onset, c.rule) for c in window.color_tones
                )
            )
            for window in windows
        ]

    order = data.draw(st.permutations(range(len(score.parts))))
    permuted = score.model_copy(update={"parts": tuple(score.parts[index] for index in order)})

    assert summary(windows_of(permuted)) == summary(windows_of(score))


def is_outside_every_window(line_text: str) -> bool:
    carriers = line_text.rsplit(": ", maxsplit=1)[1].split("; ")
    return all(carrier.endswith(" no window") for carrier in carriers)


@RELAXED
@given(st.one_of(four_part_scores(), scores_with_tensions().map(lambda drawn: drawn.with_tension)))
def test_the_guard_is_empty_for_four_voices(score: Score) -> None:
    windows = windows_of(score)
    texture = analyze_texture(score, TexturalAnalysisSettings())

    lines = lost_pitch_class_lines("any", score, texture, windows, LostPitchClassSettings())

    # A note carried into a phrase before its first attack lies in no window (spec 003), which
    # is no rule removing it (spec 005, section 7).
    assert [text for text in lines if not is_outside_every_window(text)] == []


@RELAXED
@given(st.one_of(scores(), scores_with_tensions().map(lambda drawn: drawn.with_tension)))
def test_a_longer_appoggiatura_limit_never_removes_a_tension(score: Score) -> None:
    def tensions(limit: Fraction) -> set[tuple[object, ...]]:
        chosen = NonChordToneSettings(maximum_appoggiatura_duration=limit)
        return {
            (tone.note.stream, tone.note.onset, tone.note.pitch, tone.kind)
            for tone in classification(score, chosen).non_chord_tones
            if tone.resolution is not None
        }

    assert tensions(Fraction(1, 4)) <= tensions(Fraction(1, 2)) <= tensions(Fraction(1))
