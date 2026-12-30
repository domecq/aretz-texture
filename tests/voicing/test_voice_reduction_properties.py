"""Spec 004, criteria 18 and 30 and section 6: properties of the voicing by roles."""

from itertools import combinations
from random import Random

from hypothesis import assume, given
from hypothesis import strategies as st
from hypothesis.strategies import DrawFn
from tests.analysis.harmony_scores import pitch_text
from tests.analysis.test_supporting_notes_properties import (
    EXAMPLES,
    Notes,
    named_ensembles,
    score_from,
)
from tests.analysis.test_tension_properties import TRANSPOSITIONS, transposed

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordMember,
    GranularityLevel,
    HarmonicEvent,
    PitchName,
)
from aretz_texture.core.notation import SpelledPitch
from aretz_texture.core.reduction import VoicedChord, VoiceName
from aretz_texture.core.score import Score
from aretz_texture.core.texture import PlaneRole, TexturalAnalysis
from aretz_texture.voicing.planes import voice_from_planes
from aretz_texture.voicing.roles import refused_phrases, voice_reduction

LEVEL = GranularityLevel.HARMONIC_RHYTHM
CANDIDATE_ROLES = {PlaneRole.INNER_LINE, PlaneRole.HARMONIC_FILLER, PlaneRole.DOUBLING}
INNER = (VoiceName.ALTO, VoiceName.TENOR)
OCTAVE = 12

type Voiced = tuple[TexturalAnalysis, tuple[tuple[HarmonicEvent, VoicedChord], ...]]


@st.composite
def sung_ensembles(draw: DrawFn) -> list[tuple[str, Notes]]:
    """Return the named ensembles with a choir that never rests, so that 004a voices them."""
    parts = draw(named_ensembles())
    pitches = st.sampled_from(["C", "D", "E", "F", "G", "A", "B"])
    octaves = {"Soprano": 5, "Alto": 4, "Tenor": 3, "Bass": 2}
    return [
        (
            name,
            [(pitch or f"{draw(pitches)}{octaves[name]}", value) for pitch, value in notes]
            if name in octaves
            else notes,
        )
        for name, notes in parts
    ]


def voiced(score: Score) -> Voiced:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())
    assume(not refused_phrases(texture))
    events = analysis.cut(LEVEL)
    assume(events)
    chords = voice_reduction(analysis, texture, LEVEL).chords
    return texture, tuple(zip(events, chords, strict=True))


def height(chord: VoicedChord, voice: VoiceName) -> int | None:
    pitch = chord.pitch_of(voice)
    return None if pitch is None else pitch.sounding_semitones()


@EXAMPLES
@given(sung_ensembles())
def test_the_outer_voices_are_the_notes_of_the_melody_and_bass_planes(
    parts: list[tuple[str, Notes]],
) -> None:
    texture, chords = voiced(score_from(parts))
    (phrase,) = texture.phrases
    assume(len(phrase.roles.planes) > len(VoiceName))
    plane_of = {plane.role: plane.plane_number for plane in phrase.roles.planes}

    for event, chord in chords:
        notes = {note.plane_number: note.pitch for note in event.windows[0].plane_notes}
        assert chord.soprano == notes.get(plane_of[PlaneRole.MELODY])
        assert chord.bass == notes.get(plane_of[PlaneRole.BASS])


@EXAMPLES
@given(sung_ensembles())
def test_inner_voices_come_from_candidate_planes_and_only_instruments_move(
    parts: list[tuple[str, Notes]],
) -> None:
    texture, chords = voiced(score_from(parts))
    (phrase,) = texture.phrases
    assume(len(phrase.roles.planes) > len(VoiceName))

    for event, chord in chords:
        notes = event.windows[0].plane_notes
        inner = [source for source in chord.sources if source.voice in INNER]
        planes = [
            next(note.plane_number for note in notes if note.stream == source.stream)
            for source in inner
        ]
        assert len(set(planes)) == len(planes)
        for source, number in zip(inner, planes, strict=True):
            role = phrase.roles.planes[number - 1].role
            assert role in CANDIDATE_ROLES
            if source.octave_shift:
                moved = height(chord, source.voice)
                floor, ceiling = height(chord, VoiceName.BASS), height(chord, VoiceName.SOPRANO)
                assert role is not PlaneRole.INNER_LINE
                assert moved is not None
                assert floor is None or floor <= moved
                assert ceiling is None or moved <= ceiling


def covered(event: HarmonicEvent, sung: set[str]) -> tuple[bool, ...]:
    reading = event.reading
    if not isinstance(reading, ChordIdentity):
        return ()
    names = (PitchName(step=p.step, alter=p.alter) for p in event.windows[0].chord_tones)
    held = {reading.member(name): name.text() for name in names}
    order = (ChordMember.ROOT, ChordMember.THIRD, ChordMember.SEVENTH, ChordMember.FIFTH)
    return tuple(held.get(member) in sung for member in order)


def name_of(pitch: SpelledPitch) -> str:
    return PitchName(step=pitch.step, alter=pitch.alter).text()


@EXAMPLES
@given(sung_ensembles())
def test_no_other_pair_of_candidates_covers_more_of_the_chord(
    parts: list[tuple[str, Notes]],
) -> None:
    texture, chords = voiced(score_from(parts))
    (phrase,) = texture.phrases
    assume(len(phrase.roles.planes) > len(VoiceName))

    for event, chord in chords:
        floor, ceiling = height(chord, VoiceName.BASS), height(chord, VoiceName.SOPRANO)
        candidates: list[str] = []
        for note in event.windows[0].plane_notes:
            role = phrase.roles.planes[note.plane_number - 1].role
            if role not in CANDIDATE_ROLES:
                continue
            low = note.pitch.sounding_semitones()
            fits = any(
                (floor is None or floor <= low + shift * OCTAVE)
                and (ceiling is None or low + shift * OCTAVE <= ceiling)
                for shift in range(-9, 10)
            )
            if role is PlaneRole.INNER_LINE or fits:
                candidates.append(name_of(note.pitch))
        outer = {name_of(pitch) for pitch in (chord.soprano, chord.bass) if pitch is not None}
        sung = {name_of(p) for voice in VoiceName if (p := chord.pitch_of(voice)) is not None}
        best = max(
            covered(event, outer | set(pair))
            for pair in combinations(candidates, min(2, len(candidates)))
        )

        assert covered(event, sung) == best


def pitches(score: Score) -> list[tuple[object, ...]]:
    _, chords = voiced(score)
    return [tuple(chord.pitch_of(voice) for voice in VoiceName) for _, chord in chords]


@EXAMPLES
@given(sung_ensembles(), st.randoms(use_true_random=False))
def test_the_order_of_parts_with_distinct_names_changes_no_voicing(
    parts: list[tuple[str, Notes]], random: Random
) -> None:
    shuffled = list(parts)
    random.shuffle(shuffled)

    assert pitches(score_from(shuffled)) == pitches(score_from(parts))


def moved(
    parts: list[tuple[str, Notes]], transposition: tuple[int, int]
) -> list[tuple[str, Notes]]:
    return [
        (
            name,
            [(pitch and transposed(pitch, transposition), value) for pitch, value in notes],
        )
        for name, notes in parts
    ]


@EXAMPLES
@given(sung_ensembles(), st.sampled_from(TRANSPOSITIONS))
def test_transposing_an_ensemble_transposes_the_voices_and_keeps_their_sources(
    parts: list[tuple[str, Notes]], transposition: tuple[int, int]
) -> None:
    def described(
        score: Score, transposition: tuple[int, int]
    ) -> list[tuple[str | None, str | None, int]]:
        _, chords = voiced(score)
        return [
            (
                transposed(pitch_text(pitch), transposition),
                source.stream.part_name,
                source.octave_shift,
            )
            for _, chord in chords
            for source in chord.sources
            if (pitch := chord.pitch_of(source.voice)) is not None
        ]

    plain = score_from(parts)
    higher = score_from(moved(parts, transposition))

    assert described(higher, (0, 0)) == described(plain, transposition)


@EXAMPLES
@given(sung_ensembles(), st.sampled_from([GranularityLevel.SURFACE, LEVEL]))
def test_four_planes_are_voiced_as_from_their_planes(
    parts: list[tuple[str, Notes]], level: GranularityLevel
) -> None:
    score = score_from(parts[: len(VoiceName)])
    texture = analyze_texture(score, TexturalAnalysisSettings())
    assume(all(len(phrase.roles.planes) == len(VoiceName) for phrase in texture.phrases))
    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())
    events = analysis.cut(level)

    reduction = voice_reduction(analysis, texture, level)

    plain = tuple(
        chord.model_copy(update={"sources": (), "source_lowest": None, "omitted": ()})
        for chord in reduction.chords
    )
    assert plain == voice_from_planes(events).chords
    assert [[source.stream for source in chord.sources] for chord in reduction.chords] == [
        [note.stream for note in event.windows[0].plane_notes] for event in events
    ]
