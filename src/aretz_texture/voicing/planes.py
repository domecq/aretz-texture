"""Voicing of four plane textures: each plane gives one voice of the chorale."""

from aretz_texture.core.errors import UnsupportedTextureError
from aretz_texture.core.harmony import HarmonicEvent
from aretz_texture.core.notation import SpelledPitch
from aretz_texture.core.reduction import Reduction, VoicedChord

# One voice per plane: soprano, alto, tenor and bass (spec 003, section 3.7).
VOICE_COUNT = 4


def voice_from_planes(events: tuple[HarmonicEvent, ...]) -> Reduction:
    """Voice each event with the plane notes of the first window it covers, a level 2 event too.

    The soprano, alto, tenor and bass take the plane notes of planes 1 to 4, so the voices
    keep the lines of the source and the bass voice keeps the bass plane even where another
    voice crosses below it (spec 003, open question 3). A plane without a plane note rests.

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
    window = event.windows[0]
    by_plane: dict[int, SpelledPitch] = {
        plane_note.plane_number: plane_note.pitch for plane_note in window.plane_notes
    }
    return VoicedChord(
        span=event.span,
        soprano=by_plane.get(1),
        alto=by_plane.get(2),
        tenor=by_plane.get(3),
        bass=by_plane.get(VOICE_COUNT),
        # A fermata closes a phrase, so in a merged event it is on the last window.
        fermata=event.windows[-1].fermata,
    )


def _lowest_plane_part_number(events: tuple[HarmonicEvent, ...]) -> int:
    for event in events:
        for plane_note in event.windows[0].plane_notes:
            if plane_note.plane_number == VOICE_COUNT:
                return plane_note.stream.part_number
    message = "a reduction needs events with a note in the lowest plane"
    raise ValueError(message)
