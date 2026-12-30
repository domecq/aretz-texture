"""Voicing by roles: phrases of more than four planes reduced to four voices (spec 004)."""

from aretz_texture.core.errors import VoicingRefusal
from aretz_texture.core.reduction import PhraseRefusal, VoiceName
from aretz_texture.core.texture import PhraseTexture, RoleRule, TexturalAnalysis

VOICE_COUNT = len(VoiceName)

# The rules that find a melody or a bass only by register, which the choir does not sing.
_FALLBACK_REFUSALS = (
    (RoleRule.HIGHEST_PLANE, VoicingRefusal.NO_VOCAL_MELODY),
    (RoleRule.LOWEST_PLANE, VoicingRefusal.NO_VOCAL_OR_CONTINUO_BASS),
)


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
