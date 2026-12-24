"""Harmonic analysis: level 1 events per window, level 2 events and the key of each phrase."""

from aretz_texture.analysis.cadences import cadential_keys
from aretz_texture.analysis.chords import identify_chord
from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.keys import phrase_key
from aretz_texture.analysis.settings import (
    HarmonicAnalysisSettings,
    KeySettings,
    NonChordToneSettings,
)
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.core.harmony import (
    ChordIdentity,
    GranularityLevel,
    HarmonicAnalysis,
    HarmonicEvent,
    HarmonicWindow,
    PhraseHarmony,
    SoundingNote,
)
from aretz_texture.core.score import KeySignatureChange, Score
from aretz_texture.core.texture import PhraseTexture, TexturalAnalysis, TimeSpan


def analyze_surface_harmony(
    score: Score, texture: TexturalAnalysis, settings: NonChordToneSettings
) -> tuple[HarmonicEvent, ...]:
    """Segment the harmony of a score and read each window as a chord: the level 1 events.

    Args:
        score: The score the texture analyzes.
        texture: Its textural analysis; the phrases and planes are read from it.
        settings: The thresholds of the non chord tone rules.

    Returns:
        One surface event per harmonic window, in order, each with its window as the only one
        it covers and no children. A window outside the vocabulary becomes an unidentified
        sonority, not an error.
    """
    return tuple(_surface_event(window) for window in segment_harmony(score, texture, settings))


def analyze_harmony(
    score: Score, texture: TexturalAnalysis, settings: HarmonicAnalysisSettings
) -> HarmonicAnalysis:
    """Analyze the harmony of a score: per phrase its key and its level 2 events.

    Args:
        score: The score the texture analyzes.
        texture: Its textural analysis; the phrases and planes are read from it.
        settings: The thresholds of the non chord tone rules, the key profiles and how the
            cadence limits the key.

    Returns:
        One `PhraseHarmony` per phrase; `cut` gives the events of level 1 or 2.
    """
    surface_events = analyze_surface_harmony(score, texture, settings.non_chord_tones)
    last_phrase_number = texture.phrases[-1].phrase.number
    return HarmonicAnalysis(
        phrases=tuple(
            _phrase_harmony(
                score,
                phrase_texture,
                tuple(
                    event
                    for event in surface_events
                    if event.windows[0].phrase_number == phrase_texture.phrase.number
                ),
                closes_piece=phrase_texture.phrase.number == last_phrase_number,
                settings=settings.keys,
            )
            for phrase_texture in texture.phrases
        )
    )


def _phrase_harmony(
    score: Score,
    phrase_texture: PhraseTexture,
    events: tuple[HarmonicEvent, ...],
    *,
    closes_piece: bool,
    settings: KeySettings,
) -> PhraseHarmony:
    notes = _phrase_notes(score, phrase_texture)
    signature = _reference_key_signature(score, phrase_texture)
    candidates = cadential_keys(events, notes, signature, closes_piece, settings)
    return PhraseHarmony(
        phrase=phrase_texture.phrase,
        key=phrase_key(notes, signature, settings, candidates=candidates),
        events=merge_harmonic_rhythm(events),
    )


def merge_harmonic_rhythm(events: tuple[HarmonicEvent, ...]) -> tuple[HarmonicEvent, ...]:
    """Merge consecutive level 1 events into level 2 events: one per change of chord.

    Two consecutive events of one phrase merge when both are identified with the same root
    and the same quality, whatever the inversion, so I and I6 merge and V and V7 do not;
    unidentified sonorities never merge. The merged event takes the reading of the first
    (spec 003, section 3.7, decided by Nico on November 26, 2026). Every level 2 event keeps
    its level 1 events as children, a lone one included.

    Args:
        events: Level 1 events in order.

    Returns:
        The level 2 events, in order.
    """
    groups: list[list[HarmonicEvent]] = []
    for event in events:
        if groups and _continues(groups[-1][-1], event):
            groups[-1].append(event)
        else:
            groups.append([event])
    return tuple(_harmonic_rhythm_event(tuple(group)) for group in groups)


def _continues(previous: HarmonicEvent, following: HarmonicEvent) -> bool:
    if previous.windows[0].phrase_number != following.windows[0].phrase_number:
        return False
    first, second = previous.reading, following.reading
    return (
        isinstance(first, ChordIdentity)
        and isinstance(second, ChordIdentity)
        and first.root == second.root
        and first.quality == second.quality
    )


def _harmonic_rhythm_event(children: tuple[HarmonicEvent, ...]) -> HarmonicEvent:
    return HarmonicEvent(
        level=GranularityLevel.HARMONIC_RHYTHM,
        span=TimeSpan(onset=children[0].span.onset, end=children[-1].span.end),
        reading=children[0].reading,
        windows=tuple(window for child in children for window in child.windows),
        children=children,
    )


def _phrase_notes(score: Score, phrase_texture: PhraseTexture) -> tuple[SoundingNote, ...]:
    return tuple(
        note
        for plane in phrase_texture.configuration.leaves()
        for stream in plane.streams
        for note in sounding_notes(score, stream, phrase_texture.phrase.span)
    )


def _reference_key_signature(score: Score, phrase_texture: PhraseTexture) -> KeySignatureChange:
    """Return the key signature in effect at the phrase onset in the part of the lowest plane."""
    lowest_plane = phrase_texture.configuration.leaves()[-1]
    part = score.parts[lowest_plane.streams[0].part_number - 1]
    onset = phrase_texture.phrase.span.onset
    return [change for change in part.key_signatures if change.onset <= onset][-1]


def _surface_event(window: HarmonicWindow) -> HarmonicEvent:
    return HarmonicEvent(
        level=GranularityLevel.SURFACE,
        span=window.span,
        reading=identify_chord(window),
        windows=(window,),
        children=(),
    )
