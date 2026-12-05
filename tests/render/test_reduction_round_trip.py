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

from aretz_texture.analysis.harmony import analyze_surface_harmony
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.grand_staff import PIANO_LAYOUT, piano_layout
from aretz_texture.core.reduction import (
    Reduction,
    VoicedChord,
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
GRID = Fraction(1, 4)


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
    voice_choice = st.one_of(st.none(), st.sampled_from(PITCHES))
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
    return VoicedChord(
        span=TimeSpan(onset=onset, end=end),
        soprano=pitches[0],
        alto=pitches[1],
        tenor=pitches[2],
        bass=pitches[3],
        fermata=draw(st.booleans()),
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
