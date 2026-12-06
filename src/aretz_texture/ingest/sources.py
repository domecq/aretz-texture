# pyright: reportUnknownMemberType=false
# See ADR 0003: music21 is untyped; this module is the boundary.
"""Sources of scores: MusicXML files and the music21 corpus."""

from pathlib import Path

from music21 import converter, corpus, stream

from aretz_texture.core.errors import UnparseableScoreError
from aretz_texture.core.grand_staff import GrandStaffLayout
from aretz_texture.core.score import IngestedScore, Score
from aretz_texture.ingest.grand_staff_reader import convert_grand_staff
from aretz_texture.ingest.music21_conversion import convert_score
from aretz_texture.ingest.titles import (
    MUSICXML_SUFFIXES,
    title_from_corpus_identifier,
    title_from_path,
)


def read_score(source: str) -> IngestedScore:
    """Read a score from a MusicXML file path or a music21 corpus identifier.

    Args:
        source: The path of an existing MusicXML file, or a corpus identifier such as
            `"bwv66.6"` or `"bach/bwv66.6"`.

    Returns:
        The score with every part of the source, and its title and composer.

    Raises:
        UnparseableScoreError: The source is missing, is not MusicXML or is not a score.
        UnsupportedScoreError: The score parses but the core model cannot represent it.
    """
    path = Path(source)
    fallback_title = (
        title_from_path(path) if path.is_file() else title_from_corpus_identifier(source)
    )
    return convert_score(_parse_score(source), fallback_title=fallback_title)


def read_grand_staff_file(path: Path, layout: GrandStaffLayout) -> Score:
    """Read a piano file written by `write_piano_score` back into the core model.

    Args:
        path: The MusicXML file.
        layout: Where each part of the original score was written.

    Returns:
        A score with one part per placement of the layout, without part or instrument names.

    Raises:
        UnparseableScoreError: The file is missing, is not MusicXML or is not a score.
        UnsupportedScoreError: The file is not a grand staff the model can represent.
    """
    return convert_grand_staff(_parse_score(str(path)), layout)


def _parse_score(source: str) -> stream.Score:
    parsed = _parse(source)
    if not isinstance(parsed, stream.Score):
        message = f"{source!r} is not a score"
        raise UnparseableScoreError(message)
    return parsed


def _parse(source: str) -> object:
    path = Path(source)
    if path.is_file() and path.suffix.lower() not in MUSICXML_SUFFIXES:
        message = f"{source!r} is not a MusicXML file (expected .musicxml, .xml or .mxl)"
        raise UnparseableScoreError(message)
    try:
        if path.is_file():
            return converter.parse(path, format="musicxml")
        return corpus.parse(source)
    except Exception as error:
        message = f"cannot read {source!r}: {error}"
        raise UnparseableScoreError(message) from error


def list_corpus_chorales() -> tuple[str, ...]:
    """List the identifiers of the Bach chorales of the music21 corpus, in a stable order.

    The Riemenschneider numbering lists 21 files twice, so the 371 identifiers hold 350
    distinct ones; each one is returned as the corpus lists it.
    """
    return tuple(str(name) for name in corpus.chorales.Iterator(returnType="filename"))


def list_distinct_corpus_chorales() -> tuple[str, ...]:
    """List the 350 distinct chorale identifiers, keeping the first place of each.

    Returns:
        The identifiers of `list_corpus_chorales` without the 21 that it names twice.
    """
    return tuple(dict.fromkeys(list_corpus_chorales()))
