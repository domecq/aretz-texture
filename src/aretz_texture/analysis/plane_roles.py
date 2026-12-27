"""Plane roles of a phrase of more than four planes (spec 004, section 4.3; ADR 0009).

Part names are read only as evidence of timbre and of who carries the chorale melody: they
never form, split or join planes, which spec 002 has already identified.
"""

from fractions import Fraction
from typing import NamedTuple

from aretz_texture.analysis.attacks import Attack, mean_register, voice_attacks
from aretz_texture.analysis.doublings import coinciding_attack_proportion
from aretz_texture.analysis.metric_grid import tactus_spans
from aretz_texture.analysis.settings import PlaneRoleSettings
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.core.score import Score
from aretz_texture.core.texture import (
    DOUBLABLE_ROLES,
    Phrase,
    PhraseRoles,
    PlaneAssignment,
    PlaneRole,
    RoleRule,
    StreamReference,
    TexturalConfiguration,
    TimeSpan,
)

ROMAN_PART_NUMBERS = {"i": 1, "ii": 2, "iii": 3, "iv": 4}


class PartName(NamedTuple):
    """A part name as the role rules read it: its first word and the number after it."""

    key: str
    number: int | None


class _Plane(NamedTuple):
    """A plane of the phrase with its streams split by what their names say."""

    number: int
    sounding: tuple[StreamReference, ...]  # streams that are not percussion
    percussion: tuple[StreamReference, ...]


type _NoteOrder = tuple[Fraction, Fraction, tuple[int, int]]  # onset, end and pitch
type _Found = tuple[PlaneRole, RoleRule, int | None]  # role, rule and doubled plane number


def normalized_name(name: str | None) -> PartName:
    """Read a part name: lower case, no dots, first word, and a digit or Roman number after it.

    Args:
        name: The name of a part as written in the source, or none.

    Returns:
        The key and the number: "Soprano I" is soprano 1, "Violino II" is violino 2.
    """
    words = (name or "").lower().replace(".", "").split()
    if not words:
        return PartName("", None)
    word = words[1] if len(words) > 1 else ""
    number = int(word) if word.isdecimal() else ROMAN_PART_NUMBERS.get(word)
    return PartName(words[0], number)


def assign_plane_roles(
    score: Score,
    phrase: Phrase,
    planes: tuple[TexturalConfiguration, ...],
    settings: PlaneRoleSettings,
) -> PhraseRoles:
    """Give every plane of a phrase a role, by part names and then by what it plays.

    Args:
        score: The score holding the parts.
        phrase: The phrase.
        planes: The leaves of its configuration, highest register first.
        settings: The name sets and thresholds of the rules.

    Returns:
        One assignment per plane, the melody stream and the instrumental stretches.
    """
    split = tuple(
        _split(number, plane, settings.percussion_names)
        for number, plane in enumerate(planes, start=1)
    )
    ranked = _by_register(score, phrase, split)
    melody, melody_stream = _melody_plane(ranked, settings)
    found = _lead_roles(ranked, melody, melody_stream, settings)
    kept = {
        plane.number: _kept_streams(plane, found[plane.number], settings)
        for plane in split
        if plane.number in found
    }
    doublable = {
        number: _attacks_of(score, phrase, streams)
        for number, streams in kept.items()
        if found[number][0] in DOUBLABLE_ROLES
    }
    for plane in split:
        if plane.number not in found:
            found[plane.number] = _other_role(score, phrase, plane, doublable, settings)
    assignments = tuple(
        _assignment(plane, found[plane.number], kept.get(plane.number, ())) for plane in split
    )
    return PhraseRoles(
        planes=assignments,
        melody_stream=melody_stream,
        instrumental_stretches=_stretches_of(score, phrase, assignments, split, settings),
    )


def instrumental_stretches(
    score: Score,
    phrase: Phrase,
    silent_groups: tuple[tuple[StreamReference, ...], ...],
    instrument_streams: tuple[StreamReference, ...],
    minimum_tactus_spans: int,
) -> tuple[TimeSpan, ...]:
    """Return the stretches of a phrase where a lead line is silent while instruments attack.

    Args:
        score: The score.
        phrase: The phrase.
        silent_groups: The kept streams of the melody plane and those of the bass plane; a
            group is silent where none of its notes sounds.
        instrument_streams: Every stream that is neither sung nor percussion: a voice that
            enters before the soprano makes no instrumental stretch.
        minimum_tactus_spans: Whole tactus spans a silence must cover.

    Returns:
        The stretches of both groups, joined where they touch or overlap, in order.
    """
    attacks = [
        attack.onset
        for stream in instrument_streams
        for attack in voice_attacks(score, stream, phrase.span)
    ]
    grid = tactus_spans(score, phrase.span)
    silences = [
        silence
        for group in silent_groups
        for silence in _silences(score, phrase, group)
        if any(silence.onset <= onset < silence.end for onset in attacks)
        and sum(silence.contains(span) for span in grid) >= minimum_tactus_spans
    ]
    return _joined(silences)


def _split(number: int, plane: TexturalConfiguration, percussion: frozenset[str]) -> _Plane:
    is_percussion = [normalized_name(s.part_name).key in percussion for s in plane.streams]
    return _Plane(
        number,
        tuple(s for s, drum in zip(plane.streams, is_percussion, strict=True) if not drum),
        tuple(s for s, drum in zip(plane.streams, is_percussion, strict=True) if drum),
    )


def _by_register(score: Score, phrase: Phrase, planes: tuple[_Plane, ...]) -> tuple[_Plane, ...]:
    """Order the planes from the highest by `register_order_key` of their sounding streams."""
    return tuple(
        sorted(
            planes,
            key=lambda plane: register_order_key(
                score, plane.sounding or plane.percussion, phrase.span
            ),
        )
    )


def register_order_key(
    score: Score, streams: tuple[StreamReference, ...], span: TimeSpan
) -> tuple[Fraction, list[tuple[str, int]], list[_NoteOrder]]:
    """Return the sort key that orders planes from the highest register.

    Ties of register are broken by part names, then by notes, never by part number, which is
    only presentation: it would let the order of the parts decide which plane is the melody
    or the bass (ADR 0009; spec 004, criterion 30).

    Args:
        score: The score holding the streams.
        streams: The notated voices of one plane.
        span: The time over which the register is taken.

    Returns:
        The key: the higher the register, the smaller.
    """
    names = sorted((stream.part_name or "", stream.voice_number) for stream in streams)
    notes = sorted(
        (note.onset, note.end, note.pitch.highest_first_key())
        for stream in streams
        for note in sounding_notes(score, stream, span)
    )
    return -mean_register(score, streams, span), names, notes


def _named(plane: _Plane, names: frozenset[str]) -> tuple[StreamReference, ...]:
    return tuple(s for s in plane.sounding if normalized_name(s.part_name).key in names)


def _vocal_names(settings: PlaneRoleSettings) -> frozenset[str]:
    return settings.soprano_names | settings.bass_names | settings.inner_vocal_names


def _melody_plane(
    planes: tuple[_Plane, ...], settings: PlaneRoleSettings
) -> tuple[int | None, StreamReference | None]:
    """Return the plane of the vocal soprano with the lowest number, else the highest plane.

    The planes are given from the highest register.
    """
    sopranos = [
        (normalized_name(stream.part_name).number or 1, rank, plane.number, stream)
        for rank, plane in enumerate(planes)
        for stream in _named(plane, settings.soprano_names)
    ]
    if sopranos:
        _, _, number, stream = min(sopranos, key=lambda found: found[:2])
        return number, stream
    return next((plane.number for plane in planes if plane.sounding), None), None


def _bass_plane(
    planes: tuple[_Plane, ...], melody: int | None, settings: PlaneRoleSettings
) -> tuple[int, RoleRule] | None:
    candidates = [plane for plane in planes if plane.sounding and plane.number != melody]
    for names, rule in (
        (settings.bass_names, RoleRule.VOCAL_BASS),
        (settings.continuo_names, RoleRule.CONTINUO),
    ):
        for plane in candidates:
            if _named(plane, names):
                return plane.number, rule
    return (candidates[-1].number, RoleRule.LOWEST_PLANE) if candidates else None


def _lead_roles(
    planes: tuple[_Plane, ...],
    melody: int | None,
    melody_stream: StreamReference | None,
    settings: PlaneRoleSettings,
) -> dict[int, _Found]:
    """Return the roles that names decide alone: percussion, melody, bass and vocal lines."""
    found: dict[int, _Found] = {
        plane.number: (PlaneRole.PERCUSSION, RoleRule.PERCUSSION_INSTRUMENT, None)
        for plane in planes
        if not plane.sounding
    }
    if melody is not None:
        rule = RoleRule.HIGHEST_PLANE if melody_stream is None else RoleRule.VOCAL_SOPRANO
        found[melody] = (PlaneRole.MELODY, rule, None)
    bass = _bass_plane(planes, melody, settings)
    if bass is not None:
        found[bass[0]] = (PlaneRole.BASS, bass[1], None)
    for plane in planes:
        if plane.number not in found and _named(plane, _vocal_names(settings)):
            found[plane.number] = (PlaneRole.INNER_LINE, RoleRule.VOCAL_LINE, None)
    return found


def _kept_streams(
    plane: _Plane, found: _Found, settings: PlaneRoleSettings
) -> tuple[StreamReference, ...]:
    role, rule, _ = found
    # A continuo doubling the vocal bass is the actual bass (spec 003, section 3.4).
    if role is PlaneRole.BASS or rule is RoleRule.HIGHEST_PLANE:
        return plane.sounding
    if role in DOUBLABLE_ROLES:
        return _named(plane, _vocal_names(settings))
    return ()


def _other_role(
    score: Score,
    phrase: Phrase,
    plane: _Plane,
    doublable: dict[int, tuple[Attack, ...]],
    settings: PlaneRoleSettings,
) -> _Found:
    """Return pedal, doubling or harmonic filler for an instrumental plane."""
    if _is_pedal(score, phrase, plane, settings.minimum_pedal_coverage):
        return PlaneRole.PEDAL, RoleRule.SINGLE_PITCH_CLASS, None
    attacks = _attacks_of(score, phrase, plane.sounding)
    proportions = [
        (coinciding_attack_proportion(attacks, kept_attacks), -number)
        for number, kept_attacks in doublable.items()
    ]
    best, negated_number = max(proportions, default=(Fraction(0), 0))
    if best >= settings.minimum_phrase_doubling_proportion:
        return PlaneRole.DOUBLING, RoleRule.PHRASE_DOUBLING, -negated_number
    return PlaneRole.HARMONIC_FILLER, RoleRule.INSTRUMENTAL_PLANE, None


def _is_pedal(score: Score, phrase: Phrase, plane: _Plane, coverage: Fraction) -> bool:
    notes = [
        note for stream in plane.sounding for note in sounding_notes(score, stream, phrase.span)
    ]
    if len({note.pitch.pitch_class() for note in notes}) != 1:
        return False
    sounded = _joined([TimeSpan(onset=note.onset, end=note.end) for note in notes])
    length = sum((span.end - span.onset for span in sounded), Fraction(0))
    return length >= coverage * (phrase.span.end - phrase.span.onset)


def _attacks_of(
    score: Score, phrase: Phrase, streams: tuple[StreamReference, ...]
) -> tuple[Attack, ...]:
    """Return the attacks of several streams as one succession: one attack per onset."""
    pitches_at: dict[Fraction, Attack] = {}
    for stream in streams:
        for attack in voice_attacks(score, stream, phrase.span):
            earlier = pitches_at.get(attack.onset)
            pitches = attack.pitches if earlier is None else earlier.pitches + attack.pitches
            pitches_at[attack.onset] = attack.model_copy(update={"pitches": pitches})
    return tuple(pitches_at[onset] for onset in sorted(pitches_at))


def _stretches_of(
    score: Score,
    phrase: Phrase,
    assignments: tuple[PlaneAssignment, ...],
    planes: tuple[_Plane, ...],
    settings: PlaneRoleSettings,
) -> tuple[TimeSpan, ...]:
    return instrumental_stretches(
        score,
        phrase,
        tuple(
            plane.kept_streams
            for plane in assignments
            if plane.role in (PlaneRole.MELODY, PlaneRole.BASS)
        ),
        tuple(
            stream
            for plane in planes
            for stream in plane.sounding
            if normalized_name(stream.part_name).key not in _vocal_names(settings)
        ),
        settings.minimum_instrumental_stretch,
    )


def _silences(score: Score, phrase: Phrase, streams: tuple[StreamReference, ...]) -> list[TimeSpan]:
    """Return the maximal spans of the phrase in which no note of the streams sounds."""
    sounded = _joined(
        [
            TimeSpan(onset=note.onset, end=note.end)
            for stream in streams
            for note in sounding_notes(score, stream, phrase.span)
        ]
    )
    starts = [phrase.span.onset, *(span.end for span in sounded)]
    ends = [*(span.onset for span in sounded), phrase.span.end]
    return [
        TimeSpan(onset=onset, end=end)
        for onset, end in zip(starts, ends, strict=True)
        if onset < end
    ]


def _joined(spans: list[TimeSpan]) -> tuple[TimeSpan, ...]:
    joined: list[TimeSpan] = []
    for span in sorted(spans, key=lambda span: (span.onset, span.end)):
        if joined and span.onset <= joined[-1].end:
            end = max(joined[-1].end, span.end)
            joined[-1] = TimeSpan(onset=joined[-1].onset, end=end)
        else:
            joined.append(span)
    return tuple(joined)


def _assignment(plane: _Plane, found: _Found, kept: tuple[StreamReference, ...]) -> PlaneAssignment:
    role, rule, doubled = found
    names = " and ".join(stream.label() for stream in (*plane.sounding, *plane.percussion))
    return PlaneAssignment(
        plane_number=plane.number,
        role=role,
        rule=rule,
        kept_streams=kept,
        percussion_streams=plane.percussion,
        doubled_plane_number=doubled,
        explanation=f"{names} is the {role} by {rule.value.replace('_', ' ')}.",
    )
