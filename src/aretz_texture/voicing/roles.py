"""Voicing by roles: phrases of more than four planes reduced to four voices (spec 004).

The soprano takes the melody plane's note and the bass the bass plane's. The alto and the
tenor are the pair of other plane notes that best explains the harmony (spec 004, section 4.6;
ADR 0009, reading 7). Phrases of four planes are voiced as spec 003 voices them.
"""

from dataclasses import dataclass
from itertools import combinations

from aretz_texture.core.errors import UnsupportedTextureError, VoicingRefusal
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordMember,
    GranularityLevel,
    HarmonicAnalysis,
    HarmonicEvent,
    HarmonicWindow,
    PitchName,
    PlaneNote,
)
from aretz_texture.core.notation import SEMITONES_PER_OCTAVE, STEP_NAMES, SpelledPitch
from aretz_texture.core.reduction import (
    PhraseRefusal,
    Reduction,
    VoicedChord,
    VoicedTension,
    VoiceName,
    VoiceSource,
)
from aretz_texture.core.texture import (
    PhraseRoles,
    PhraseTexture,
    PlaneRole,
    RoleRule,
    StreamReference,
    TexturalAnalysis,
)
from aretz_texture.voicing.planes import voiced_tensions

VOICE_COUNT = len(VoiceName)

# The rules that find a melody or a bass only by register, which the choir does not sing.
_FALLBACK_REFUSALS = (
    (RoleRule.HIGHEST_PLANE, VoicingRefusal.NO_VOCAL_MELODY),
    (RoleRule.LOWEST_PLANE, VoicingRefusal.NO_VOCAL_OR_CONTINUO_BASS),
)
# The roles whose plane notes may give the alto and the tenor; a pedal and the percussion
# give none.
_INNER_ROLES = frozenset({PlaneRole.INNER_LINE, PlaneRole.HARMONIC_FILLER, PlaneRole.DOUBLING})
# Which members a pair of inner voices should keep, most needed first: the fifth is the first
# to be left out.
_COVERAGE_ORDER = (ChordMember.ROOT, ChordMember.THIRD, ChordMember.SEVENTH, ChordMember.FIFTH)


@dataclass(frozen=True)
class _Placed:
    """A plane note placed in the reduction, as written or moved by octaves."""

    plane_note: PlaneNote
    octave_shift: int = 0
    is_inner_line: bool = False

    def pitch(self) -> SpelledPitch:
        return _moved(self.plane_note.pitch, self.octave_shift)


def refused_phrases(texture: TexturalAnalysis) -> tuple[PhraseRefusal, ...]:
    """List the phrases that cannot be voiced, in order, each with its first reason.

    A phrase is refused when it has fewer than four planes or, with more than four, an
    instrumental stretch, no vocal soprano, or neither a vocal nor a continuo bass (spec 004,
    section 4.9).

    Args:
        texture: The textural analysis, with the plane roles of each phrase.

    Returns:
        One refusal per phrase that cannot be voiced.
    """
    return tuple(
        refusal for phrase_texture in texture.phrases for refusal in _refusals_of(phrase_texture)
    )


def voice_reduction(
    analysis: HarmonicAnalysis, texture: TexturalAnalysis, level: GranularityLevel
) -> Reduction:
    """Voice every event of a level on four voices, by the roles of the planes of its phrase.

    Each event takes the plane notes of its first window, as spec 003 does, and the alto and
    tenor follow the streams of the previous chord where nothing else decides.

    Args:
        analysis: The harmonic analysis.
        texture: The textural analysis it was made from, which holds the roles.
        level: The granularity level of the events to voice, 1 or 2.

    Returns:
        One voiced chord per event, each voice with the source it comes from.

    Raises:
        UnsupportedTextureError: Some phrase cannot be voiced; the error names the first one
            and its reason.
        ValueError: No event has a note in the bass plane, which includes no events.
    """
    _require_no_refusal(texture)
    roles_of = {
        phrase_texture.phrase.number: phrase_texture.roles for phrase_texture in texture.phrases
    }
    chords: list[VoicedChord] = []
    bass_part_numbers: list[int] = []
    for phrase_harmony in analysis.phrases:
        roles = roles_of[phrase_harmony.phrase.number]
        for event in HarmonicAnalysis(phrases=(phrase_harmony,)).cut(level):
            previous = chords[-1] if chords else None
            placed = _place_voices(event, roles, previous)
            chords.append(_voiced_chord(event, placed))
            if bass := placed.get(VoiceName.BASS):
                bass_part_numbers.append(bass.plane_note.stream.part_number)
    if not bass_part_numbers:
        message = "a reduction needs events with a note in the bass plane"
        raise ValueError(message)
    return Reduction(chords=tuple(chords), lowest_plane_part_number=bass_part_numbers[0])


def _require_no_refusal(texture: TexturalAnalysis) -> None:
    for refusal in refused_phrases(texture):
        message = f"phrase {refusal.phrase_number} cannot be voiced: {refusal.reason}"
        raise UnsupportedTextureError(
            message, refusal.phrase_number, refusal.plane_count, reason=refusal.reason
        )


def _refusals_of(phrase_texture: PhraseTexture) -> tuple[PhraseRefusal, ...]:
    plane_count = len(phrase_texture.roles.planes)
    if plane_count == VOICE_COUNT:
        return ()

    def refusal(reason: VoicingRefusal) -> PhraseRefusal:
        stretches = phrase_texture.roles.instrumental_stretches
        is_stretch = reason is VoicingRefusal.INSTRUMENTAL_STRETCH
        return PhraseRefusal(
            phrase_number=phrase_texture.phrase.number,
            plane_count=plane_count,
            reason=reason,
            stretch=stretches[0] if is_stretch else None,
        )

    if plane_count < VOICE_COUNT:
        return (refusal(VoicingRefusal.PLANE_COUNT),)
    if phrase_texture.roles.instrumental_stretches:
        return (refusal(VoicingRefusal.INSTRUMENTAL_STRETCH),)
    rules = {plane.rule for plane in phrase_texture.roles.planes}
    return tuple(refusal(reason) for rule, reason in _FALLBACK_REFUSALS if rule in rules)[:1]


def _place_voices(
    event: HarmonicEvent, roles: PhraseRoles, previous: VoicedChord | None
) -> dict[VoiceName, _Placed]:
    """Return the plane note each sounding voice sings; a voice without one rests."""
    notes = {note.plane_number: note for note in event.windows[0].plane_notes}
    if len(roles.planes) == VOICE_COUNT:
        # Planes 1 to 4 are the soprano to the bass (spec 003, section 3.7).
        return {
            voice: _Placed(notes[number])
            for number, voice in enumerate(VoiceName, start=1)
            if number in notes
        }
    outer = {
        voice: _Placed(notes[plane.plane_number])
        for voice, role in ((VoiceName.SOPRANO, PlaneRole.MELODY), (VoiceName.BASS, PlaneRole.BASS))
        for plane in roles.planes
        if plane.role is role and plane.plane_number in notes
    }
    candidates = [
        placed
        for plane in roles.planes
        if plane.role in _INNER_ROLES and plane.plane_number in notes
        for placed in _candidate(notes[plane.plane_number], plane.role, outer)
    ]
    return {**outer, **_inner_voices(event, candidates, outer, previous)}


def _candidate(note: PlaneNote, role: PlaneRole, outer: dict[VoiceName, _Placed]) -> list[_Placed]:
    """Place a candidate for an inner voice, or drop it when no octave of it fits.

    A vocal line keeps its pitch and so its crossings; an instrument is moved by the fewest
    octaves that bring it from the bass up to the soprano (ADR 0009, reading 7).
    """
    if role is PlaneRole.INNER_LINE:
        return [_Placed(note, is_inner_line=True)]
    height = note.pitch.sounding_semitones()
    floor = _height_of(outer.get(VoiceName.BASS))
    ceiling = _height_of(outer.get(VoiceName.SOPRANO))
    shift = 0
    if ceiling is not None and height > ceiling:
        shift = -_octaves_to_cover(height - ceiling)
    elif floor is not None and height < floor:
        shift = _octaves_to_cover(floor - height)
    moved = height + shift * SEMITONES_PER_OCTAVE
    fits = (floor is None or floor <= moved) and (ceiling is None or moved <= ceiling)
    return [_Placed(note, shift)] if fits else []


def _height_of(placed: _Placed | None) -> int | None:
    return None if placed is None else placed.pitch().sounding_semitones()


def _octaves_to_cover(semitones: int) -> int:
    return -(-semitones // SEMITONES_PER_OCTAVE)


def _inner_voices(
    event: HarmonicEvent,
    candidates: list[_Placed],
    outer: dict[VoiceName, _Placed],
    previous: VoicedChord | None,
) -> dict[VoiceName, _Placed]:
    """Choose the alto and the tenor among the candidates (spec 004, section 4.6, step 4)."""
    streams = _streams_of(previous)
    pairs = [_named(pair, streams) for pair in combinations(candidates, min(2, len(candidates)))]
    outer_names = {_name_of(placed.pitch()).text() for placed in outer.values()}

    def key(voices: dict[VoiceName, _Placed]) -> tuple[object, ...]:
        chosen = voices.values()
        return (
            _coverage(event, outer_names | {_name_of(placed.pitch()).text() for placed in chosen}),
            sum(placed.is_inner_line for placed in chosen),
            sum(placed.plane_note.stream == streams.get(voice) for voice, placed in voices.items()),
            -sum(placed.octave_shift != 0 for placed in chosen),
            tuple(-number for number in sorted(p.plane_note.plane_number for p in chosen)),
        )

    return max(pairs, key=key)


def _named(
    pair: tuple[_Placed, ...], previous: dict[VoiceName, StreamReference]
) -> dict[VoiceName, _Placed]:
    """Give the higher note to the alto and the lower to the tenor.

    A single candidate is the alto, unless its stream sang the tenor in the previous chord
    (decided by Claude on December 29, 2026, pending Nico's confirmation).
    """
    if len(pair) == 1:
        was_tenor = pair[0].plane_note.stream == previous.get(VoiceName.TENOR)
        return {VoiceName.TENOR if was_tenor else VoiceName.ALTO: pair[0]}
    highest_first = sorted(
        pair,
        key=lambda placed: (
            -placed.pitch().sounding_semitones(),
            placed.plane_note.plane_number,
        ),
    )
    return dict(zip((VoiceName.ALTO, VoiceName.TENOR), highest_first, strict=False))


def _streams_of(chord: VoicedChord | None) -> dict[VoiceName, StreamReference]:
    return {} if chord is None else {source.voice: source.stream for source in chord.sources}


def _coverage(event: HarmonicEvent, sung: set[str]) -> tuple[bool, ...]:
    """Return which members of the chord that the window holds are sung, most needed first."""
    reading = event.reading
    if not isinstance(reading, ChordIdentity):
        return ()
    held = {
        member: name.text()
        for name in map(_name_of, event.windows[0].chord_tones)
        if (member := reading.member(name)) is not None
    }
    return tuple(held.get(member) in sung for member in _COVERAGE_ORDER)


def _voiced_chord(event: HarmonicEvent, placed: dict[VoiceName, _Placed]) -> VoicedChord:
    pitches = {voice: note.pitch() for voice, note in placed.items()}
    window = event.windows[0]
    return VoicedChord(
        span=event.span,
        soprano=pitches.get(VoiceName.SOPRANO),
        alto=pitches.get(VoiceName.ALTO),
        tenor=pitches.get(VoiceName.TENOR),
        bass=pitches.get(VoiceName.BASS),
        # A fermata closes a phrase, so in a merged event it is on the last window.
        fermata=event.windows[-1].fermata,
        tensions=tuple(
            _transferred(tension, note.octave_shift)
            for voice in VoiceName
            if (note := placed.get(voice)) is not None
            for tension in voiced_tensions(voice, note.plane_note, event)
        ),
        sources=tuple(
            VoiceSource(
                voice=voice,
                stream=note.plane_note.stream,
                source_pitch=note.plane_note.pitch,
                octave_shift=note.octave_shift,
            )
            for voice in VoiceName
            if (note := placed.get(voice)) is not None
        ),
        source_lowest=_source_lowest(window, pitches.get(VoiceName.BASS)),
        omitted=_omitted(window, {_name_of(pitch).text() for pitch in pitches.values()}),
    )


def _transferred(tension: VoicedTension, octaves: int) -> VoicedTension:
    """Move a tension with its voice, so that it keeps its step (spec 005, section 3.7)."""
    return tension.model_copy(
        update={
            "pitch": _moved(tension.pitch, octaves),
            "resolution": _moved(tension.resolution, octaves),
        }
    )


def _source_lowest(window: HarmonicWindow, bass: SpelledPitch | None) -> SpelledPitch | None:
    lowest = window.bass()
    if bass is None or lowest.pitch_class() == bass.pitch_class():
        return None
    return lowest


def _omitted(window: HarmonicWindow, sung: set[str]) -> tuple[PitchName, ...]:
    """Return the pitch names of the window's chord tones that no voice sings, from C up."""
    held = {name.text(): name for name in map(_name_of, window.chord_tones)}
    missing = [name for text, name in held.items() if text not in sung]
    return tuple(sorted(missing, key=lambda name: (STEP_NAMES.index(name.step), name.alter)))


def _moved(pitch: SpelledPitch, octaves: int) -> SpelledPitch:
    return pitch.model_copy(update={"octave": pitch.octave + octaves})


def _name_of(pitch: SpelledPitch) -> PitchName:
    return PitchName(step=pitch.step, alter=pitch.alter)
