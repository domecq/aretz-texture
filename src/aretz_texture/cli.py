"""Command line entry point of Aretz Texture."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from aretz_texture.analysis.harmony import analyze_harmony
from aretz_texture.analysis.settings import HarmonicAnalysisSettings, TexturalAnalysisSettings
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.errors import AretzTextureError, UnsupportedTextureError, VoicingRefusal
from aretz_texture.core.grand_staff import piano_layout
from aretz_texture.core.harmony import GranularityLevel, HarmonicAnalysis
from aretz_texture.core.reduction import (
    ChordNameSelection,
    PhraseRefusal,
    Reduction,
    chord_name_marks,
    reduction_score,
)
from aretz_texture.core.score import Score, ScoreHeading
from aretz_texture.core.texture import TexturalAnalysis
from aretz_texture.ingest.sources import read_score
from aretz_texture.render.piano_score import write_piano_score
from aretz_texture.render.textural_schema import format_textural_schema
from aretz_texture.voicing.roles import refused_phrases, voice_reduction

SUCCESS_EXIT_CODE = 0
DOMAIN_ERROR_EXIT_CODE = 1
# Written as the movement title, under the title of the source, in the file of `reduce`.
REDUCTION_SUBTITLE = "Harmonic reduction"


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: The arguments after the program name; `sys.argv` when `None`.

    Returns:
        The exit code: 0 on success and 1 when a domain error stops the command. Usage
        errors exit with code 2 through argparse.
    """
    arguments = _build_parser().parse_args(argv)
    if arguments.command == "schema":
        return _run_schema(arguments.source, explain=arguments.explain)
    if arguments.command == "reduce":
        return _run_reduce(
            arguments.source,
            Path(arguments.output),
            GranularityLevel(arguments.level),
            ChordNameSelection(arguments.names),
        )
    return _run_piano(arguments.source, Path(arguments.output))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aretz-texture",
        description="Analyze how the texture of a MusicXML score is organized.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    piano = commands.add_parser(
        "piano",
        help="write a score of four parts as a MusicXML piano grand staff",
        description=(
            "Write a score of exactly four parts as a MusicXML piano grand staff: "
            "parts 1 and 2 on the right hand staff, parts 3 and 4 on the left hand staff."
        ),
    )
    piano.add_argument("source", help="a MusicXML file path or a music21 corpus identifier")
    piano.add_argument(
        "--output", "-o", required=True, help="the MusicXML file to write; overwritten if present"
    )
    reduce = commands.add_parser(
        "reduce",
        help="write the four voice reduction of a chorale as a MusicXML piano score",
        description=(
            "Reduce the harmony of a chorale of four planes or more to four voices, one chord "
            "per change of harmony (level 2) or per harmonic window (level 1), and write it as a "
            "MusicXML piano grand staff with chord symbols above the upper staff and Roman "
            "numerals below the bass."
        ),
    )
    reduce.add_argument("source", help="a MusicXML file path or a music21 corpus identifier")
    reduce.add_argument(
        "--output", "-o", required=True, help="the MusicXML file to write; overwritten if present"
    )
    reduce.add_argument(
        "--level",
        type=int,
        choices=[int(GranularityLevel.SURFACE), int(GranularityLevel.HARMONIC_RHYTHM)],
        default=int(GranularityLevel.HARMONIC_RHYTHM),
        help="1: one chord per harmonic window, the chorale almost as written; "
        "2: one chord per change of harmony (default)",
    )
    reduce.add_argument(
        "--names",
        choices=[selection.value for selection in ChordNameSelection],
        default=ChordNameSelection.BOTH.value,
        help="chord names to write: chord symbols above, Roman numerals below, both (default) "
        "or none",
    )
    schema = commands.add_parser(
        "schema",
        help="print the textural schema of a score, one block per phrase",
        description=(
            "Print the textural configuration of each phrase of a score in Fessel's bracket "
            "notation, a secondary output of the textural analysis."
        ),
    )
    schema.add_argument("source", help="a MusicXML file path or a music21 corpus identifier")
    schema.add_argument(
        "--explain",
        action="store_true",
        help="follow each node with the value, rule and explanation of its five features",
    )
    return parser


def _run_piano(source: str, output_path: Path) -> int:
    try:
        ingested = read_score(source)
        # The layout is checked before writing, so a refused score leaves no file behind.
        layout = piano_layout(ingested.score)
        write_piano_score(
            ingested.score,
            layout,
            output_path,
            heading=ScoreHeading(title=ingested.title, composer=ingested.composer),
        )
    except AretzTextureError as error:
        sys.stderr.write(f"{error}\n")
        return DOMAIN_ERROR_EXIT_CODE
    if ingested.has_lyrics:
        sys.stdout.write("The lyrics of the source were ignored.\n")
    return SUCCESS_EXIT_CODE


def _run_reduce(
    source: str, output_path: Path, level: GranularityLevel, names: ChordNameSelection
) -> int:
    try:
        ingested = read_score(source)
        texture = analyze_texture(ingested.score, TexturalAnalysisSettings())
        analysis = analyze_harmony(ingested.score, texture, HarmonicAnalysisSettings())
        reduction = _voice_or_explain(analysis, texture, level, ingested.score)
        reduced = reduction_score(reduction, ingested.score)
        # The layout is checked before writing, so a refused score leaves no file behind.
        layout = piano_layout(reduced)
        chord_names = chord_name_marks(analysis, level, names)
        write_piano_score(
            reduced,
            layout,
            output_path,
            chord_names=chord_names,
            heading=ScoreHeading(
                title=ingested.title, subtitle=REDUCTION_SUBTITLE, composer=ingested.composer
            ),
        )
    except AretzTextureError as error:
        sys.stderr.write(f"{error}\n")
        return DOMAIN_ERROR_EXIT_CODE
    if ingested.has_lyrics:
        sys.stdout.write("The lyrics of the source were ignored.\n")
    return SUCCESS_EXIT_CODE


def _voice_or_explain(
    analysis: HarmonicAnalysis, texture: TexturalAnalysis, level: GranularityLevel, score: Score
) -> Reduction:
    # The voicing sees no bar numbers; the command adds them.
    try:
        return voice_reduction(analysis, texture, level)
    except UnsupportedTextureError as error:
        refusal = refused_phrases(texture)[0]
        raise UnsupportedTextureError(
            _refusal_message(refusal, texture, score),
            error.phrase_number,
            error.plane_count,
            reason=error.reason,
        ) from error


def _refusal_message(refusal: PhraseRefusal, texture: TexturalAnalysis, score: Score) -> str:
    phrase = next(
        phrase_texture.phrase
        for phrase_texture in texture.phrases
        if phrase_texture.phrase.number == refusal.phrase_number
    )
    return (
        f"aretz-texture reduce: phrase {phrase.number} (bars {phrase.first_bar_number} to "
        f"{phrase.last_bar_number}) {_reason_words(refusal, score)}"
    )


def _reason_words(refusal: PhraseRefusal, score: Score) -> str:
    if refusal.stretch is not None:
        first, last = score.bar_numbers_of(refusal.stretch.onset, refusal.stretch.end)
        return (
            f"has an instrumental stretch in bars {first} to {last}, where the choir is silent; "
            "voicing it needs a later spec."
        )
    if refusal.reason is VoicingRefusal.PLANE_COUNT:
        return (
            f"has {refusal.plane_count} planes; this version voices only phrases of four planes "
            "or more. Voicing other textures needs a later spec."
        )
    missing = (
        "vocal soprano"
        if refusal.reason is VoicingRefusal.NO_VOCAL_MELODY
        else "vocal or continuo bass"
    )
    return f"has no {missing}; voicing it needs a later spec."


def _run_schema(source: str, *, explain: bool) -> int:
    try:
        ingested = read_score(source)
        analysis = analyze_texture(ingested.score, TexturalAnalysisSettings())
    except AretzTextureError as error:
        sys.stderr.write(f"{error}\n")
        return DOMAIN_ERROR_EXIT_CODE
    sys.stdout.write(format_textural_schema(analysis, explain=explain) + "\n")
    return SUCCESS_EXIT_CODE
