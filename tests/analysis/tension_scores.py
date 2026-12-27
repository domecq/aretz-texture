"""Small scores for the tests of the dissonance rules of spec 005, in 4/4, judged at beat 2.1.

Onset 4 is the tactus onset at which every dissonance of these scores sounds.
"""

from fractions import Fraction

from tests.analysis.harmony_scores import EIGHTH, pitch_text
from tests.core_builders import event, part_of, score_of

from aretz_texture.analysis.attacks import stream_references
from aretz_texture.analysis.non_chord_tones import classify_dissonances
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.core.harmony import DissonanceClassification, SoundingNote
from aretz_texture.core.notation import NoteEvent, TieType
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TimeSpan

BEAT = Fraction(4)
RESOLVED = BEAT + EIGHTH


def notes_of(score: Score) -> tuple[SoundingNote, ...]:
    whole = TimeSpan(onset=Fraction(0), end=score.end())
    return tuple(
        note for stream in stream_references(score) for note in sounding_notes(score, stream, whole)
    )


def classification(
    score: Score,
    settings: NonChordToneSettings | None = None,
    tension_streams: frozenset[tuple[int, int]] | None = None,
    percussion_streams: frozenset[tuple[int, int]] = frozenset(),
) -> DissonanceClassification:
    return classify_dissonances(
        score,
        notes_of(score),
        settings or NonChordToneSettings(),
        tension_streams=tension_streams,
        percussion_streams=percussion_streams,
    )


def tones_of(result: DissonanceClassification) -> list[tuple[str, str, Fraction]]:
    return [
        (pitch_text(tone.note.pitch), tone.kind, tone.from_onset) for tone in result.non_chord_tones
    ]


def colors_of(result: DissonanceClassification) -> list[tuple[str, str, Fraction]]:
    return [(pitch_text(tone.note.pitch), tone.rule, tone.onset) for tone in result.color_tones]


def tied(pitch: str, onset: int, until: Fraction) -> list[NoteEvent]:
    """Return a pitch attacked at an onset and tied over beat 2.1 (onset 4) until a moment."""
    return [
        event(onset, BEAT - onset, pitch, tie=TieType.START),
        event(BEAT, until - BEAT, pitch, tie=TieType.STOP),
    ]


def held(*pitches: str) -> list[list[NoteEvent]]:
    """Return one voice per pitch, each holding it for two bars."""
    return [[event(0, 8, pitch)] for pitch in pitches]


def voices(*events: list[NoteEvent]) -> Score:
    return score_of(*(part_of(voice) for voice in events))


def g_chord_with(upper: list[NoteEvent]) -> Score:
    """Return a voice over a held D4, B3 and G2."""
    return voices(upper, *held("D4", "B3", "G2"))


def cadential_four_three(*, prepared: bool) -> Score:
    """Return a G resolving to F# over D: held from G/D, or attacked on the beat."""
    upper = tied("G4", 3, RESOLVED) if prepared else [event(BEAT, EIGHTH, "G4")]
    return voices(
        [*upper, event(RESOLVED, 8 - RESOLVED, "F#4")],
        [event(0, 8, "D5")],
        [event(0, 4, "B3"), event(4, 4, "A3")],
        [event(0, 8, "D3")],
    )


def falling_c(
    until: Fraction,
    bass: tuple[str, str],
    *upper: tuple[str, str],
    bass_moves_at: Fraction = BEAT + 1,
) -> Score:
    """Return a C tied over beat 2.1 falling to B, over voices that change at onset 4.

    Each pair names the pitch of a voice before and after onset 4; the bass pair also has the
    pitch it moves to at `bass_moves_at`.
    """
    before, after = bass
    bass_voice = [event(0, 4, before), event(4, 8 - 4, after)]
    if bass_moves_at < 8:
        bass_voice = [
            event(0, 4, before),
            event(4, bass_moves_at - 4, after),
            event(bass_moves_at, 8 - bass_moves_at, "G2" if after == "D3" else "E3"),
        ]
    return voices(
        [*tied("C4", 3, until), event(until, 8 - until, "B3")],
        *([event(0, 4, first), event(4, 4, then)] for first, then in upper),
        bass_voice,
    )
