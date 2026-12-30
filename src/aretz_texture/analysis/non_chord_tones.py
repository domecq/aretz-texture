"""Dissonances: surface ornaments, tensions and color tones (spec 003, section 3.4; spec 005).

Tensions are suspensions and appoggiaturas, judged in three passes: every suspension candidate
and its fate, then the appoggiaturas against the harmony those suspensions leave, then the
unaccented ornaments among the notes that are neither a candidate nor the resolution of a
tension (ADR 0010).

A note of another stream that doubles a kept chord tone takes its reading and is removed by
none of these rules: an octave doubling is one line with density (spec 004, section 4.4).
"""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, replace
from fractions import Fraction

from aretz_texture.analysis.chords import identify_pitches
from aretz_texture.analysis.metric_grid import tactus_at, tactus_spans
from aretz_texture.analysis.settings import NonChordToneSettings
from aretz_texture.core.harmony import (
    ChordIdentity,
    ChordQuality,
    ColorRule,
    ColorTone,
    DissonanceClassification,
    NonChordTone,
    NonChordToneKind,
    SoundingNote,
)
from aretz_texture.core.notation import SEMITONES_PER_OCTAVE, STEP_NAMES, SpelledPitch
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TimeSpan

# Interval classes (semitones modulo the octave) that two voice counterpoint hears as
# dissonant between two voices: seconds and sevenths. Music theory, not settings.
DISSONANT_INTERVAL_CLASSES = frozenset({1, 2, 10, 11})
# The fourth is dissonant only above the lowest sounding pitch (the bass), as in two voice
# counterpoint.
DISSONANT_ABOVE_BASS_INTERVAL_CLASSES = frozenset({5})
# The cadential six four is named as a chord of its own (Nico, November 26, 2026).
SIX_FOUR_QUALITIES = frozenset({ChordQuality.MAJOR, ChordQuality.MINOR})
SECOND_INVERSION = 2
# Letters above the root of the third and fifth; with the root (0) they make a triad's members.
TRIAD_MEMBER_LETTERS = frozenset({0, 2, 4})

type _VoiceKey = tuple[int, int]
# The tensions of the suspensions, by the identity of their note: what the harmony reads.
type _Suspended = dict[int, NonChordTone]


@dataclass(frozen=True)
class _Neighbors:
    """The notes of a voice that touch a note: the one ending where it begins and the next."""

    previous: SoundingNote | None
    following: SoundingNote | None


@dataclass(frozen=True)
class _Candidate:
    """A note that may be a tension at a tactus onset."""

    note: SoundingNote
    resolving: SoundingNote  # the next note of its voice, a step away
    onset: Fraction  # the tactus onset at which it is judged
    kind: NonChordToneKind


@dataclass(frozen=True)
class _Grid:
    """What the rules read besides the notes: the metric grid and the thresholds."""

    score: Score
    settings: NonChordToneSettings
    tactus_onsets: tuple[Fraction, ...]  # ascending
    notes: tuple[SoundingNote, ...]  # every note, of every voice
    pitched: tuple[SoundingNote, ...]  # without the percussion, which never counts (ADR 0009)
    neighbors: dict[int, _Neighbors]  # by the identity of each note that may be classified
    supporting: frozenset[_VoiceKey]  # the voices outside the tension streams

    def is_accented(self, note: SoundingNote) -> bool:
        index = bisect_left(self.tactus_onsets, note.onset)
        return index < len(self.tactus_onsets) and self.tactus_onsets[index] == note.onset

    def first_tactus_onset_after(self, moment: Fraction) -> Fraction | None:
        index = bisect_right(self.tactus_onsets, moment)
        return self.tactus_onsets[index] if index < len(self.tactus_onsets) else None

    def sounding_at(self, moment: Fraction) -> tuple[SoundingNote, ...]:
        return tuple(note for note in self.pitched if note.onset <= moment < note.end)

    def tactus_onsets_inside(self, note: SoundingNote) -> tuple[Fraction, ...]:
        first = bisect_right(self.tactus_onsets, note.onset)
        return self.tactus_onsets[first : bisect_left(self.tactus_onsets, note.end)]

    def other_voices_at(self, note: SoundingNote, moment: Fraction) -> tuple[SoundingNote, ...]:
        voice = _voice_key(note)
        return tuple(other for other in self.sounding_at(moment) if _voice_key(other) != voice)

    def chord_at(self, moment: Fraction) -> ChordIdentity | None:
        """Return the chord of the vocabulary that the pitches sounding at a moment form."""
        pitches = tuple(note.pitch for note in self.sounding_at(moment))
        reading = identify_pitches(pitches)
        return reading if isinstance(reading, ChordIdentity) else None


def classify_dissonances(
    score: Score,
    notes: tuple[SoundingNote, ...],
    settings: NonChordToneSettings,
    *,
    tension_streams: frozenset[_VoiceKey] | None = None,
    percussion_streams: frozenset[_VoiceKey] = frozenset(),
) -> DissonanceClassification:
    """Classify every sounding note of a phrase as ornament, tension or color (ADR 0010).

    The rules read only the raw notes and, for appoggiaturas and unaccented ornaments, the
    tensions found before them, so the result does not depend on the order of the notes. Only
    notes of voices without a divided event at the note and at its two neighbors are classified.

    Args:
        score: The score whose bars give the metric grid.
        notes: The sounding notes of a phrase, of all its notated voices.
        settings: The thresholds of the rules.
        tension_streams: The (part, voice) numbers whose notes may be tensions or color; the
            notes of the other streams keep the rules of spec 003. None means every stream.
        percussion_streams: The (part, voice) numbers whose notes never count for the harmony.

    Returns:
        The non chord tones and the color tones of the phrase.
    """
    classified = _classified_notes(notes)
    grid = _Grid(
        score=score,
        settings=settings,
        tactus_onsets=_tactus_onsets(score),
        notes=notes,
        pitched=tuple(note for note in notes if _voice_key(note) not in percussion_streams),
        neighbors={_identity(note): neighbors for note, neighbors in classified},
        supporting=frozenset(
            _voice_key(note) for note in notes if not _is_in(note, tension_streams)
        ),
    )
    judged, others = _split_by_stream(classified, tension_streams)
    suspensions = [
        candidate
        for note, neighbors in judged
        if (candidate := _suspension(note, neighbors, grid, chord_prepares=True)) is not None
    ]
    supporting = [
        candidate
        for note, neighbors in others
        if (candidate := _suspension(note, neighbors, grid, chord_prepares=False)) is not None
    ]
    provisional = {_identity(c.note): _tension_of(c) for c in suspensions}
    fates = [
        (c, None if _is_chord_member(c, grid, provisional) else _fate(c, grid, provisional))
        for c in suspensions
    ]
    kept = tuple(note for note in grid.pitched if _is_in(note, tension_streams))
    suspension_tones = [fate for _, fate in fates if isinstance(fate, NonChordTone)]
    fates += [(candidate, _tension_of(candidate)) for candidate in supporting]
    taken = {_identity(candidate.note) for candidate, _ in fates}
    open_to_appoggiatura = [
        (note, neighbors)
        for note, neighbors in judged
        if _identity(note) not in taken and _voice_key(note) not in percussion_streams
    ]
    heard = _heard_suspensions(suspension_tones, supporting, kept, suspension_tones)
    appoggiaturas = _appoggiaturas(open_to_appoggiatura, grid, heard)
    # Who follows a kept note depends on every kept tone, appoggiaturas and ornaments included,
    # so the appoggiaturas are judged once more knowing them.
    first_tones = _removed_tones(classified, fates + appoggiaturas, grid, tension_streams)
    kept_tones = [tone for tone in first_tones if _is_in(tone.note, tension_streams)]
    heard = _heard_suspensions(suspension_tones, supporting, kept, kept_tones)
    fates += _appoggiaturas(open_to_appoggiatura, grid, heard)
    removed = _removed_tones(classified, fates, grid, tension_streams)
    return DissonanceClassification(
        non_chord_tones=_ordered(_without_followers(removed, kept, tension_streams)),
        color_tones=_ordered_colors([fate for _, fate in fates if isinstance(fate, ColorTone)]),
    )


def _is_in(note: SoundingNote, streams: frozenset[_VoiceKey] | None) -> bool:
    return streams is None or _voice_key(note) in streams


def _doubles_a_chord_tone(
    tone: NonChordTone, kept: tuple[SoundingNote, ...], kept_removed: list[NonChordTone]
) -> bool:
    """Return whether a kept note of the tone's pitch class is a chord tone where it starts.

    A tone lasts from its `from_onset` to the end of its note, so a kept note is a chord tone
    at a moment before its own tone starts (spec 005, section 3.3).
    """
    removed_from = {_identity(other.note): other.from_onset for other in kept_removed}
    moment = tone.from_onset
    return any(
        note.pitch.pitch_class() == tone.note.pitch.pitch_class()
        and note.onset <= moment < removed_from.get(_identity(note), note.end)
        for note in kept
    )


def _heard_suspensions(
    suspensions: list[NonChordTone],
    supporting: list[_Candidate],
    kept: tuple[SoundingNote, ...],
    kept_removed: list[NonChordTone],
) -> _Suspended:
    """Return the suspensions the harmony reads as resolved when appoggiaturas are judged.

    A supporting doubling that follows a kept chord tone sounds as written, for every note
    judged, so that doubling a line at the octave changes no reading of it (spec 004).

    Args:
        suspensions: The suspensions of the kept notes.
        supporting: The suspension candidates of the other streams.
        kept: The notes of the kept streams.
        kept_removed: What is known to be removed from the kept notes, which decides who
            follows them.
    """
    heard = {_identity(tone.note): tone for tone in suspensions}
    for candidate in supporting:
        tone = _tension_of(candidate)
        if not _doubles_a_chord_tone(tone, kept, kept_removed):
            heard[_identity(candidate.note)] = tone
    return heard


def _appoggiaturas(
    notes: list[tuple[SoundingNote, _Neighbors]], grid: _Grid, heard: _Suspended
) -> list[tuple[_Candidate, NonChordTone | ColorTone | None]]:
    """Return the appoggiaturas among the notes, each with its fate."""
    return [
        (candidate, _fate(candidate, grid, heard))
        for note, neighbors in notes
        if (candidate := _appoggiatura(note, neighbors, grid, heard)) is not None
    ]


def _removed_tones(
    classified: list[tuple[SoundingNote, _Neighbors]],
    fates: list[tuple[_Candidate, NonChordTone | ColorTone | None]],
    grid: _Grid,
    tension_streams: frozenset[_VoiceKey] | None,
) -> list[NonChordTone]:
    """Return the tensions of the fates and the unaccented ornaments beside them."""
    tensions = [fate for _, fate in fates if isinstance(fate, NonChordTone)]
    return tensions + _ornaments(classified, fates, grid, tension_streams)


def _without_followers(
    removed: list[NonChordTone],
    kept: tuple[SoundingNote, ...],
    tension_streams: frozenset[_VoiceKey] | None,
) -> list[NonChordTone]:
    """Drop what a rule took from another stream while it doubled a kept chord tone."""
    kept_removed = [tone for tone in removed if _is_in(tone.note, tension_streams)]
    return kept_removed + [
        tone
        for tone in removed
        if not _is_in(tone.note, tension_streams)
        and not _doubles_a_chord_tone(tone, kept, kept_removed)
    ]


def classify_non_chord_tones(
    score: Score, notes: tuple[SoundingNote, ...], settings: NonChordToneSettings
) -> tuple[NonChordTone, ...]:
    """Return the notes of a phrase that its harmony does not count, or counts as resolved.

    Args:
        score: The score whose bars give the metric grid.
        notes: The sounding notes of a phrase, of all its notated voices.
        settings: The thresholds of the rules.

    Returns:
        The non chord tones by the onset from which they stop being chord tones.
    """
    return classify_dissonances(score, notes, settings).non_chord_tones


def _classified_notes(
    notes: tuple[SoundingNote, ...],
) -> list[tuple[SoundingNote, _Neighbors]]:
    return [
        (voice[index], neighbors)
        for voice in _voices_of(notes)
        for index in range(len(voice))
        if (neighbors := _neighbors_of(index, voice)) is not None
    ]


def _split_by_stream(
    classified: list[tuple[SoundingNote, _Neighbors]], tension_streams: frozenset[_VoiceKey] | None
) -> tuple[list[tuple[SoundingNote, _Neighbors]], list[tuple[SoundingNote, _Neighbors]]]:
    """Return the notes of the tension streams and those of the other streams."""
    if tension_streams is None:
        return classified, []
    judged = [pair for pair in classified if _voice_key(pair[0]) in tension_streams]
    others = [pair for pair in classified if _voice_key(pair[0]) not in tension_streams]
    return judged, others


def _ornaments(
    classified: list[tuple[SoundingNote, _Neighbors]],
    fates: list[tuple[_Candidate, NonChordTone | ColorTone | None]],
    grid: _Grid,
    tension_streams: frozenset[_VoiceKey] | None,
) -> list[NonChordTone]:
    """Return the unaccented ornaments among the notes no tension rule has spoken for.

    A candidate is not tested again. The resolution of a tension of a tension stream is a chord
    tone, since the reduction must show where the tension goes, and so is the resolution of a
    chord member, since it belongs to the harmony it falls into (ADR 0010, reading 4).
    """
    spared = {_identity(candidate.note) for candidate, _ in fates} | {
        _identity(candidate.resolving)
        for candidate, fate in fates
        if _keeps_resolution(fate)
        and (tension_streams is None or _voice_key(candidate.note) in tension_streams)
    }
    return [
        tone
        for note, neighbors in classified
        if _identity(note) not in spared
        and (tone := _unaccented_tone(note, neighbors, grid)) is not None
    ]


def _keeps_resolution(fate: NonChordTone | ColorTone | None) -> bool:
    if isinstance(fate, ColorTone):
        return fate.rule is ColorRule.CHORD_MEMBER
    return fate is not None


def _voice_key(note: SoundingNote) -> _VoiceKey:
    return (note.stream.part_number, note.stream.voice_number)


def _identity(note: SoundingNote) -> int:
    # Two voices may hold equal notes; the classification is of this one.
    return id(note)


def _ordered(tones: list[NonChordTone]) -> tuple[NonChordTone, ...]:
    return tuple(
        sorted(
            tones,
            key=lambda tone: (
                tone.from_onset,
                tone.note.onset,
                tone.note.pitch.highest_first_key(),
                _voice_key(tone.note),
            ),
        )
    )


def _ordered_colors(tones: list[ColorTone]) -> tuple[ColorTone, ...]:
    return tuple(
        sorted(
            tones,
            key=lambda tone: (
                tone.onset,
                tone.note.pitch.highest_first_key(),
                _voice_key(tone.note),
            ),
        )
    )


def _tactus_onsets(score: Score) -> tuple[Fraction, ...]:
    whole_score = TimeSpan(onset=Fraction(0), end=score.end())
    return tuple(span.onset for span in tactus_spans(score, whole_score))


def _voices_of(notes: tuple[SoundingNote, ...]) -> list[list[SoundingNote]]:
    voices: dict[tuple[int, int], list[SoundingNote]] = {}
    for note in notes:
        key = (note.stream.part_number, note.stream.voice_number)
        voices.setdefault(key, []).append(note)
    return [
        sorted(voice, key=lambda note: (note.onset, note.end, note.pitch.highest_first_key()))
        for _, voice in sorted(voices.items())
    ]


def _is_alone(note: SoundingNote, voice: list[SoundingNote]) -> bool:
    """Return whether no other note of the voice sounds at the same time."""
    return all(
        other is note or other.end <= note.onset or other.onset >= note.end for other in voice
    )


def _neighbors_of(index: int, voice: list[SoundingNote]) -> _Neighbors | None:
    """Return the adjacent notes, or None when the note or a neighbor is in a divided event."""
    note = voice[index]
    before = [other for other in voice if other.end == note.onset]
    after = [other for other in voice if other.onset == note.end]
    undivided = all(_is_alone(other, voice) for other in [note, *before, *after])
    if not undivided:
        return None
    return _Neighbors(previous=before[0] if before else None, following=after[0] if after else None)


def _is_chord_member(candidate: _Candidate, grid: _Grid, suspended: _Suspended) -> bool:
    harmony = _harmony_against(candidate.note, grid, suspended, candidate.onset)
    return _is_triad_member(candidate.note.pitch, harmony)


def _fate(
    candidate: _Candidate, grid: _Grid, suspended: _Suspended
) -> NonChordTone | ColorTone | None:
    """Return what a candidate is: a tension, a color tone, or None for a plain chord tone.

    See ADR 0010, reading 3, for the order of the tests.
    """
    if _is_six_four(grid.chord_at(candidate.onset)):
        return None
    if _is_sustained(candidate, grid):
        return _color_of(candidate, ColorRule.SUSTAINED_PITCH_CLASS)
    holds = _harmony_holds(candidate, _without_doublings(candidate, grid))
    if holds or not _forms_chord(candidate, grid, suspended):
        return _tension_of(candidate)
    return _color_of(candidate, ColorRule.CHORD_MEMBER)


def _forms_chord(candidate: _Candidate, grid: _Grid, suspended: _Suspended) -> bool:
    """Return whether the candidate makes a known chord with what sounds with it at its beat."""
    harmony = _harmony_against(candidate.note, grid, suspended, candidate.onset)
    return isinstance(identify_pitches((candidate.note.pitch, *harmony)), ChordIdentity)


def _tension_of(candidate: _Candidate) -> NonChordTone:
    return NonChordTone(
        note=candidate.note,
        kind=candidate.kind,
        from_onset=candidate.onset,
        resolution=candidate.resolving.pitch,
    )


def _color_of(candidate: _Candidate, rule: ColorRule) -> ColorTone:
    return ColorTone(note=candidate.note, rule=rule, onset=candidate.onset)


def _is_six_four(chord: ChordIdentity | None) -> bool:
    return (
        chord is not None
        and chord.inversion == SECOND_INVERSION
        and chord.quality in SIX_FOUR_QUALITIES
    )


def _is_sustained(candidate: _Candidate, grid: _Grid) -> bool:
    """Return whether one other voice sounds the pitch class at the beat and at the resolution."""
    at_onset, at_resolution = (
        _voices_sounding(candidate.note.pitch, _voice_key(candidate.note), moment, grid)
        for moment in (candidate.onset, candidate.note.end)
    )
    return bool(at_onset & at_resolution)


def _voices_sounding(
    pitch: SpelledPitch, own_voice: _VoiceKey, moment: Fraction, grid: _Grid
) -> set[_VoiceKey]:
    """Return the voices other than one sounding the class of a pitch at a moment."""
    pitch_class = pitch.pitch_class()
    return {
        _voice_key(other)
        for other in grid.sounding_at(moment)
        if _voice_key(other) != own_voice and other.pitch.pitch_class() == pitch_class
    }


def _without_doublings(candidate: _Candidate, grid: _Grid) -> _Grid:
    """Return the grid without the instruments that double the candidate and its resolution.

    A doubling is one line with density (spec 004, section 4.4), so it is not a lowest note
    that could hold the harmony under the line it doubles (ADR 0010, reading 3).
    """
    at_onset, at_resolution = (
        _voices_sounding(note.pitch, _voice_key(candidate.note), moment, grid)
        for note, moment in (
            (candidate.note, candidate.onset),
            (candidate.resolving, candidate.note.end),
        )
    )
    doublings = at_onset & at_resolution & grid.supporting
    pitched = tuple(note for note in grid.pitched if _voice_key(note) not in doublings)
    return replace(grid, pitched=pitched)


def _harmony_holds(candidate: _Candidate, grid: _Grid) -> bool:
    """Return whether the harmony of the tactus onset still holds where the note resolves.

    It is left when the lowest note is another one than at the tactus onset and either the
    resolution falls in a later tactus or the lowest note changes as the candidate resolves.
    A lowest note that arrives there as an ornament changes nothing, unless another voice
    holds its pitch class as more than an ornament (Nico, December 29, 2026).
    """
    note, resolves_at = candidate.note, candidate.note.end
    if _lowest_class(note, candidate.onset, grid) == _lowest_class(note, resolves_at, grid):
        return True
    if _arrives_only_as_ornament(_lowest(note, resolves_at, grid), resolves_at, grid):
        return True
    following_onset = grid.first_tactus_onset_after(candidate.onset)
    is_in_the_tactus = following_onset is None or resolves_at < following_onset
    return is_in_the_tactus and not _lowest_changes_at_resolution(candidate, grid)


def _arrives_only_as_ornament(note: SoundingNote | None, moment: Fraction, grid: _Grid) -> bool:
    """Return whether an ornament starts at a moment with no voice to make its pitch class count."""
    if note is None or note.onset != moment or not _is_ornament(note, grid):
        return False
    pitch_class = note.pitch.pitch_class()
    return not any(
        other.pitch.pitch_class() == pitch_class and not _is_ornament(other, grid)
        for other in grid.other_voices_at(note, moment)
    )


def _is_ornament(note: SoundingNote, grid: _Grid) -> bool:
    """Return whether a note is a passing tone, neighbor tone or anticipation where it starts."""
    neighbors = grid.neighbors.get(_identity(note))
    return neighbors is not None and _unaccented_tone(note, neighbors, grid) is not None


def _lowest_changes_at_resolution(candidate: _Candidate, grid: _Grid) -> bool:
    """Return whether another voice holds the lowest note and it changes as this one resolves."""
    note, resolves_at = candidate.note, candidate.note.end
    lowest = _lowest(note, _last_change_before(resolves_at, candidate.onset, grid), grid)
    if lowest is None or lowest.pitch.sounding_semitones() > note.pitch.sounding_semitones():
        return False
    return lowest.pitch.pitch_class() != _lowest_class(note, resolves_at, grid)


def _last_change_before(moment: Fraction, floor: Fraction, grid: _Grid) -> Fraction:
    """Return the last instant before a moment, from a floor on, at which any note changes."""
    changes = (instant for note in grid.pitched for instant in (note.onset, note.end))
    return max((instant for instant in changes if floor < instant < moment), default=floor)


def _lowest(note: SoundingNote, moment: Fraction, grid: _Grid) -> SoundingNote | None:
    """Return the lowest note of the other voices at a moment."""
    others = grid.other_voices_at(note, moment)
    return min(others, key=lambda other: other.pitch.sounding_semitones(), default=None)


def _lowest_class(note: SoundingNote, moment: Fraction, grid: _Grid) -> int | None:
    lowest = _lowest(note, moment, grid)
    return None if lowest is None else lowest.pitch.pitch_class()


def _semitones_between(first: SpelledPitch, second: SpelledPitch) -> int:
    """Return the signed distance from the first pitch up to the second, in semitones."""
    return second.sounding_semitones() - first.sounding_semitones()


def _is_step(semitones: int, grid: _Grid) -> bool:
    return 1 <= abs(semitones) <= grid.settings.maximum_melodic_step_semitones


def _unaccented_tone(note: SoundingNote, neighbors: _Neighbors, grid: _Grid) -> NonChordTone | None:
    previous, following = neighbors.previous, neighbors.following
    if previous is None or following is None or grid.is_accented(note):
        return None
    longest = grid.settings.maximum_unaccented_duration * tactus_at(grid.score, note.onset)
    if note.end - note.onset > longest:
        return None
    step_in = _semitones_between(previous.pitch, note.pitch)
    step_out = _semitones_between(note.pitch, following.pitch)
    kind = _unaccented_kind(step_in, step_out, note, grid)
    if kind is None:
        return None
    return NonChordTone(note=note, kind=kind, from_onset=note.onset, resolution=None)


def _unaccented_kind(
    step_in: int, step_out: int, note: SoundingNote, grid: _Grid
) -> NonChordToneKind | None:
    if not _is_step(step_in, grid):
        return None
    if step_out == 0:
        return _anticipation_kind(note, grid)
    if not _is_step(step_out, grid):
        return None
    return _kind_of_two_steps(step_in, step_out)


def _kind_of_two_steps(step_in: int, step_out: int) -> NonChordToneKind | None:
    if step_in * step_out > 0:
        return NonChordToneKind.PASSING
    # Opposite directions: a neighbor only when the note comes back to where it left.
    return NonChordToneKind.NEIGHBOR if step_in + step_out == 0 else None


def _anticipation_kind(note: SoundingNote, grid: _Grid) -> NonChordToneKind | None:
    """Return the anticipation kind when the repeated pitch starts at the next tactus onset."""
    is_next_tactus = grid.first_tactus_onset_after(note.onset) == note.end
    return NonChordToneKind.ANTICIPATION if is_next_tactus else None


def _suspension(
    note: SoundingNote, neighbors: _Neighbors, grid: _Grid, *, chord_prepares: bool
) -> _Candidate | None:
    following = neighbors.following
    if following is None or not _steps_down(note, following, grid):
        return None
    dissonance = _first_dissonance(note, neighbors.previous, grid)
    if dissonance is None:
        return None
    onset, prepared = dissonance
    longest = grid.settings.maximum_suspension_duration * tactus_at(grid.score, note.onset)
    if note.end > onset + longest or not _is_prepared(
        prepared, grid, chord_prepares=chord_prepares
    ):
        return None
    return _Candidate(note, following, onset, NonChordToneKind.SUSPENSION)


def _steps_down(note: SoundingNote, following: SoundingNote, grid: _Grid) -> bool:
    step = _semitones_between(note.pitch, following.pitch)
    return step < 0 and _is_step(step, grid)


def _first_dissonance(
    note: SoundingNote, previous: SoundingNote | None, grid: _Grid
) -> tuple[Fraction, SoundingNote] | None:
    """Return the first tactus onset at which the note is a dissonance it could suspend.

    A repeated note is judged at its attack, prepared by the note before it; a held note at
    every tactus onset after its attack, prepared by itself. A clash that is over before the
    note resolves and lies further from the resolution than the longest suspension is passed
    by, so that it does not hide a later one (ADR 0010, reading 2).

    Returns:
        The onset and the preparation, or None when the note is dissonant at no such onset.
    """
    repeats_previous = previous is not None and _semitones_between(previous.pitch, note.pitch) == 0
    onsets: list[tuple[Fraction, SoundingNote]] = []
    if previous is not None and repeats_previous and grid.is_accented(note):
        onsets.append((note.onset, previous))
    onsets += [(onset, note) for onset in grid.tactus_onsets_inside(note)]
    return next(
        (
            (onset, prepared)
            for onset, prepared in onsets
            if _is_dissonant_at(note, onset, grid) and not _is_passing_clash(note, onset, grid)
        ),
        None,
    )


def _is_passing_clash(note: SoundingNote, onset: Fraction, grid: _Grid) -> bool:
    """Return whether a dissonance out of reach of the resolution ends before the note does."""
    longest = grid.settings.maximum_suspension_duration * tactus_at(grid.score, note.onset)
    if note.end <= onset + longest:
        return False
    changes = {other.onset for other in grid.notes if onset < other.onset < note.end}
    changes |= {other.end for other in grid.notes if onset < other.end < note.end}
    return not all(_is_dissonant_at(note, moment, grid) for moment in changes)


def _is_prepared(prepared: SoundingNote, grid: _Grid, *, chord_prepares: bool) -> bool:
    """Return whether the preparation is consonant or, if allowed, a member of a chord."""
    if not _is_dissonant_at(prepared, prepared.onset, grid):
        return True
    return chord_prepares and grid.chord_at(prepared.onset) is not None


def _appoggiatura(
    note: SoundingNote, neighbors: _Neighbors, grid: _Grid, suspended: _Suspended
) -> _Candidate | None:
    following = neighbors.following
    if following is None or not grid.is_accented(note):
        return None
    step = _semitones_between(note.pitch, following.pitch)
    longest = grid.settings.maximum_appoggiatura_duration * tactus_at(grid.score, note.onset)
    if not _is_step(step, grid) or note.end > note.onset + longest:
        return None
    harmony = _harmony_against(note, grid, suspended, note.onset)
    if not _clashes(note.pitch, harmony) or _is_triad_member(note.pitch, harmony):
        return None
    return _Candidate(note, following, note.onset, NonChordToneKind.APPOGGIATURA)


def _harmony_against(
    note: SoundingNote, grid: _Grid, suspended: _Suspended, moment: Fraction
) -> tuple[SpelledPitch, ...]:
    """Return the other pitches sounding at a moment, suspensions read as resolved."""
    pitches: list[SpelledPitch] = []
    for other in grid.sounding_at(moment):
        if other is note:
            continue
        tone = suspended.get(_identity(other))
        is_resolved = tone is not None and tone.from_onset <= moment
        pitches.append((tone.resolution if is_resolved and tone else None) or other.pitch)
    return tuple(pitches)


def _is_triad_member(pitch: SpelledPitch, harmony: tuple[SpelledPitch, ...]) -> bool:
    """Return whether the pitch is the root, third or fifth of the chord it forms.

    Dissonance between two voices is mutual, so without this the chord member beside a
    dissonance would be read as the dissonance (ADR 0010, reading 2).
    """
    reading = identify_pitches((pitch, *harmony))
    if not isinstance(reading, ChordIdentity):
        return False
    letters = STEP_NAMES.index(pitch.step) - STEP_NAMES.index(reading.root.step)
    return letters % len(STEP_NAMES) in TRIAD_MEMBER_LETTERS


def _is_dissonant_at(note: SoundingNote, moment: Fraction, grid: _Grid) -> bool:
    """Return whether the note forms a dissonance with a pitch sounding at the moment."""
    others = tuple(
        other.pitch
        for other in grid.notes
        if other is not note and other.onset <= moment < other.end
    )
    return _clashes(note.pitch, others)


def _clashes(pitch: SpelledPitch, others: tuple[SpelledPitch, ...]) -> bool:
    """Return whether a pitch is dissonant against other pitches sounding with it."""
    if not others:
        return False
    lowest = min(other.sounding_semitones() for other in (pitch, *others))
    above_bass = (pitch.sounding_semitones() - lowest) % SEMITONES_PER_OCTAVE
    if above_bass in DISSONANT_ABOVE_BASS_INTERVAL_CLASSES:
        return True
    return any(
        abs(_semitones_between(other, pitch)) % SEMITONES_PER_OCTAVE in DISSONANT_INTERVAL_CLASSES
        for other in others
    )
