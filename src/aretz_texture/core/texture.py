"""Textural configurations: Fessel's tree of planes with five binary features (ADR 0004)."""

from enum import StrEnum
from fractions import Fraction
from itertools import pairwise
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

MINIMUM_PLANES_OF_A_PLUS_P_CONFIGURATION = 2  # a plane is only distinguished from another


class TimeSpan(BaseModel):
    """A stretch of the score, in quarter lengths from the start of the first bar."""

    model_config = ConfigDict(frozen=True)

    onset: Fraction
    end: Fraction  # greater than onset

    @model_validator(mode="after")
    def _check_onset_is_before_end(self) -> Self:
        if self.onset >= self.end:
            message = f"a span must end after its onset, got {self.onset} to {self.end}"
            raise ValueError(message)
        return self

    def contains(self, other: "TimeSpan") -> bool:
        """Return whether the other span lies inside this one, borders included."""
        return self.onset <= other.onset and other.end <= self.end


class StreamReference(BaseModel):
    """One notated voice of one part, the unit the textural analysis groups into planes."""

    model_config = ConfigDict(frozen=True)

    part_number: int  # 1 based, score order
    voice_number: int  # 1 based notated voice of that part
    part_name: str | None  # as in the source; shown in the labels of the schema

    def label(self) -> str:
        """Return the label of the schema, such as "Soprano (part 1, voice 1)"."""
        name = "unnamed" if self.part_name is None else self.part_name
        return f"{name} (part {self.part_number}, voice {self.voice_number})"


class TexturalFeature(StrEnum):
    """The five binary textural features of Fessel (1996, p. 79), by their letter."""

    PLANES = "P"
    HOMOGENEITY = "H"
    LINEARITY = "L"
    ACCENT_COINCIDENCE = "C"
    ATTACK_DIVERGENCE = "D"


class DecisionRule(StrEnum):
    """The rule or factor that decided the value of a feature (spec 002, section 3.6)."""

    PLANE_COUNT = "plane_count"  # P from the number of planes below the node
    SINGLE_METER_AND_KEY = "single_meter_and_key"  # H, provisional rule
    ASSUMED_OUTSIDE_CONDITIONS = "assumed_outside_conditions"  # H outside its conditions
    SHARED_METER = "shared_meter"  # C at +P nodes, provisional rule
    SIMULTANEITY_CONDITIONS = "simultaneity_conditions"  # L at -P nodes
    ATTACKS_WITHIN_TACTUS = "attacks_within_tactus"  # D measured
    RESTRICTION_2 = "restriction_2"  # -P implies +H (Fessel 1996, p. 84)
    RESTRICTION_3 = "restriction_3"  # -C implies +P, so -P is +C
    RESTRICTION_4 = "restriction_4"  # L unspecified at +P
    RESTRICTION_5 = "restriction_5"  # +L implies -D


class FeatureDecision(BaseModel):
    """The value of one feature at one node, with the rule that decided it."""

    model_config = ConfigDict(frozen=True)

    value: bool | None  # True is +, False is -, None is unspecified (only L, at +P)
    rule: DecisionRule
    explanation: str  # one sentence for a musician, with bars and tactus spans


class TexturalFeatures(BaseModel):
    """The five decisions of a configuration, bound by the cooccurrence restrictions."""

    model_config = ConfigDict(frozen=True)

    planes: FeatureDecision
    homogeneity: FeatureDecision
    linearity: FeatureDecision
    accent_coincidence: FeatureDecision
    attack_divergence: FeatureDecision

    @model_validator(mode="after")
    def _check_only_linearity_is_unspecified(self) -> Self:
        specified = {
            TexturalFeature.PLANES: self.planes,
            TexturalFeature.HOMOGENEITY: self.homogeneity,
            TexturalFeature.ACCENT_COINCIDENCE: self.accent_coincidence,
            TexturalFeature.ATTACK_DIVERGENCE: self.attack_divergence,
        }
        for feature, feature_decision in specified.items():
            if feature_decision.value is None:
                message = f"only linearity may be unspecified, {feature} is"
                raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_cooccurrence_restrictions(self) -> Self:
        # Fessel 1996, pp. 84 and 85. Restrictions 1 (-H implies +P) and 2 (-P implies +H)
        # are contrapositives, so one check covers both (spec 002, section 6).
        planes = self.planes.value
        if self.homogeneity.value is False and not planes:
            message = "restrictions 1 and 2: -H needs +P, and -P needs +H"
            raise ValueError(message)
        if self.accent_coincidence.value is False and not planes:
            message = "restriction 3: -C needs +P"
            raise ValueError(message)
        if (self.linearity.value is None) != bool(planes):
            message = "restriction 4: L is specified if and only if the configuration is -P"
            raise ValueError(message)
        if self.linearity.value and self.attack_divergence.value:
            message = "restriction 5: +L needs -D"
            raise ValueError(message)
        return self


class TexturalConfiguration(BaseModel):
    """A node of the tree: a `+P` configuration over its planes, or a `-P` leaf of streams."""

    model_config = ConfigDict(frozen=True)

    span: TimeSpan
    features: TexturalFeatures
    children: tuple["TexturalConfiguration", ...]  # the planes below; empty exactly at -P
    streams: tuple[StreamReference, ...]  # only at -P: the notated voices it groups

    @model_validator(mode="after")
    def _check_children_agree_with_planes(self) -> Self:
        # Project, following the tree of Fessel 1996, pp. 83 and 84.
        child_count = len(self.children)
        if self.features.planes.value:
            if child_count < MINIMUM_PLANES_OF_A_PLUS_P_CONFIGURATION:
                message = f"a +P configuration needs at least two children, got {child_count}"
                raise ValueError(message)
            if self.streams:
                message = "a +P configuration has no streams of its own"
                raise ValueError(message)
        else:
            if self.children:
                message = "a -P configuration has no children"
                raise ValueError(message)
            if not self.streams:
                message = "a -P configuration needs at least one stream"
                raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_children_spans_are_inside(self) -> Self:
        for child in self.children:
            if not self.span.contains(child.span):
                message = f"a child span {child.span} is outside the parent span {self.span}"
                raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_no_stream_is_in_two_leaves(self) -> Self:
        # Stream segregation is out of scope, so a notated voice is in one leaf only.
        seen: set[tuple[int, int]] = set()
        for leaf in self.leaves():
            for stream in leaf.streams:
                key = (stream.part_number, stream.voice_number)
                if key in seen:
                    message = f"part {key[0]}, voice {key[1]} is in two leaves"
                    raise ValueError(message)
                seen.add(key)
        return self

    def leaves(self) -> tuple["TexturalConfiguration", ...]:
        """Return the `-P` nodes below this one, in order; a leaf returns itself."""
        if not self.children:
            return (self,)
        return tuple(leaf for child in self.children for leaf in child.leaves())

    def density(self) -> int:
        """Return the number of streams of a `-P` node; a `+P` node has none of its own."""
        return len(self.streams)


class PhraseClosing(StrEnum):
    """What ends a phrase."""

    FERMATA = "fermata"  # ends at a fermata end cluster
    SCORE_END = "score_end"  # the music after the last fermata
    NO_FERMATAS = "no_fermatas"  # the whole score, which has no fermata


class Phrase(BaseModel):
    """The local domain over which one textural configuration is computed (ADR 0005)."""

    model_config = ConfigDict(frozen=True)

    number: int  # 1 based
    span: TimeSpan
    first_bar_number: int  # the bar containing the onset, as shown in the score
    last_bar_number: int  # the bar containing the last moment before the end
    closing: PhraseClosing


class PlaneRole(StrEnum):
    """The function of one plane in one phrase (spec 004, ADR 0009)."""

    MELODY = "melody"  # gives the soprano
    BASS = "bass"  # gives the bass
    INNER_LINE = "inner line"  # a vocal line other than melody and bass
    DOUBLING = "doubling"  # an instrument doubling a kept plane in this phrase
    HARMONIC_FILLER = "harmonic filler"  # an instrument adding or reinforcing harmony
    PEDAL = "pedal"  # an instrument holding one pitch class through the phrase
    PERCUSSION = "percussion"  # timpani: never counts for the harmony


class RoleRule(StrEnum):
    """The rule that assigned a plane its role (spec 004, section 4.3)."""

    REGISTER_ORDER = "register_order"  # at most four planes: spec 003 order
    VOCAL_SOPRANO = "vocal_soprano"
    HIGHEST_PLANE = "highest_plane"  # fallback; 004a refuses it
    VOCAL_BASS = "vocal_bass"
    CONTINUO = "continuo"
    LOWEST_PLANE = "lowest_plane"  # fallback; 004a refuses it
    VOCAL_LINE = "vocal_line"
    PERCUSSION_INSTRUMENT = "percussion_instrument"
    SINGLE_PITCH_CLASS = "single_pitch_class"
    PHRASE_DOUBLING = "phrase_doubling"
    INSTRUMENTAL_PLANE = "instrumental_plane"


class PlaneAssignment(BaseModel):
    """The role of one plane and which of its streams count for the harmony."""

    model_config = ConfigDict(frozen=True)

    plane_number: int  # as in spec 002: 1 is the highest plane of the phrase
    role: PlaneRole
    rule: RoleRule
    kept_streams: tuple[StreamReference, ...]  # streams whose notes count in full
    percussion_streams: tuple[StreamReference, ...] = ()  # streams that never count
    doubled_plane_number: int | None = None  # only for DOUBLING: the kept plane it doubles
    explanation: str  # one sentence for a musician, naming the streams


# Roles of the planes that another plane can double (spec 004, section 4.2).
DOUBLABLE_ROLES = frozenset({PlaneRole.MELODY, PlaneRole.BASS, PlaneRole.INNER_LINE})


class PhraseRoles(BaseModel):
    """The roles of the planes of one phrase."""

    model_config = ConfigDict(frozen=True)

    planes: tuple[PlaneAssignment, ...]  # one per leaf, by plane number
    melody_stream: StreamReference | None = None  # the vocal soprano; none by register
    instrumental_stretches: tuple[TimeSpan, ...] = ()  # empty by register

    @model_validator(mode="after")
    def _check_melody_and_bass_are_single(self) -> Self:
        roles = [plane.role for plane in self.planes]
        sounding = sum(role is not PlaneRole.PERCUSSION for role in roles)
        if roles.count(PlaneRole.MELODY) != min(sounding, 1):
            message = "a phrase with a plane that is not percussion needs exactly one melody"
            raise ValueError(message)
        if roles.count(PlaneRole.BASS) != int(sounding >= MINIMUM_PLANES_OF_A_PLUS_P_CONFIGURATION):
            message = "a phrase with two planes that are not percussion needs exactly one bass"
            raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _check_doublings_name_a_doublable_plane(self) -> Self:
        role_of = {plane.plane_number: plane.role for plane in self.planes}
        for plane in self.planes:
            doubled = plane.doubled_plane_number
            if (plane.role is PlaneRole.DOUBLING) != (doubled is not None):
                message = "a doubled plane number is given exactly for a doubling"
                raise ValueError(message)
            if doubled is not None and role_of.get(doubled) not in DOUBLABLE_ROLES:
                message = f"plane {doubled} is not a melody, bass or inner line to double"
                raise ValueError(message)
        return self


def register_roles(configuration: TexturalConfiguration) -> PhraseRoles:
    """Return the roles of a phrase by register alone, as spec 003 voices it (ADR 0009).

    Plane 1 is the melody, the last plane the bass and the others inner lines; every stream
    is kept.

    Args:
        configuration: The configuration of the phrase; its leaves are in register order.

    Returns:
        One assignment per leaf, all by `REGISTER_ORDER`.
    """
    leaves = configuration.leaves()
    return PhraseRoles(
        planes=tuple(
            _register_assignment(number, leaf.streams, len(leaves))
            for number, leaf in enumerate(leaves, start=1)
        )
    )


def _register_assignment(
    number: int, streams: tuple[StreamReference, ...], plane_count: int
) -> PlaneAssignment:
    if number == 1:
        role = PlaneRole.MELODY
    elif number == plane_count:
        role = PlaneRole.BASS
    else:
        role = PlaneRole.INNER_LINE
    names = " and ".join(stream.label() for stream in streams)
    return PlaneAssignment(
        plane_number=number,
        role=role,
        rule=RoleRule.REGISTER_ORDER,
        kept_streams=streams,
        explanation=f"{names} is the {role} by register order.",
    )


class PhraseTexture(BaseModel):
    """A phrase with its textural configuration and the roles of its planes."""

    model_config = ConfigDict(frozen=True)

    phrase: Phrase
    configuration: TexturalConfiguration  # its span equals the span of the phrase
    roles: PhraseRoles

    @model_validator(mode="after")
    def _check_roles_match_the_leaves(self) -> Self:
        leaves = self.configuration.leaves()
        numbers = [plane.plane_number for plane in self.roles.planes]
        if numbers != list(range(1, len(leaves) + 1)):
            message = "a phrase needs one role per plane, numbered 1 to the plane count"
            raise ValueError(message)
        for plane, leaf in zip(self.roles.planes, leaves, strict=True):
            _check_streams_of(plane, leaf.streams)
        self._check_melody_stream()
        if not all(self.phrase.span.contains(span) for span in self.roles.instrumental_stretches):
            message = "an instrumental stretch lies outside the phrase"
            raise ValueError(message)
        return self

    def _check_melody_stream(self) -> None:
        stream = self.roles.melody_stream
        if stream is None:
            return
        leaves = self.configuration.leaves()
        for plane, leaf in zip(self.roles.planes, leaves, strict=True):
            if plane.role is PlaneRole.MELODY and stream in leaf.streams:
                return
        message = "the melody stream must be a stream of the melody plane"
        raise ValueError(message)


def _check_streams_of(plane: PlaneAssignment, streams: tuple[StreamReference, ...]) -> None:
    kept, percussion = set(plane.kept_streams), set(plane.percussion_streams)
    if not (kept | percussion) <= set(streams):
        message = f"plane {plane.plane_number} names a stream it does not hold"
        raise ValueError(message)
    if kept & percussion:
        message = f"plane {plane.plane_number} keeps a percussion stream"
        raise ValueError(message)


class TexturalAnalysis(BaseModel):
    """The textural configurations of every phrase of a score."""

    model_config = ConfigDict(frozen=True)

    phrases: tuple[PhraseTexture, ...]  # numbered from 1, contiguous, covering the score

    @model_validator(mode="after")
    def _check_phrases_tile_the_score(self) -> Self:
        for expected_number, phrase_texture in enumerate(self.phrases, start=1):
            if phrase_texture.phrase.number != expected_number:
                message = f"phrase {expected_number} is numbered {phrase_texture.phrase.number}"
                raise ValueError(message)
            if phrase_texture.configuration.span != phrase_texture.phrase.span:
                message = f"the configuration of phrase {expected_number} spans another stretch"
                raise ValueError(message)
        if self.phrases and self.phrases[0].phrase.span.onset != 0:
            message = "the first phrase must start at 0"
            raise ValueError(message)
        for previous, following in pairwise(self.phrases):
            if following.phrase.span.onset != previous.phrase.span.end:
                message = f"phrase {following.phrase.number} does not start where the previous ends"
                raise ValueError(message)
        return self
