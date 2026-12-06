# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
# See ADR 0003: music21 is untyped; this module is the boundary.
"""Conversion of a music21 score into the core model.

The conversion is lossless for notes: every part, every notated voice and every
pitch of a divided event is kept. What the core model cannot represent raises
`UnsupportedScoreError` instead of being dropped.
"""

from collections.abc import Iterable
from fractions import Fraction

from music21 import chord, duration, expressions, harmony, key, meter, note, stream
from pydantic import ValidationError

from aretz_texture.core.errors import UnsupportedScoreError
from aretz_texture.core.notation import (
    EventPitch,
    GraceNote,
    NotatedVoice,
    NoteEvent,
    RestFermata,
    SpelledPitch,
    TieType,
)
from aretz_texture.core.score import (
    UNTITLED,
    Bar,
    IngestedScore,
    KeySignatureChange,
    Part,
    Score,
    TimeSignatureChange,
)
from aretz_texture.ingest.titles import is_file_name

# Ties that music21 reads and the core model cannot represent.
_UNSUPPORTED_TIE_TYPES = frozenset({"let-ring", "continue-let-ring"})


def convert_score(source: stream.Score, fallback_title: str = UNTITLED) -> IngestedScore:
    """Convert a music21 score into the core model.

    Args:
        source: A music21 score, as read from MusicXML.
        fallback_title: The title when the metadata of the source holds no real title.

    Returns:
        The core score with every part of the source, its title and composer, and whether
        the source had lyrics.

    Raises:
        UnsupportedScoreError: The source parses but the core model cannot represent it.
    """
    try:
        score = _convert_parts(list(source.parts))
    except ValidationError as error:
        message = f"the score breaks a structural rule of the core model: {error}"
        raise UnsupportedScoreError(message) from error
    return IngestedScore(
        score=score,
        has_lyrics=_has_lyrics(source),
        title=_metadata_title(source) or fallback_title,
        composer=_metadata_composer(source),
    )


def _metadata_title(source: stream.Score) -> str | None:
    if source.metadata is None:
        return None
    # Corpus chorales carry their file name as movement name, which is not a title.
    candidates = (source.metadata.title, source.metadata.movementName)
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip() and not is_file_name(candidate):
            return candidate.strip()
    return None


def _metadata_composer(source: stream.Score) -> str | None:
    if source.metadata is None:
        return None
    composer = source.metadata.composer
    return composer.strip() if isinstance(composer, str) and composer.strip() else None


def _convert_parts(parts: list[stream.Part]) -> Score:
    if not parts:
        message = "the score has no parts"
        raise UnsupportedScoreError(message)
    bars = read_bars(parts[0])
    time_signatures = read_time_signatures(parts[0], bars)
    for part_number, part in enumerate(parts[1:], start=2):
        require_same_bars(bars, read_bars(part), part_number)
        require_same_time_signatures(time_signatures, part, bars, part_number)
    return Score(
        bars=bars,
        time_signatures=time_signatures,
        parts=tuple(_convert_part(part) for part in parts),
    )


def to_fraction(value: float | Fraction) -> Fraction:
    """Return a music21 offset or length as an exact fraction."""
    # music21 gives floats only when they are binary exact (music21.common.opFrac).
    return Fraction(value)


def _clean_name(name: str | None) -> str | None:
    if name is None:
        return None
    trimmed = name.strip()
    return trimmed or None


def read_bars(part: stream.Part) -> tuple[Bar, ...]:
    """Read the bars of a part, with their numbers, onsets and actual durations."""
    measures = list(part.getElementsByClass(stream.Measure))
    if not measures:
        message = "a part has no measures"
        raise UnsupportedScoreError(message)
    onsets = [to_fraction(measure.offset) for measure in measures]
    ends = [*onsets[1:], onsets[-1] + to_fraction(measures[-1].highestTime)]
    return tuple(
        Bar(number=measure.number, onset=onset, duration=end - onset)
        for measure, onset, end in zip(measures, onsets, ends, strict=True)
    )


def require_same_bars(expected: tuple[Bar, ...], found: tuple[Bar, ...], part_number: int) -> None:
    """Raise `UnsupportedScoreError` when the bars of a part differ from those of part 1."""
    if expected != found:
        message = f"the bars of part {part_number} do not line up with the bars of part 1"
        raise UnsupportedScoreError(message)


def read_time_signatures(
    part: stream.Part, bars: tuple[Bar, ...]
) -> tuple[TimeSignatureChange, ...]:
    """Read the time signature changes of a part, which must fall on bar lines."""
    changes = tuple(
        TimeSignatureChange(
            onset=to_fraction(signature.getOffsetInHierarchy(part)),
            numerator=signature.numerator,
            denominator=signature.denominator,
        )
        for signature in part.recurse().getElementsByClass(meter.TimeSignature)
    )
    if not changes or changes[0].onset != 0:
        message = "the score has no time signature at onset 0"
        raise UnsupportedScoreError(message)
    bar_onsets = {bar.onset for bar in bars}
    for change in changes:
        if change.onset not in bar_onsets:
            message = f"a time signature change at onset {change.onset} does not fall on a bar line"
            raise UnsupportedScoreError(message)
    return changes


def require_same_time_signatures(
    expected: tuple[TimeSignatureChange, ...],
    part: stream.Part,
    bars: tuple[Bar, ...],
    part_number: int,
) -> None:
    """Raise `UnsupportedScoreError` when a part has other time signatures than part 1."""
    if read_time_signatures(part, bars) != expected:
        message = f"the time signatures of part {part_number} differ from those of part 1"
        raise UnsupportedScoreError(message)


def _convert_part(part: stream.Part) -> Part:
    instrument = part.getInstrument(returnDefault=False)
    if instrument is not None and instrument.transposition is not None:
        message = f"part {part.partName!r} has a transposing instrument, which is not supported"
        raise UnsupportedScoreError(message)
    return Part(
        name=_clean_name(part.partName),
        instrument_name=_clean_name(instrument.instrumentName) if instrument else None,
        key_signatures=read_key_signatures(part),
        voices=_read_notated_voices(part),
    )


def read_key_signatures(part: stream.Part) -> tuple[KeySignatureChange, ...]:
    """Read the key signature changes of a part, with consecutive duplicates collapsed."""
    changes = [
        KeySignatureChange(
            onset=to_fraction(signature.getOffsetInHierarchy(part)), sharps=signature.sharps
        )
        for signature in part.recurse().getElementsByClass(key.KeySignature)
    ]
    if not changes or changes[0].onset != 0:
        changes.insert(0, KeySignatureChange(onset=Fraction(0), sharps=0))
    return tuple(
        change
        for index, change in enumerate(changes)
        if index == 0 or change.sharps != changes[index - 1].sharps
    )


def _read_notated_voices(part: stream.Part) -> tuple[NotatedVoice, ...]:
    bars_by_voice: dict[int, list[NotatedVoice]] = {}
    for measure in part.getElementsByClass(stream.Measure):
        for voice_number, container in _voice_containers(measure):
            voice_bar = read_voice_bar(container, to_fraction(measure.offset))
            if voice_bar.has_content():
                bars_by_voice.setdefault(voice_number, []).append(voice_bar)
    voice_count = max(bars_by_voice, default=1)
    return tuple(
        join_voice_bars(bars_by_voice.get(voice_number, ()))
        for voice_number in range(1, voice_count + 1)
    )


def _voice_containers(
    measure: stream.Measure,
) -> list[tuple[int, stream.Measure | stream.Voice]]:
    if not measure.hasVoices():
        return [(1, measure)]
    for element in _timed_elements(measure):
        if not isinstance(element, note.Rest):
            message = f"bar {measure.number} has a note outside its voices"
            raise UnsupportedScoreError(message)
        # A rest outside the voices cannot be given to a notated voice.
        if _has_fermata(element.expressions):
            message = f"bar {measure.number} has a fermata on a rest outside its voices"
            raise UnsupportedScoreError(message)
    return list(enumerate(measure.voices, start=1))


def _timed_elements(container: stream.Measure | stream.Voice) -> list[note.GeneralNote]:
    # A chord symbol is a music21 chord, but it names a harmony and sounds nothing.
    return [
        element for element in container.notesAndRests if not isinstance(element, harmony.Harmony)
    ]


def read_voice_bar(
    container: stream.Measure | stream.Voice, measure_onset: Fraction
) -> NotatedVoice:
    """Read what one measure or voice holds: events, grace notes and fermatas on rests."""
    # A voice sits at offset 0 of its measure in practice; adding it keeps the onset exact anyway.
    is_voice = isinstance(container, stream.Voice)
    container_onset = measure_onset + (to_fraction(container.offset) if is_voice else 0)
    events: list[NoteEvent] = []
    grace_notes: list[GraceNote] = []
    rest_fermatas: list[RestFermata] = []
    timed_onsets: set[Fraction] = set()
    for element in _timed_elements(container):
        onset = container_onset + to_fraction(element.offset)
        if isinstance(element, note.Rest):
            timed_onsets.add(onset)
            if _has_fermata(element.expressions):
                length = to_fraction(element.quarterLength)
                rest_fermatas.append(RestFermata(onset=onset, duration=length))
        elif isinstance(element.duration, duration.GraceDuration):
            grace_notes.append(_convert_grace_note(element, element.duration, onset))
        else:
            timed_onsets.add(onset)
            events.append(_convert_element(element, onset))
    for grace_note in grace_notes:
        if grace_note.onset not in timed_onsets:
            message = f"a grace note at onset {grace_note.onset} has nothing after it in its bar"
            raise UnsupportedScoreError(message)
    return NotatedVoice(
        events=tuple(events),
        grace_notes=tuple(grace_notes),
        rest_fermatas=tuple(rest_fermatas),
    )


def join_voice_bars(voice_bars: Iterable[NotatedVoice]) -> NotatedVoice:
    """Join what the bars of one notated voice hold, in the order of the bars."""
    bars = list(voice_bars)
    return NotatedVoice(
        events=tuple(event for bar in bars for event in bar.events),
        grace_notes=tuple(grace_note for bar in bars for grace_note in bar.grace_notes),
        rest_fermatas=tuple(rest for bar in bars for rest in bar.rest_fermatas),
    )


def _sounding_notes(element: note.GeneralNote) -> list[note.Note]:
    if isinstance(element, note.Unpitched):
        message = "unpitched notes are not supported"
        raise UnsupportedScoreError(message)
    if isinstance(element, chord.Chord):
        return list(element.notes)
    if isinstance(element, note.Note):
        return [element]
    message = f"unsupported element {type(element).__name__}"
    raise UnsupportedScoreError(message)


def _convert_element(element: note.GeneralNote, onset: Fraction) -> NoteEvent:
    sounding_notes = _sounding_notes(element)
    expressions_of_element = list(element.expressions)
    if isinstance(element, chord.Chord):
        expressions_of_element += [e for sounding in sounding_notes for e in sounding.expressions]
    return NoteEvent(
        onset=onset,
        duration=to_fraction(element.duration.quarterLength),
        pitches=_read_pitches(sounding_notes),
        fermata=_has_fermata(expressions_of_element),
    )


def _convert_grace_note(
    element: note.GeneralNote, grace_duration: duration.GraceDuration, onset: Fraction
) -> GraceNote:
    sounding_notes = _sounding_notes(element)
    if grace_duration.tuplets:
        message = "a grace note with a tuplet is not supported"
        raise UnsupportedScoreError(message)
    symbol = duration.Duration(type=grace_duration.type, dots=grace_duration.dots)
    return GraceNote(
        onset=onset,
        pitches=_read_pitches(sounding_notes),
        notated_value=to_fraction(symbol.quarterLength),
        slash=bool(grace_duration.slash),
    )


def _read_pitches(sounding_notes: list[note.Note]) -> tuple[EventPitch, ...]:
    pitches = sorted(
        (_convert_pitch(sounding) for sounding in sounding_notes),
        key=lambda event_pitch: event_pitch.pitch.highest_first_key(),
    )
    return tuple(pitches)


def _has_fermata(expression_list: Iterable[expressions.Expression]) -> bool:
    return any(isinstance(expression, expressions.Fermata) for expression in expression_list)


def _convert_pitch(sounding: note.Note) -> EventPitch:
    pitch = sounding.pitch
    alter = pitch.accidental.alter if pitch.accidental is not None else 0
    if alter != int(alter):
        message = f"microtonal accidental with alter {alter} is not supported"
        raise UnsupportedScoreError(message)
    spelled = SpelledPitch(step=pitch.step, alter=int(alter), octave=pitch.implicitOctave)
    return EventPitch(pitch=spelled, tie=_convert_tie(sounding))


def _convert_tie(sounding: note.Note) -> TieType | None:
    if sounding.tie is None:
        return None
    tie_type = sounding.tie.type
    if tie_type in _UNSUPPORTED_TIE_TYPES:
        message = f"tie of type {tie_type!r} is not supported"
        raise UnsupportedScoreError(message)
    try:
        return TieType(tie_type)
    except ValueError as error:
        message = f"tie of unknown type {tie_type!r}"
        raise UnsupportedScoreError(message) from error


def _has_lyrics(source: stream.Score) -> bool:
    for element in source.recurse().notes:
        sounding_notes = element.notes if isinstance(element, chord.Chord) else []
        if element.lyrics or any(sounding.lyrics for sounding in sounding_notes):
            return True
    return False


__all__ = [
    "convert_score",
    "join_voice_bars",
    "read_bars",
    "read_key_signatures",
    "read_time_signatures",
    "read_voice_bar",
    "require_same_bars",
    "require_same_time_signatures",
    "to_fraction",
]
