"""Titles of sources that carry no real title in their metadata."""

import re
from pathlib import Path

# Uncompressed and compressed MusicXML. Other formats music21 can read, such as MIDI,
# carry no source spelling or notation, so they are not accepted as input.
MUSICXML_SUFFIXES = frozenset({".musicxml", ".xml", ".mxl"})

# A corpus identifier of a Bach work such as "bach/bwv66.6" or "bwv248.9-1".
_BWV_IDENTIFIER = re.compile(r"(?:.*/)?bwv(?P<number>\d.*)", re.IGNORECASE)


def title_from_corpus_identifier(identifier: str) -> str:
    """Name a corpus work by its identifier, as a catalogue number when it has one.

    Args:
        identifier: A corpus identifier such as `"bach/bwv66.6"` or `"bach/bwv248.9-1"`.

    Returns:
        `"BWV 66.6"` and `"BWV 248.9-1"` for the examples; for other identifiers, their last
        component.
    """
    match = _BWV_IDENTIFIER.fullmatch(identifier)
    if match is not None:
        return f"BWV {match.group('number')}"
    return identifier.rsplit("/", maxsplit=1)[-1]


def title_from_path(path: Path) -> str:
    """Name a score file by its name without the extension."""
    return path.stem


def is_file_name(text: str) -> bool:
    """Tell whether a metadata title is a MusicXML file name, as the corpus chorales carry.

    Args:
        text: The work or movement title read from the metadata of a source.
    """
    return Path(text).suffix.lower() in MUSICXML_SUFFIXES
