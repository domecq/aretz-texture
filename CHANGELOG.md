# Changelog

All notable changes to Aretz Texture are recorded here. The format follows Keep a Changelog, and the project follows semantic versioning.

## 0.1.0, December 2026 (not yet tagged)

First version. The Bach chorales of the music21 corpus, and MusicXML files of chorales, are reduced to a four voice harmonic reduction on a piano system.

### Added

* `reduce` command: the four voice reduction of a chorale as a MusicXML piano score, from a file or a corpus identifier, at level 1 (one chord per harmonic window) or level 2 (one chord per change of harmony, the default), with chord symbols and Roman numerals selectable by `--names` (spec 003, PRs #30, #33).
* Work title, subtitle "Harmonic reduction" and composer written in the output files (PR #32).
* Key per phrase, with the final chord of the phrase limiting the keys it can take (spec 003e, PRs #35, #37; ADR 0008).
* Plane roles and the harmonic reading of supporting notes for textures of more than four planes (spec 004, PRs #36, #38; ADR 0009). Voicing by roles is in the code (PR #50); the command uses it once PR #51 is merged.
* Classification of dissonances as color, tension or surface ornament, with tensions written in the reduction (spec 005, PRs #39, #42, #43, #47; ADR 0010).
* Regression guard listing every strong pitch class that the reduction loses (spec 005a, PR #41; `tests/eval/expected_lost_pitch_classes.txt`).
* Command `schema`: the textural schema of a score in Fessel's notation, as an annex of the analysis (spec 002).
* Command `piano`: a four part score written on a grand staff, as written.
* ADR 0011 (Proposed): a hosted web application as the interface for musicians.

### Fixed

* Part order no longer decides the roles of a phrase with up to four planes (PR #44).
* A supporting doubling of a kept chord tone takes its reading, and an octave doubling adds no pitch class (PRs #45, #49).
* A seventh that resolves as the bass moves is read as a color tone, as in BWV 66.6, bar 7 (PR #48).
* The lower staff of the grand staff uses MusicXML voices 5 and 6, so Sibelius shows both staves (PR #52).
* The grand staff part is named Piano with a piano instrument (PR #54, spec 001, decision 19).

### Known limits

* Only the Bach chorales are supported. Phrases with instrumental stretches are not reduced yet (spec 004b).
* Textures of more than four planes are refused by `reduce` until PR #51 is merged.
* No optical music recognition: MusicXML input only.
* No web interface yet (ADR 0011, Proposed).
