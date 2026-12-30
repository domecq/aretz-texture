"""Voicing of four plane textures: each plane gives one voice of the chorale."""

from aretz_texture.core.errors import UnsupportedTextureError
from aretz_texture.core.harmony import HarmonicEvent, PlaneNote, PlaneTension
from aretz_texture.core.reduction import Reduction, VoicedChord, VoicedTension, VoiceName

# One voice per plane: soprano, alto, tenor and bass (spec 003, section 3.7).
VOICE_COUNT = len(VoiceName)


def voice_from_planes(events: tuple[HarmonicEvent, ...]) -> Reduction:
    """Voice each event with the plane notes of the first window it covers, a level 2 event too.

    The soprano, alto, tenor and bass take the plane notes of planes 1 to 4, so the voices
    keep the lines of the source and the bass voice keeps the bass plane even where another
    voice crosses below it (spec 003, open question 3). A plane without a plane note rests.
    A voice also takes the tensions of its plane, from every window of the event, that belong
    to the stream of its plane note (spec 005, section 3.7).

    Args:
        events: Harmonic events in order, from phrases with exactly four planes.

    Returns:
        One voiced chord per event, with the span and fermata of the event.

    Raises:
        UnsupportedTextureError: Some phrase does not have exactly four planes; the error
            names the first one.
        ValueError: No event has a note in the lowest plane, which includes no events.
    """
    _require_four_planes(events)
    chords = tuple(_voice_event(event) for event in events)
    return Reduction(chords=chords, lowest_plane_part_number=_lowest_plane_part_number(events))


def _require_four_planes(events: tuple[HarmonicEvent, ...]) -> None:
    for event in events:
        window = event.windows[0]
        if window.plane_count != VOICE_COUNT:
            message = (
                f"phrase {window.phrase_number} has {window.plane_count} planes; this version "
                f"voices only phrases of exactly {VOICE_COUNT} planes"
            )
            raise UnsupportedTextureError(message, window.phrase_number, window.plane_count)


def _voice_event(event: HarmonicEvent) -> VoicedChord:
    # Planes 1 to 4 are the soprano to the bass.
    voices = {plane_note.plane_number: plane_note for plane_note in event.windows[0].plane_notes}
    by_voice = {voice: voices.get(number) for number, voice in enumerate(VoiceName, start=1)}
    pitches = {voice: note.pitch for voice, note in by_voice.items() if note is not None}
    return VoicedChord(
        span=event.span,
        soprano=pitches.get(VoiceName.SOPRANO),
        alto=pitches.get(VoiceName.ALTO),
        tenor=pitches.get(VoiceName.TENOR),
        bass=pitches.get(VoiceName.BASS),
        # A fermata closes a phrase, so in a merged event it is on the last window.
        fermata=event.windows[-1].fermata,
        tensions=tuple(
            tension
            for voice, note in by_voice.items()
            if note is not None
            for tension in voiced_tensions(voice, note, event)
        ),
    )


def voiced_tensions(
    voice: VoiceName, plane_note: PlaneNote, event: HarmonicEvent
) -> list[VoicedTension]:
    """Return the tensions a voice sings in an event: those of the stream of its plane note.

    A fused plane sounds several streams and the voice sings one of them (spec 005,
    section 3.7).

    Args:
        voice: The voice that takes the plane note.
        plane_note: The plane note of the event's first window.
        event: The event, whose windows hold the tensions.

    Returns:
        The tensions as voiced at their source pitch, in window order.
    """
    return [
        _voiced(voice, tension, event)
        for window in event.windows
        for tension in window.tensions
        if tension.plane_number == plane_note.plane_number
        and tension.tone.note.stream == plane_note.stream
    ]


def _voiced(voice: VoiceName, tension: PlaneTension, event: HarmonicEvent) -> VoicedTension:
    tone = tension.tone
    assert tone.resolution is not None  # every tension has one, by the model
    return VoicedTension(
        voice=voice,
        pitch=tone.note.pitch,
        onset=tone.from_onset,
        resolution=tone.resolution,
        resolution_onset=min(tone.note.end, event.span.end),
        tied_into=tone.note.onset < tone.from_onset,
    )


def _lowest_plane_part_number(events: tuple[HarmonicEvent, ...]) -> int:
    for event in events:
        for plane_note in event.windows[0].plane_notes:
            if plane_note.plane_number == VOICE_COUNT:
                return plane_note.stream.part_number
    message = "a reduction needs events with a note in the lowest plane"
    raise ValueError(message)
