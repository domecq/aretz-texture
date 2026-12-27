"""The protections of spec 005, section 3.4: what a removal rule may not take out (ADR 0010)."""

from aretz_texture.core.harmony import TENSION_KINDS, DissonanceClassification


def protect_color_tones(classification: DissonanceClassification) -> DissonanceClassification:
    """Turn back into chord tones the notes under a fermata that a removal rule took out.

    A fermata marks the arrival of a cadence, so its notes belong to the final chord and are
    never a surface ornament; a tension that ends under one stays a tension (ADR 0010,
    reading 4).

    Args:
        classification: what the dissonance rules removed, tensions included.

    Returns:
        The classification without the protected notes.
    """
    removed = tuple(
        tone
        for tone in classification.non_chord_tones
        if tone.kind in TENSION_KINDS or not tone.note.fermata
    )
    return classification.model_copy(update={"non_chord_tones": removed})
