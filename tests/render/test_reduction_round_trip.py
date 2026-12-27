"""Criterion 21: the file written for a reduction reads back as its reduced score."""

import itertools
import tempfile
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from hypothesis.strategies import DrawFn
from tests.core_builders import event, part_of, score_of, spelled_pitch
from tests.corpus_scores import corpus_score, corpus_texture

from aretz_texture.analysis.harmony import analyze_harmony, analyze_surface_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, NonChordToneSettings
from aretz_texture.core.grand_staff import PIANO_LAYOUT, piano_layout
from aretz_texture.core.harmony import GranularityLevel
from aretz_texture.core.notation import NoteEvent, TieType
from aretz_texture.core.reduction import (
    Reduction,
    VoicedChord,
    VoicedTension,
    VoiceName,
    chord_symbol_marks,
    reduction_score,
)
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TimeSpan
from aretz_texture.eval.round_trip import RoundTripRoute, compare_scores
from aretz_texture.ingest.sources import read_grand_staff_file
from aretz_texture.render.piano_score import write_piano_score
from aretz_texture.voicing.planes import voice_from_planes

BWV66_6 = "bach/bwv66.6"
BAR_LENGTH = 4
PITCHES = ("F5", "C5", "G4", "D4", "B3", "G3", "E3", "C3", "G2")
# A dissonance and the resolution a step below it.
SUSPENSIONS = (("F4", "E4"), ("D5", "C5"), ("C4", "B3"), ("A3", "G3"), ("D4", "C4"))
GRID = Fraction(1, 4)


def sung(event: NoteEvent) -> tuple[str, Fraction, TieType | None]:
    """Return the pitch, duration and tie of a note of the reduced score."""
    pitch = event.pitches[0].pitch
    name = f"{pitch.step}{'#' * pitch.alter}{'b' * -pitch.alter}{pitch.octave}"
    return name, event.duration, event.pitches[0].tie


def write_and_read_back(
    source: Score, reduction: Reduction, directory: Path
) -> tuple[Score, Score]:
    reduced = reduction_score(reduction, source)
    path = directory / "reduction.musicxml"
    write_piano_score(reduced, piano_layout(reduced), path)
    return reduced, read_grand_staff_file(path, PIANO_LAYOUT)


@st.composite
def reductions_with_source(draw: DrawFn) -> tuple[Score, Reduction]:
    bar_count = draw(st.integers(min_value=1, max_value=3))
    total = bar_count * BAR_LENGTH
    steps = int(total / GRID)
    cuts = sorted(draw(st.sets(st.integers(1, steps - 1), max_size=6)))
    edges = [Fraction(index) * GRID for index in [0, *cuts, steps]]
    voice_choice = st.one_of(st.none(), st.sampled_from((*PITCHES, "F4", "C4", "A3")))
    chords = tuple(
        _chord(draw, onset, end, voice_choice) for onset, end in itertools.pairwise(edges)
    )
    source = score_of(
        *(part_of([event(0, BAR_LENGTH, "C4")]) for _ in range(4)),
        bar_durations=(BAR_LENGTH,) * bar_count,
    )
    return source, Reduction(chords=chords, lowest_plane_part_number=4)


def _chord(
    draw: DrawFn, onset: Fraction, end: Fraction, voice: st.SearchStrategy[str | None]
) -> VoicedChord:
    names = [draw(voice) for _ in range(4)]
    pitches = [None if name is None else spelled_pitch(name) for name in names]
    span_steps = int((end - onset) / GRID)
    tensions: list[VoicedTension] = []
    for voice_name, pitch in zip(VoiceName, pitches, strict=True):
        if pitch is None or not draw(st.booleans()):
            continue
        first = draw(st.integers(0, span_steps - 1))
        last = draw(st.integers(first + 1, span_steps))
        dissonance, resolution = draw(st.sampled_from(SUSPENSIONS))
        tensions.append(
            VoicedTension(
                voice=voice_name,
                pitch=spelled_pitch(dissonance),
                onset=onset + first * GRID,
                resolution=spelled_pitch(resolution),
                resolution_onset=onset + last * GRID,
                tied_into=draw(st.booleans()),
            )
        )
    return VoicedChord(
        span=TimeSpan(onset=onset, end=end),
        soprano=pitches[0],
        alto=pitches[1],
        tenor=pitches[2],
        bass=pitches[3],
        fermata=draw(st.booleans()),
        tensions=tuple(tensions),
    )


@pytest.mark.slow
@settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(case=reductions_with_source())
def test_any_reduction_reads_back_as_its_reduced_score(case: tuple[Score, Reduction]) -> None:
    source, reduction = case
    with tempfile.TemporaryDirectory() as directory:
        reduced, returned = write_and_read_back(source, reduction, Path(directory))

    assert compare_scores(reduced, returned, RoundTripRoute.GRAND_STAFF) == ()


def test_the_reduction_of_bwv66_6_reads_back_as_its_reduced_score(tmp_path: Path) -> None:
    score = corpus_score(BWV66_6)
    events = analyze_surface_harmony(score, corpus_texture(BWV66_6), NonChordToneSettings())
    reduction = voice_from_planes(events)
    reduced = reduction_score(reduction, score)
    path = tmp_path / "reduction.musicxml"

    write_piano_score(reduced, piano_layout(reduced), path, chord_names=chord_symbol_marks(events))
    returned = read_grand_staff_file(path, PIANO_LAYOUT)

    assert compare_scores(reduced, returned, RoundTripRoute.GRAND_STAFF) == ()


def test_bwv66_6_sings_its_suspensions_as_two_notes_inside_a_chord() -> None:
    score = corpus_score(BWV66_6)
    texture = corpus_texture(BWV66_6)
    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())

    for level in (GranularityLevel.SURFACE, GranularityLevel.HARMONIC_RHYTHM):
        reduced = reduction_score(voice_from_planes(analysis.cut(level)), score)
        alto = {e.onset: e for e in reduced.parts[1].voices[0].events}
        tenor = {e.onset: e for e in reduced.parts[2].voices[0].events}

        assert (sung(alto[Fraction(13)]), sung(alto[Fraction(14)])) == (
            ("F#4", 1, None),
            ("E4", 1, None),
        )
        # Bar 8, beat 3: the tenor's C#4 is tied over in the source and another voice attacks.
        assert sung(tenor[Fraction(31)]) == ("C#4", 1, TieType.STOP)
        assert sung(tenor[Fraction(32)])[0] == "B3"


@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(case=reductions_with_source())
def test_voices_attack_only_at_chord_tension_and_resolution_onsets(
    case: tuple[Score, Reduction],
) -> None:
    source, reduction = case
    reduced = reduction_score(reduction, source)

    for part, voice in zip(reduced.parts, VoiceName, strict=True):
        events = part.voices[0].events
        attacks = {e.onset for e in events if e.pitches[0].tie in {None, TieType.START}}
        chord_onsets = {c.span.onset for c in reduction.chords if c.pitch_of(voice)}
        tensions = [t for c in reduction.chords for t in c.tensions if t.voice is voice]
        starts = chord_onsets | {t.onset for t in tensions}
        starts |= {
            t.resolution_onset
            for c in reduction.chords
            for t in c.tensions
            if t.voice is voice and t.resolution_onset < c.span.end
        }
        held_over = {t.onset for t in tensions if t.tied_into}
        assert starts - held_over <= attacks <= starts
        assert sum(e.duration for e in events) == sum(
            c.span.end - c.span.onset for c in reduction.chords if c.pitch_of(voice)
        )
