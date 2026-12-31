# Aretz Texture

An analysis tool for musicians that reads a MusicXML score, describes how its texture is organized and reduces its harmony to four voices on a piano system.

The analysis is based on **Pablo Fessel's model of textural strata** (Fessel, 1996; Fessel, 2000): texture as a hierarchy of relatively autonomous strata, characterized by explicit features and by the factors that make sounds form a line. A key principle of the model guides the tool: the number of instruments or staves does not determine the number of strata. See [`docs/theory/fessel_textural_model.md`](docs/theory/fessel_textural_model.md).

Its product is a **four voice harmonic reduction** on a piano system, with one chord per change of harmony or per harmonic window. The analysis is deterministic and explains the reading it chose, so a musician can check it and disagree with it. The tool is meant for understanding structure, not for producing a version to perform.

## Status

Version 0.1.0. The first version reduces the Bach chorales of the music21 corpus, and the MusicXML files of chorales, to a piano score. Other repertoires come after.

## What the reduction does

The `reduce` command takes a MusicXML file or a music21 corpus identifier, such as `bwv66.6`, and writes the reduction as a MusicXML piano score that opens in Sibelius, MuseScore and other notation programs.

* **Two levels.** Level 2, the default, writes one chord per change of harmony. Level 1 writes one chord per harmonic window, close to the chorale as written (`--level 1`).
* **Chord names.** Chord symbols above the upper staff and Roman numerals below the bass. `--names` chooses `symbols`, `roman`, `both` (the default) or `none`.
* **Keys per phrase.** Each phrase has its own key. Its final chord limits the keys it can be in to those in which that chord is a tonic or a dominant, and a key profile chooses among them. Phrases end at fermatas.
* **Dissonances.** Each dissonance is classified as color (a chord tone), tension (it resolves inside its harmony) or surface ornament (passing tones, neighbor tones and anticipations, which are left out). Tensions are written in the reduction as notes, so a suspension such as 7 6 or 4 3 stays visible. The chord is named by the harmony the tension resolves into.
* **Textures of more than four planes.** Their reduction by plane roles (spec 004) is in progress. The voicing by roles is on main, but the command does not use it yet. Until it does, `reduce` names the phrase with too many planes and exits with code 1.

## Output

The reduction is written on a grand staff as one Piano part. Soprano and alto are on the upper staff, tenor and bass on the lower staff. The voices of the upper staff are numbered 1 and 2, and those of the lower staff 5 and 6, as Sibelius and MuseScore number them when they export. The reduction was checked in MuseScore, and in Sibelius, where the two hands first appeared on one staff until the voice numbers were fixed.

## Limits

* **Repertoire.** The tool is built for the Bach chorales. The chord vocabulary covers tonal chorales, and other repertoires are not supported yet.
* **Phrases without fermatas.** A score without fermatas is read as one phrase, which is not segmented yet, so its key is a single reading for the whole piece.
* **Instrumental stretches.** A phrase in which the choir falls silent while instruments go on is not reduced yet (spec 004b).
* **Unidentified chords.** A chord outside the vocabulary, such as an augmented sixth chord, is shown as unidentified (`?`) and is voiced without a chord name.
* **Input.** MusicXML only. Optical music recognition (OMR) is planned, not built.
* **Interface.** The command line is the only interface. A hosted web application for musicians is proposed (ADR 0011) and not built.

## Installation and usage

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run aretz-texture reduce bwv66.6 --output bwv66_6_reduction.musicxml
uv run aretz-texture reduce bwv66.6 --level 1 --names roman --output bwv66_6_level1.musicxml
uv run aretz-texture piano bwv66.6 --output bwv66_6_piano.musicxml
```

`uv sync` prepares the environment once. Each command writes its MusicXML file and replaces any file of the same name. The `piano` command writes a four part score as written on a grand staff, without the reduction. `uv run aretz-texture --help` lists all commands and options.

A chorale with a phrase of more than four planes is refused: `reduce` says which phrase and exits with code 1, as it does for BWV 27.6, whose first phrase has five planes.

## Documentation

* [Architecture](docs/architecture.md)
* [Theoretical foundation](docs/theory/fessel_textural_model.md) and its [algorithmic decomposition](docs/theory/algorithmic_decomposition.md)
* [Architecture decision records](docs/adr/)
* [Specifications](docs/specs/)
* [Domain glossary](docs/glossary.md)
* [Development pipeline with agents](docs/agent-pipeline.md)
* [Process journal](docs/journal/)
* [Changelog](CHANGELOG.md)

## Development

Requires Python 3.12 and uv.

```
uv sync
uv run pre-commit install
uv run pre-commit run --all-files
```

Conventions for humans and agents are in [`AGENTS.md`](AGENTS.md).

## References

Fessel, P. (1996). Hacia una caracterización formal del concepto de textura. *Revista del Instituto Superior de Música*, (5), pp. 75 to 93. https://doi.org/10.14409/ism.v1i5.514

Fessel, P. (2000). Condiciones de linealidad en la música tonal. *Arte e Investigación*, *4*(4), pp. 84 to 89. https://sedici.unlp.edu.ar/handle/10915/18668

## Name and license

Named in honor of Isabel Aretz (1909 to 2005), Argentine and Venezuelan composer and ethnomusicologist, who collected, analyzed and taught the folk music of the Americas.

Released under the [MIT License](LICENSE).
