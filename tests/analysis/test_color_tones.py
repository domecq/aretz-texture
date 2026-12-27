"""The protections of spec 005, section 3.4: what removal rules may not take out (criterion 12)."""

import pytest
from tests.analysis.harmony_scores import EIGHTH
from tests.analysis.tension_scores import BEAT, notes_of, tones_of, voices
from tests.core_builders import event

from aretz_texture.analysis.color_tones import protect_color_tones
from aretz_texture.core.harmony import (
    DissonanceClassification,
    NonChordTone,
    NonChordToneKind,
)
from aretz_texture.core.score import Score


def protected(score: Score, kind: NonChordToneKind) -> DissonanceClassification:
    """Remove the first note of the first voice with a rule of `kind`, then run the protections."""
    note = notes_of(score)[0]
    tone = NonChordTone(
        note=note,
        kind=kind,
        from_onset=note.onset,
        resolution=note.pitch if kind is NonChordToneKind.SUSPENSION else None,
        until=note.end if kind is NonChordToneKind.SUPPORTING_ORNAMENT else None,
    )
    removed = DissonanceClassification(non_chord_tones=(tone,), color_tones=())
    return protect_color_tones(removed)


@pytest.mark.parametrize(
    "kind",
    [
        NonChordToneKind.PASSING,
        NonChordToneKind.NEIGHBOR,
        NonChordToneKind.ANTICIPATION,
        NonChordToneKind.SUPPORTING_ORNAMENT,
    ],
)
def test_a_note_under_a_fermata_is_never_a_surface_ornament(kind: NonChordToneKind) -> None:
    score = voices([event(BEAT, EIGHTH, "G4", fermata=True)], [event(BEAT, 1, "C4")])

    result = protected(score, kind)

    assert tones_of(result) == []


def test_a_suspension_under_a_fermata_stays_a_tension() -> None:
    score = voices([event(BEAT, EIGHTH, "G4", fermata=True)])

    result = protected(score, NonChordToneKind.SUSPENSION)

    assert len(result.non_chord_tones) == 1


def test_a_note_without_a_fermata_stays_removed() -> None:
    score = voices([event(BEAT, EIGHTH, "G4")])

    result = protected(score, NonChordToneKind.PASSING)

    assert len(result.non_chord_tones) == 1
