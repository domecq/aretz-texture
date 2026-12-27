"""Harmonic segmentation: verticalities merged into harmonic windows (spec 003, section 3.4)."""

from dataclasses import dataclass
from fractions import Fraction

from aretz_texture.analysis.attacks import voice_attacks
from aretz_texture.analysis.color_tones import protect_color_tones
from aretz_texture.analysis.non_chord_tones import classify_dissonances
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.analysis.supporting_notes import (
    NoteKey,
    SupportingNotes,
    classify_supporting_notes,
    note_key,
)
from aretz_texture.core.harmony import (
    TENSION_KINDS,
    ColorTone,
    DissonanceClassification,
    HarmonicWindow,
    NonChordTone,
    NonChordToneKind,
    PercussionNote,
    PlaneNote,
    PlaneTension,
    SoundingNote,
)
from aretz_texture.core.notation import STEP_NAMES, SpelledPitch
from aretz_texture.core.score import Score
from aretz_texture.core.texture import (
    PhraseClosing,
    PhraseTexture,
    PlaneRole,
    StreamReference,
    TexturalAnalysis,
    TimeSpan,
)

type StreamKey = tuple[int, int]


@dataclass(frozen=True)
class _ChordToneSpan:
    """A stretch of a sounding note during which it counts as a chord tone."""

    stream: StreamReference
    plane_number: int
    pitch: SpelledPitch  # the note's pitch, or the resolution of a tension that has started
    onset: Fraction
    end: Fraction
    attack: Fraction | None  # where the voice attacks it; None for a resolution, not attacked


@dataclass(frozen=True)
class _PhraseNotes:
    """The notes of a phrase as their roles split them."""

    counted: tuple[SoundingNote, ...]  # every note that is not percussion
    percussion: tuple[SoundingNote, ...]
    tones: tuple[NonChordTone, ...]  # non chord tones of the counted notes
    colors: tuple[ColorTone, ...]
    tension_streams: frozenset[StreamKey]  # the streams whose tensions the windows record


@dataclass(frozen=True)
class _WindowStart:
    """The reduced verticality that opens a window."""

    onset: Fraction
    chord_tones: tuple[SpelledPitch, ...]  # highest first, doublings kept


def segment_harmony(
    score: Score, texture: TexturalAnalysis, settings: NonChordToneSettings
) -> tuple[HarmonicWindow, ...]:
    """Segment the harmony of every phrase into windows, with plane notes and removed tones.

    Per phrase: sounding notes, non chord tones, reduced verticalities at every attack, and
    windows where a pitch class appears that the current window does not hold or where the
    bass changes pitch class (ADR 0007, reading 7). Pure and deterministic.

    Args:
        score: The score the texture analyzes.
        texture: Its textural analysis; the phrases and planes are read from it.
        settings: The thresholds of the non chord tone rules.

    Returns:
        The windows of all phrases in order. Those of a phrase are contiguous, from its first
        read attack or counting note to the latest end of a counting note in it, and never cross
        its boundary.
    """
    return tuple(
        window
        for phrase_texture in texture.phrases
        for window in _phrase_windows(score, phrase_texture, settings)
    )


def _phrase_windows(
    score: Score, phrase_texture: PhraseTexture, settings: NonChordToneSettings
) -> tuple[HarmonicWindow, ...]:
    notes = _phrase_notes(score, phrase_texture, settings)
    if not notes.counted:
        return ()  # percussion alone sounds no harmony (spec 004, section 4.4)
    plane_of = _plane_numbers(phrase_texture)
    spans = _chord_tone_spans(notes.counted, notes.tones, plane_of)
    attack_points = _reading_instants(score, phrase_texture, notes)
    starts = _window_starts(attack_points, spans)
    if not starts:
        return ()
    phrase_end = max(span.end for span in spans)
    ends = [start.onset for start in starts[1:]] + [phrase_end]
    closes_at_fermata = phrase_texture.phrase.closing is PhraseClosing.FERMATA
    return tuple(
        HarmonicWindow(
            span=TimeSpan(onset=start.onset, end=end),
            phrase_number=phrase_texture.phrase.number,
            plane_count=len(phrase_texture.configuration.leaves()),
            chord_tones=start.chord_tones,
            plane_notes=_plane_notes(spans, start.onset, end, phrase_texture),
            non_chord_tones=tuple(
                tone for tone in notes.tones if start.onset <= tone.from_onset < end
            ),
            fermata=closes_at_fermata and index == len(starts) - 1,
            percussion_notes=_percussion_in(notes.percussion, start, end),
            tensions=_tensions_in(notes, plane_of, start.onset, end),
            color_tones=tuple(tone for tone in notes.colors if start.onset <= tone.onset < end),
        )
        for index, (start, end) in enumerate(zip(starts, ends, strict=True))
    )


def _phrase_notes(
    score: Score, phrase_texture: PhraseTexture, settings: NonChordToneSettings
) -> _PhraseNotes:
    """Split the notes of a phrase by their roles and classify what does not count.

    Non chord tones are classified over all notes, percussion included, as in spec 003, so a
    kept note gets the same classification with or without the instruments around it.
    """
    notes = tuple(
        note
        for plane in phrase_texture.configuration.leaves()
        for stream in plane.streams
        for note in sounding_notes(score, stream, phrase_texture.phrase.span)
    )
    planes = phrase_texture.roles.planes
    leaves = phrase_texture.configuration.leaves()
    kept_streams = frozenset(
        _stream_key(stream) for plane in planes for stream in plane.kept_streams
    )
    drums = frozenset(_percussion_keys(phrase_texture))
    pedals = {
        _stream_key(stream)
        for plane, leaf in zip(planes, leaves, strict=True)
        if plane.role is PlaneRole.PEDAL
        for stream in leaf.streams
    }
    # Supporting and percussion streams keep the rules of spec 003 (spec 005, section 3.3).
    classification = classify_dissonances(
        score, notes, settings, tension_streams=kept_streams, percussion_streams=drums
    )
    tones = classification.non_chord_tones
    counted = tuple(note for note in notes if _stream_key(note.stream) not in drums)
    supporting = tuple(note for note in counted if _stream_key(note.stream) not in kept_streams)
    ornaments = classify_supporting_notes(
        score,
        tuple(note for note in counted if _stream_key(note.stream) in kept_streams),
        SupportingNotes(
            moving=tuple(n for n in supporting if _stream_key(n.stream) not in pedals),
            pedal=tuple(n for n in supporting if _stream_key(n.stream) in pedals),
        ),
        tones,
        settings,
    )
    # The protections run last, over what every removal rule took out (ADR 0010, reading 4).
    removed = DissonanceClassification(
        non_chord_tones=tuple(
            sorted(
                [*(t for t in tones if _stream_key(t.note.stream) not in drums), *ornaments],
                key=lambda tone: (
                    tone.from_onset,
                    tone.note.onset,
                    tone.note.pitch.highest_first_key(),
                ),
            )
        ),
        color_tones=classification.color_tones,
    )
    protected = protect_color_tones(removed)
    return _PhraseNotes(
        colors=protected.color_tones,
        tension_streams=kept_streams,
        counted=counted,
        percussion=tuple(note for note in notes if _stream_key(note.stream) in drums),
        tones=protected.non_chord_tones,
    )


def _tensions_in(
    notes: _PhraseNotes, plane_of: dict[StreamKey, int], onset: Fraction, end: Fraction
) -> tuple[PlaneTension, ...]:
    return tuple(
        PlaneTension(plane_number=plane_of[_stream_key(tone.note.stream)], tone=tone)
        for tone in notes.tones
        if tone.kind in TENSION_KINDS
        and onset <= tone.from_onset < end
        and _stream_key(tone.note.stream) in notes.tension_streams
    )


def _percussion_keys(phrase_texture: PhraseTexture) -> set[StreamKey]:
    return {
        _stream_key(stream)
        for plane in phrase_texture.roles.planes
        for stream in plane.percussion_streams
    }


def _plane_numbers(phrase_texture: PhraseTexture) -> dict[StreamKey, int]:
    return {
        _stream_key(stream): number
        for number, plane in enumerate(phrase_texture.configuration.leaves(), start=1)
        for stream in plane.streams
    }


def _stream_key(stream: StreamReference) -> StreamKey:
    return (stream.part_number, stream.voice_number)


def _percussion_in(
    percussion: tuple[SoundingNote, ...], start: _WindowStart, end: Fraction
) -> tuple[PercussionNote, ...]:
    held = {pitch.pitch_class() for pitch in start.chord_tones}
    return tuple(
        PercussionNote(note=note, reinforces=note.pitch.pitch_class() in held)
        for note in sorted(percussion, key=lambda note: note.onset)
        if start.onset <= note.onset < end
    )


def _chord_tone_spans(
    notes: tuple[SoundingNote, ...],
    tones: tuple[NonChordTone, ...],
    plane_of: dict[StreamKey, int],
) -> list[_ChordToneSpan]:
    """Return when each note counts as a chord tone, with the pitch it counts as.

    A passing tone, neighbor tone or anticipation never counts; a tension counts as itself
    before its tactus onset and as its resolution from then on (ADR 0007, reading 6; ADR
    0010); a supporting note counts outside its ornamental stretches (ADR 0009).
    """
    tones_of: dict[NoteKey, list[NonChordTone]] = {}
    for tone in tones:
        tones_of.setdefault(note_key(tone.note), []).append(tone)
    return [
        span
        for note in notes
        for span in _spans_of(
            note, tones_of.get(note_key(note), []), plane_of[_stream_key(note.stream)]
        )
    ]


def _spans_of(note: SoundingNote, tones: list[NonChordTone], number: int) -> list[_ChordToneSpan]:
    def span(pitch: SpelledPitch, onset: Fraction, end: Fraction) -> _ChordToneSpan:
        attack = onset if onset == note.onset else None
        return _ChordToneSpan(note.stream, number, pitch, onset, end, attack)

    if not tones:
        return [span(note.pitch, note.onset, note.end)]
    if tones[0].kind is NonChordToneKind.SUPPORTING_ORNAMENT:
        return [span(note.pitch, onset, end) for onset, end in _counting_stretches(note, tones)]
    (tone,) = tones
    if tone.kind not in TENSION_KINDS or tone.resolution is None:
        return []
    before = [span(note.pitch, note.onset, tone.from_onset)] if note.onset < tone.from_onset else []
    resolved = _ChordToneSpan(note.stream, number, tone.resolution, tone.from_onset, note.end, None)
    return [*before, resolved]


def _counting_stretches(
    note: SoundingNote, ornaments: list[NonChordTone]
) -> list[tuple[Fraction, Fraction]]:
    """Return what is left of a note once its ornamental stretches are taken out."""
    stretches: list[tuple[Fraction, Fraction]] = []
    counted_from = note.onset
    for ornament in sorted(ornaments, key=lambda tone: tone.from_onset):
        if counted_from < ornament.from_onset:
            stretches.append((counted_from, ornament.from_onset))
        counted_from = ornament.until or note.end
    if counted_from < note.end:
        stretches.append((counted_from, note.end))
    return stretches


def _verticality(spans: list[_ChordToneSpan], moment: Fraction) -> tuple[SpelledPitch, ...]:
    """Return the chord tones sounding at a moment, highest first."""
    pitches = [span.pitch for span in spans if span.onset <= moment < span.end]
    return tuple(sorted(pitches, key=lambda pitch: pitch.highest_first_key()))


def _reading_instants(
    score: Score, phrase_texture: PhraseTexture, notes: _PhraseNotes
) -> list[Fraction]:
    """Return the instants at which a reduced verticality is read.

    Attacks of notes that do not start as a removed tone (attacks of tensions count), ends
    before the end of the phrase of chord tones whose voice then rests, the tactus onset of
    every tension and, inside a supporting note, where it starts or stops counting. A
    removed note is read nowhere: its attack would leave the verticality without its voice,
    and a window would open (ADR 0007, reading 7). The start of a tie chain clipped at the
    phrase boundary is no attack of this phrase.
    """
    removals = [tone for tone in notes.tones if tone.kind not in TENSION_KINDS]
    removed_at_attack = {
        note_key(tone.note) for tone in removals if tone.from_onset == tone.note.onset
    }
    removed_attacks = {key[:3] for key in removed_at_attack} - {
        (*_stream_key(note.stream), note.onset)
        for note in notes.counted
        if note_key(note) not in removed_at_attack
    }
    drums = _percussion_keys(phrase_texture)
    attacks = {
        attack.onset
        for plane in phrase_texture.configuration.leaves()
        for stream in plane.streams
        if _stream_key(stream) not in drums
        for attack in voice_attacks(score, stream, phrase_texture.phrase.span)
        if (*_stream_key(stream), attack.onset) not in removed_attacks
    }
    removed_at_end = {
        note_key(tone.note)
        for tone in removals
        if tone.until is None or tone.until == tone.note.end
    }
    phrase_end = max(note.end for note in notes.counted)
    continued = {(_stream_key(note.stream), note.onset) for note in notes.counted}
    ends = {
        note.end
        for note in notes.counted
        if note_key(note) not in removed_at_end
        and note.end < phrase_end
        and (_stream_key(note.stream), note.end) not in continued
    }
    starts_counting, stops_counting = _counting_changes(notes.tones)
    tensions = {tone.from_onset for tone in notes.tones if tone.kind in TENSION_KINDS}
    # Silence before the first attack belongs to no window, so notes carried into the phrase
    # that end before it are not read. A supporting note whose attack was removed starts to
    # sound for the reading where it starts counting (ADR 0009), which may come earlier.
    first_heard = min(attacks | starts_counting, default=Fraction(0))
    instants = attacks | ends | tensions | starts_counting | stops_counting
    return sorted(instant for instant in instants if instant >= first_heard)


def _counting_changes(
    tones: tuple[NonChordTone, ...],
) -> tuple[set[Fraction], set[Fraction]]:
    """Return where notes start and where they stop counting inside their duration.

    Ornamental stretches that follow each other across a beat are one silence for the reading,
    so the beat between them is no change (ADR 0009).
    """
    stretches = [
        (note_key(tone.note), tone.from_onset, tone.until)
        for tone in tones
        if tone.kind is NonChordToneKind.SUPPORTING_ORNAMENT and tone.until is not None
    ]
    begins = {(key, begin) for key, begin, _ in stretches}
    finishes = {(key, finish) for key, _, finish in stretches}
    # A note key holds the onset and end of the note in its third and fourth places.
    starts = {instant for key, instant in finishes - begins if instant < key[3]}
    stops = {instant for key, instant in begins - finishes if key[2] < instant}
    return starts, stops


def _window_starts(
    attack_points: list[Fraction], spans: list[_ChordToneSpan]
) -> list[_WindowStart]:
    starts: list[_WindowStart] = []
    for moment in attack_points:
        verticality = _verticality(spans, moment)
        if verticality and (not starts or _opens_new_window(starts[-1], verticality)):
            starts.append(_WindowStart(onset=moment, chord_tones=verticality))
    return starts


def _opens_new_window(current: _WindowStart, verticality: tuple[SpelledPitch, ...]) -> bool:
    held = {pitch.pitch_class() for pitch in current.chord_tones}
    has_new_pitch_class = any(pitch.pitch_class() not in held for pitch in verticality)
    return (
        has_new_pitch_class
        or verticality[-1].pitch_class() != current.chord_tones[-1].pitch_class()
    )


def _plane_notes(
    spans: list[_ChordToneSpan], onset: Fraction, end: Fraction, phrase_texture: PhraseTexture
) -> tuple[PlaneNote, ...]:
    """Return the structural note of every plane that has a chord tone in the window."""
    roles = phrase_texture.roles
    plane_count = len(roles.planes)
    bass_number = next(
        (plane.plane_number for plane in roles.planes if plane.role is PlaneRole.BASS),
        plane_count,
    )
    plane_notes: list[PlaneNote] = []
    for number in range(1, plane_count + 1):
        candidates = [span for span in spans if span.plane_number == number]
        chosen = None
        # The soprano gives the melody even where an instrument of its plane is higher.
        if roles.planes[number - 1].role is PlaneRole.MELODY:
            sung = [span for span in candidates if span.stream == roles.melody_stream]
            chosen = _structural_span(sung, onset, end, lowest=False)
        if chosen is None:
            chosen = _structural_span(candidates, onset, end, lowest=number == bass_number)
        if chosen is not None:
            plane_notes.append(
                PlaneNote(plane_number=number, pitch=chosen.pitch, stream=chosen.stream)
            )
    return tuple(plane_notes)


def _structural_span(
    candidates: list[_ChordToneSpan], onset: Fraction, end: Fraction, *, lowest: bool
) -> _ChordToneSpan | None:
    """Return the chord tone a plane sounds at the window onset, else the first it attacks."""
    sounding = [span for span in candidates if span.onset <= onset < span.end]
    if not sounding:
        attacked = [
            span for span in candidates if span.attack is not None and onset < span.attack < end
        ]
        if not attacked:
            return None
        first_attack = min(span.attack for span in attacked if span.attack is not None)
        sounding = [span for span in attacked if span.attack == first_attack]
    return min(sounding, key=lambda span: _plane_preference(span, lowest=lowest))


def _plane_preference(span: _ChordToneSpan, *, lowest: bool) -> tuple[int, int, int, int]:
    """Order the voices of a plane: the lowest pitch for the lowest plane, else the highest."""
    semitones = span.pitch.sounding_semitones()
    return (
        semitones if lowest else -semitones,
        STEP_NAMES.index(span.pitch.step),
        span.stream.part_number,
        span.stream.voice_number,
    )
