"""Typed settings of the textural analysis: every threshold with its unit and musical meaning.

Called settings, never configuration, so that "configuration" always means Fessel's textural
configuration. Defaults are provisional and change only through spec 002 or an ADR (ADR 0005).
"""

from fractions import Fraction
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Bounds checked when settings are built, the configuration boundary of AGENTS.md: an out of
# range threshold would otherwise change the analysis silently (a proportion above 1 fuses
# nothing, one of 0 fuses every voice, even voices without attacks).
type Proportion = Annotated[Fraction, Field(gt=0, le=1)]
type PositiveCount = Annotated[int, Field(ge=1)]
type IntervalClass = Annotated[int, Field(ge=0, le=11)]


class PhraseSegmentationSettings(BaseModel):
    """Settings of the segmentation of a score into phrases by fermatas."""

    model_config = ConfigDict(frozen=True)

    # Notated voices. How many notated voices must carry a fermata in a cluster for it
    # to end a phrase; 1 means any voice, so a missing fermata in other parts is harmless.
    minimum_fermata_voices: PositiveCount = 1


class DoublingSettings(BaseModel):
    """Settings of the fusion of doublings."""

    model_config = ConfigDict(frozen=True)

    # Ratio from 0 to 1. Share of the attacks of the voice with fewer attacks that must
    # fall at the same onset as an attack of the other voice, with a common pitch class,
    # for the two voices to be heard as one line with density (Fessel 2000, p. 87).
    minimum_coinciding_attack_proportion: Proportion = Fraction(9, 10)
    # Ratio from 0 to 1. Fewest attacks, as a share of those of the denser voice, that the
    # sparser one must have for the two to fuse, so that a held voice is not heard as one
    # line with a figuration that happens to strike with it (issue #22).
    minimum_attack_count_ratio: Proportion = Fraction(1, 2)


class FeatureSettings(BaseModel):
    """Settings of the decisions of the textural features."""

    model_config = ConfigDict(frozen=True)

    # Interval classes in semitones modulo the octave at which simultaneous pitches of one
    # plane can still form one voice: unison and octave (0), fourth and fifth (5, 7), thirds
    # (3, 4) and sixths (8, 9), after Fessel's scale of closeness (1996, p. 81) and his
    # registral spacing of a line (2000, p. 86).
    linear_interval_classes: frozenset[IntervalClass] = frozenset({0, 3, 4, 5, 7, 8, 9})
    # Ratio from 0 to 1. Share of the steps between successive attack points of a plane,
    # where it has simultaneous pitches other than unison and octave, at which all its
    # pitches move in the same direction; Fessel 2000 (p. 86) asks that the parallelism
    # be relatively constant.
    minimum_parallel_motion_proportion: Proportion = Fraction(9, 10)
    # Ratio from 0 to 1. Share of the attack points of a plane at which the conditions of
    # linearity must hold for the plane to be +L; 1 is Fessel's necessary condition.
    minimum_linear_attack_proportion: Proportion = Fraction(1)
    # Tactus spans. How many tactus spans with diverging attacks make a configuration +D.
    minimum_divergent_tactus_spans: PositiveCount = 1


class NonChordToneSettings(BaseModel):
    """Settings of the classification of non chord tones (spec 003, ADR 0007, readings 4 to 6)."""

    model_config = ConfigDict(frozen=True)

    # Ratio of the tactus, from 0 to 1. Longest a passing tone, neighbor tone or anticipation
    # may last; longer unaccented notes are heard as chord tones. 1/2 is an eighth in 4/4.
    maximum_unaccented_duration: Proportion = Fraction(1, 2)
    # Ratio of the tactus, from 0 to 1. Longest a suspension may sound after the tactus
    # onset before its resolution; a later resolution makes it a chord tone.
    maximum_suspension_duration: Proportion = Fraction(1)
    # Semitones, from 1 to 3. Largest melodic interval heard as a step; 2 keeps the
    # augmented second (3 semitones) a leap.
    maximum_melodic_step_semitones: Annotated[int, Field(ge=1, le=3)] = 2
    # Ratio of the tactus, greater than 0 and at most 1. Shortest time a pitch class played by
    # a supporting stream (an instrument that carries neither the melody, nor the bass, nor a
    # vocal line) must sound inside one tactus, in that stream and as a chord tone of the kept
    # streams together, for it to count in the harmony; a shorter one counts only when it doubles a
    # pitch class of the kept streams or acts as a chord seventh resolving down by step. 1 is a
    # quarter in 4/4 (ADR 0009).
    minimum_supporting_chord_tone_duration: Proportion = Fraction(1)
    # Ratio of the tactus, from 0 to 1. Longest an appoggiatura (an unprepared dissonance
    # attacked on a tactus onset) may sound before it resolves by step; a longer one stays a
    # chord tone. 1/2 is an eighth in 4/4 (ADR 0010).
    maximum_appoggiatura_duration: Proportion = Fraction(1, 2)
    # Ratio of the tactus, from 0 to 1. Shortest time a pitch class must sound without a gap
    # from a tactus onset, carried by two or more streams, for its notes there to be chord
    # tones (color) and not ornaments. 1/2 is an eighth in 4/4 (ADR 0010).
    minimum_sustained_pitch_class_duration: Proportion = Fraction(1, 2)


# Probe tone ratings of Krumhansl and Kessler (1982), from the tonic up by semitone, as exact
# decimal fractions so that no float enters the analysis.
KRUMHANSL_KESSLER_MAJOR = tuple(
    Fraction(rating)
    for rating in (
        "6.35",
        "2.23",
        "3.48",
        "2.33",
        "4.38",
        "4.09",
        "2.52",
        "5.19",
        "2.39",
        "3.66",
        "2.29",
        "2.88",
    )
)
KRUMHANSL_KESSLER_MINOR = tuple(
    Fraction(rating)
    for rating in (
        "6.33",
        "2.68",
        "3.52",
        "5.38",
        "2.60",
        "3.53",
        "2.54",
        "4.75",
        "3.98",
        "2.69",
        "3.34",
        "3.17",
    )
)
PITCH_CLASS_COUNT = 12


class KeySettings(BaseModel):
    """Settings of the finding of the local key of a phrase (spec 003, section 3.6)."""

    model_config = ConfigDict(frozen=True)

    # Unitless weights per pitch class from the tonic: how well each degree fits a major key.
    major_profile: tuple[Fraction, ...] = KRUMHANSL_KESSLER_MAJOR
    # The same for minor keys.
    minor_profile: tuple[Fraction, ...] = KRUMHANSL_KESSLER_MINOR
    # On or off. Whether the final chord of a phrase limits its key to the keys in which it
    # is the tonic or the dominant; off gives the plain key profile of slice 003d.
    cadence_limits_key: bool = True
    # On or off. Whether the last phrase of a piece ends on its tonic, so that its final
    # chord is never read as a half cadence (open question 2 of slice 003e).
    final_phrase_closes_on_tonic: bool = True

    @field_validator("major_profile", "minor_profile")
    @classmethod
    def _check_twelve_positive_weights(cls, profile: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
        if len(profile) != PITCH_CLASS_COUNT or any(weight <= 0 for weight in profile):
            message = f"a key profile needs {PITCH_CLASS_COUNT} positive weights"
            raise ValueError(message)
        # The key ranking is a correlation with the profile: equal weights have no variance,
        # so they would rank no key and divide by zero (spec 003, section 3.6).
        if len(set(profile)) == 1:
            message = "a key profile needs at least two different weights"
            raise ValueError(message)
        return profile


class HarmonicAnalysisSettings(BaseModel):
    """All settings of the harmonic analysis."""

    model_config = ConfigDict(frozen=True)

    non_chord_tones: NonChordToneSettings = Field(default_factory=NonChordToneSettings)
    keys: KeySettings = Field(default_factory=KeySettings)


class PlaneRoleSettings(BaseModel):
    """Settings of the roles of the planes of a phrase (spec 004, ADR 0009)."""

    model_config = ConfigDict(frozen=True)

    # Keys of normalized part names (lower case, no dots, first word only). Parts whose name
    # has one of these keys carry the chorale melody when sung.
    soprano_names: frozenset[str] = frozenset({"soprano", "canto", "cantus"})
    # The same for the vocal bass, which gives the bass of the reduction first.
    bass_names: frozenset[str] = frozenset({"bass", "bassus"})
    # The same for the other choir voices, kept as inner lines.
    inner_vocal_names: frozenset[str] = frozenset({"alto", "altus", "alt", "tenor", "tenore"})
    # The same for the continuo, which gives the bass when no vocal bass sings.
    continuo_names: frozenset[str] = frozenset({"continuo", "organo", "organ"})
    # The same for percussion, whose notes accent or reinforce but never make the harmony.
    percussion_names: frozenset[str] = frozenset({"timpani", "tympani", "timpano", "pauken"})
    # Ratio from 0 to 1. Share of the attacks of the sparser of an instrumental plane and a
    # kept plane that must coincide, sharing a pitch class, for the instrument to double that
    # plane in this phrase; the same as the fusion threshold of ADR 0005.
    minimum_phrase_doubling_proportion: Proportion = Fraction(9, 10)
    # Ratio from 0 to 1. Share of the phrase span that an instrumental plane holding one pitch
    # class must sound for to be a pedal, not a held note.
    minimum_pedal_coverage: Proportion = Fraction(1, 2)
    # Tactus spans. Shortest stretch in which the melody or the bass plane is silent while
    # another plane attacks for the phrase to need a later spec; a shorter link between lines,
    # such as a breath of one beat, leaves the voice resting in the reduction.
    minimum_instrumental_stretch: PositiveCount = 2


class TexturalAnalysisSettings(BaseModel):
    """All settings of the textural analysis."""

    model_config = ConfigDict(frozen=True)

    phrases: PhraseSegmentationSettings = Field(default_factory=PhraseSegmentationSettings)
    doublings: DoublingSettings = Field(default_factory=DoublingSettings)
    features: FeatureSettings = Field(default_factory=FeatureSettings)
    roles: PlaneRoleSettings = Field(default_factory=PlaneRoleSettings)
