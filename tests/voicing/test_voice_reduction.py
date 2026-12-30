"""Spec 004, section 4.6: voicing by roles, on synthetic scores."""

import pytest
from tests.analysis.ensemble_scores import ensemble, held
from tests.analysis.harmony_scores import line, pitch_text

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import UnsupportedTextureError, VoicingRefusal
from aretz_texture.core.harmony import GranularityLevel
from aretz_texture.core.notation import NoteEvent
from aretz_texture.core.reduction import Reduction, VoicedChord, VoiceName
from aretz_texture.core.score import Score
from aretz_texture.voicing.planes import voice_from_planes
from aretz_texture.voicing.roles import voice_reduction

LEVEL = GranularityLevel.HARMONIC_RHYTHM


def reduction_of(score: Score, level: GranularityLevel = LEVEL) -> Reduction:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())
    return voice_reduction(analysis, texture, level)


def first_chord(score: Score) -> VoicedChord:
    return reduction_of(score).chords[0]


def voices_of(chord: VoicedChord) -> list[str]:
    """Return the four voices, soprano first, "rest" for a resting one."""
    return [
        "rest" if (pitch := chord.pitch_of(voice)) is None else pitch_text(pitch)
        for voice in VoiceName
    ]


def sources_of(chord: VoicedChord) -> dict[VoiceName, tuple[str | None, int]]:
    return {
        source.voice: (source.stream.part_name, source.octave_shift) for source in chord.sources
    }


def repeated(pitch: str, value: int) -> list[NoteEvent]:
    """Return a pitch attacked every `value` quarters over two bars.

    Voices a different number of times attacked are never fused, so the octave of a voice
    can sit in another plane.
    """
    return line(*((pitch, value),) * (8 // value))


def choir(
    *instruments: tuple[str, str], soprano: str = "D5", alto: str = "F#4", tenor: str = "A3"
) -> Score:
    """Return a choir holding a D seventh chord over a bass, as BWV 251 bar 1 beat 2."""
    return ensemble(
        ("Soprano", held(soprano)),
        ("Alto", held(alto)),
        ("Tenor", held(tenor)),
        ("Bass", repeated("D3", 1)),
        # Two pitch classes, so that no instrument is a pedal.
        *((name, line((pitch, 2), (pitch, 2), ("E5", 4))) for name, pitch in instruments),
    )


def test_a_four_plane_phrase_is_voiced_as_from_the_planes() -> None:
    score = ensemble(
        ("Violin", held("G5")), ("Oboe", held("E5")), ("Viola", held("C4")), ("Cello", held("A2"))
    )
    texture = analyze_texture(score, TexturalAnalysisSettings())
    analysis = analyze_harmony(score, texture, HarmonicAnalysisSettings())

    (chord,) = voice_reduction(analysis, texture, LEVEL).chords

    (expected,) = voice_from_planes(analysis.cut(LEVEL)).chords
    assert chord.model_copy(update={"sources": (), "omitted": ()}) == expected
    assert [(s.voice, s.stream.part_name) for s in chord.sources] == list(
        zip(VoiceName, ["Violin", "Oboe", "Viola", "Cello"], strict=True)
    )


def test_the_pair_that_covers_the_seventh_is_chosen_and_the_fifth_omitted() -> None:
    chord = first_chord(choir(("Cornetto", "C5")))

    assert voices_of(chord) == ["D5", "C5", "F#4", "D3"]
    assert [name.text() for name in chord.omitted] == ["A"]
    assert sources_of(chord)[VoiceName.ALTO] == ("Cornetto", 0)


def test_with_equal_coverage_the_vocal_inner_lines_win() -> None:
    chord = first_chord(choir(("Cornetto", "A4")))

    assert voices_of(chord) == ["D5", "F#4", "A3", "D3"]


def test_an_instrument_above_the_soprano_is_moved_down_by_an_octave() -> None:
    score = choir(("Violin", "F5"), soprano="B4", alto="D4", tenor="G3")

    chord = first_chord(score)

    assert voices_of(chord)[1:3] == ["F4", "G3"]
    assert sources_of(chord)[VoiceName.ALTO] == ("Violin", -1)
    assert chord.sources[1].source_pitch.octave == 5


def test_a_candidate_with_no_octave_between_bass_and_soprano_is_dropped() -> None:
    score = ensemble(
        ("Soprano", held("A4")),
        ("Violin", held("B5")),
        ("Alto", held("F4")),
        ("Bass", held("C4")),
        ("Tenor", held("D4")),
    )

    chord = first_chord(score)

    assert "B4" not in voices_of(chord)
    assert "B5" not in voices_of(chord)


def test_an_inner_line_below_the_bass_keeps_its_pitch() -> None:
    score = choir(("Violin", "C5"), alto="A4", tenor="F#2")

    chord = first_chord(score)

    assert voices_of(chord)[2] == "F#2"


def test_the_bass_records_the_lower_source_note_when_it_has_another_pitch_class() -> None:
    score = choir(("Violin", "C5"), tenor="A2")

    chord = first_chord(score)

    assert voices_of(chord)[3] == "D3"
    assert chord.source_lowest is not None
    assert pitch_text(chord.source_lowest) == "A2"


def test_the_refusal_of_the_first_refused_phrase_is_raised_with_its_reason() -> None:
    score = ensemble(
        ("Violin", held("G5")),
        ("Alto", held("E5")),
        ("Tenor", held("D4")),
        ("Oboe", held("B3")),
        ("Bass", held("C3")),
    )

    with pytest.raises(UnsupportedTextureError) as raised:
        reduction_of(score)

    assert raised.value.reason is VoicingRefusal.NO_VOCAL_MELODY
    assert raised.value.phrase_number == 1
