# Spec 006: warning on scores outside the chorale repertoire

Issue: none yet; the main session's measurement of December 24, 2026, for release 0.1.0
Status: Draft, December 30, 2026, for gate 1
Related: spec 002 (section 3.4, the phrase fallback), ADR 0005 (reading 1, and its consequence on other repertoires), spec 003 (sections 3.6 and 3.12, the key of a phrase), ADR 0011 (the language of user text; not on main at 538caec)

**Main points to review:** the two triggers and the provisional threshold (section 3.2); the exact text of the warnings (section 3.4); that the command still writes its file and exits with 0 (section 3.5); the three open questions (section 8). Every choice is marked **Nico**, **theory** (with source) or **project**.

## 1. Context

The tool finds phrases by their fermatas (spec 002, section 3.4; ADR 0005, reading 1), the way the Bach chorales mark them, and each phrase gets a single key (spec 003, sections 3.6 and 3.12). A score without fermatas becomes one phrase covering the whole piece, with one key. ADR 0005 already says that other repertoires need their own local domain and a new ADR.

The main session measured on December 24, 2026, over 15 works of the music21 corpus that are not chorales: 10 stop with an error, and 5 produce a reduction with a very poor reading. Unidentified chords: Mozart K. 155, first movement, 46 percent (119 bars read as one phrase in one key); Beethoven op. 18 no. 1, first movement, 60 percent; Schubert, Der Lindenbaum, 84 percent; against 11 percent for BWV 66.6. Today the musician gets no sign that the result is unreliable.

For release 0.1.0, whose repertoire is the chorales, the decision is not to fix the analysis of other repertoires but to **tell the user honestly** when a score lies outside what this version reads.

## 2. Scope

### In

* A pure function that reports when the phrase segmentation of a score shows that it lies outside the chorale repertoire, with two triggers: no fermata at all, and a phrase longer than a typed number of bars (section 3.2).
* Its models in `core/`, its setting in `analysis/settings.py`, the text of the warnings in `render/`.
* The commands `reduce` and `schema` write the warnings to standard error and go on as today.
* A slow corpus test that no distinct chorale triggers a warning (or exactly the measured count, section 7).
* Glossary entries for **repertoire warning** and **long phrase**.

### Out

* Any change to the analysis: phrase segmentation, keys, harmony, voicing and every committed evaluation file stay as they are.
* Any other local domain for other repertoires (bars, cadences), modulation inside a phrase, or a real model of H and C (ADR 0005, consequences).
* Changing the error messages of the 10 works that stop today (section 3.6); they become a later issue.
* A flag that turns a warning into an error (open question 1).
* Warnings about anything other than phrases: unidentified chord shares, plane counts, meter or key changes.
* The command `piano`, which runs no analysis.
* Translating the warnings (ADR 0011).

### Delivery

One pull request of about 450 changed lines (section 9).

## 3. Design

### 3.1 Modules touched

```text
src/aretz_texture/core/texture.py              RepertoireWarningKind, RepertoireWarning
src/aretz_texture/analysis/settings.py         RepertoireWarningSettings
src/aretz_texture/analysis/repertoire.py       phrase_bar_count, repertoire_warnings (new)
src/aretz_texture/render/repertoire_warnings.py   format_repertoire_warning (new)
src/aretz_texture/cli.py                       reduce and schema write the warnings to standard error
docs/glossary.md                               repertoire warning, long phrase
```

Dependency direction (AGENTS.md): the models live in `core/`; `analysis/repertoire.py` imports only `core/` and `analysis/settings.py` and is pure (no I/O, no global state); `render/repertoire_warnings.py` imports only `core/`; the only I/O is in `cli.py`, which already writes to standard error. No new dependency, no ADR: no musical result changes.

### 3.2 When the tool warns (project)

Both triggers read only the phrases of the textural analysis (`TexturalAnalysis.phrases`, spec 002), so they cost nothing and depend on nothing but the fermatas and the bar numbers.

1. **No fermatas.** The score has a single phrase and it closes with `PhraseClosing.NO_FERMATAS` (spec 002, section 3.4, step 5). One warning of kind `NO_FERMATAS`, whatever the length of the score. When it fires, the long phrase trigger is not applied: the single phrase is the whole piece, and one warning says it.
2. **Long phrase.** Otherwise, every phrase whose bar count is greater than `maximum_phrase_bars` gives one warning of kind `LONG_PHRASE`, in phrase order, whatever its closing (`FERMATA` or `SCORE_END`). This catches a piece with a single fermata near its end, or a few fermatas far apart, which today read as a few long phrases each in one key.

**Bar count** of a phrase: `last_bar_number - first_bar_number + 1`, from the numbers of `Phrase` (the numbers shown in the score). A pickup bar, numbered 0, counts as one bar; a bar split in two pieces with the same number (spec 002, section 3.4) counts once. If a score numbers its bars out of order (section 7, item 5), the count is at least 1.

**Threshold:** `maximum_phrase_bars = 12` (decided by Claude on December 30, 2026, pending Nico's confirmation; open question 2). The measurement of section 7 shows that "no chorale warns" cannot hold: the longest chorale phrase is 53 bars (BWV 248.42 4, the long phrase without fermatas of spec 004, case 10). With 12, the only chorales that warn are the ones whose phrase reading is known to be coarse (BWV 8.6, 161.6 and 248.42 4), every ordinary chorale phrase (at most 10 bars) stays silent, and the long works of section 7 warn.

### 3.3 Models, setting and function

```python
class RepertoireWarningKind(StrEnum):  # core/texture.py
    NO_FERMATAS = "no_fermatas"  # the score has no fermata, so it is one phrase
    LONG_PHRASE = "long_phrase"  # a phrase runs longer than a chorale phrase


class RepertoireWarning(BaseModel):  # core/texture.py, frozen
    kind: RepertoireWarningKind
    phrase: Phrase  # the phrase it is about; for NO_FERMATAS, the whole score
    bar_count: int  # the bar count of that phrase, at least 1
```

Validators: `bar_count` is at least 1; a `NO_FERMATAS` warning holds a phrase closing with `NO_FERMATAS`, and a `LONG_PHRASE` warning one that does not.

```python
class RepertoireWarningSettings(BaseModel):  # analysis/settings.py, frozen
    # Bars, at least 1. Longest phrase, between fermatas, that this version reads as one
    # chorale phrase in one key; a longer one is likely music that is not a chorale and
    # whose key changes inside it. Provisional (spec 006, section 7, item 2).
    maximum_phrase_bars: PositiveCount = 8
```

```python
def phrase_bar_count(phrase: Phrase) -> int: ...  # analysis/repertoire.py


def repertoire_warnings(
    phrases: tuple[Phrase, ...], settings: RepertoireWarningSettings
) -> tuple[RepertoireWarning, ...]: ...  # analysis/repertoire.py, in phrase order
```

The function takes the phrases, not the whole `TexturalAnalysis`, so that it can be tested with phrases alone; the command passes `tuple(phrase_texture.phrase for phrase_texture in texture.phrases)`. An empty tuple gives no warning.

### 3.4 What the warning says (project; wording open to Nico, open question 3)

`format_repertoire_warning` (`render/repertoire_warnings.py`) returns one paragraph of plain English for a musician, without the command prefix. The texts, with the numbers of the warning filled in:

* `NO_FERMATAS`: `this score has no fermatas, so the whole score (bars 1 to 119) was read as one phrase in one key. This version finds phrases by their fermatas, as in the Bach chorales, and is not made for other music yet: expect unidentified chords and wrong Roman numerals.`
* `LONG_PHRASE`: `phrase 2 (bars 5 to 40) runs 36 bars without a fermata, longer than the 8 bars this version expects of a chorale phrase, so all of it was read in one key. Expect unidentified chords and wrong Roman numerals there.` The 8 is the setting in use, passed to the formatter as `maximum_phrase_bars: int`.

So the signature is `format_repertoire_warning(warning: RepertoireWarning, maximum_phrase_bars: int) -> str`. The command writes each warning as `aretz-texture COMMAND: warning: TEXT` on its own line, where COMMAND is `reduce` or `schema`, matching the prefix of the refusal message of spec 003 (`aretz-texture reduce: ...`). The text stays in English until ADR 0011 decides the language of user text.

### 3.5 What the command does (project)

* **`reduce`**: after `analyze_texture` and before `analyze_harmony`, it computes the warnings with the default settings and writes them to standard error, in order, then goes on exactly as today. When no domain error follows, the file is written and the exit code is 0 (`SUCCESS_EXIT_CODE`). When a domain error follows, standard error holds the warnings first and the error after, no file is written and the exit code is 1, as today. Standard output is unchanged (the note on lyrics stays there).
* **`schema`**: the same warnings, on standard error, after `analyze_texture`; the schema on standard output is unchanged, so a script reading it is not affected.
* **`piano`**: unchanged.

A warning is not an error: it raises no exception and does not change the exit code. Writing the file is the recommendation of the main session; a flag to make the warning an error is open question 1.

### 3.6 The works that stop with an error today

Not in scope to fix. Read for this spec: `cli.py` turns every `AretzTextureError` into its message on standard error and exit code 1. The refusal of `reduce` for a phrase that is not of four planes reads `aretz-texture reduce: this version voices only phrases of four planes; phrase 1 (bars 1 to 119) has 7 planes. Voicing other textures needs a later spec.` For a score without fermatas it is accurate, and after this spec it comes after the warning, which explains why the phrase covers the whole piece. Its last sentence speaks to developers, not musicians ("a later spec"); that, and the messages of `UnsupportedScoreError`, `GrandStaffMappingError` and `SilentPhraseError` if any of the 10 works shows them, belong to a **later issue**: "error messages for musicians", together with the language of ADR 0011. Two limits of this spec, for that issue to keep in mind:

* An error raised by `read_score` or by `analyze_texture` comes before the phrases are known, so no warning precedes it.
* `_voice_or_explain` rebuilds the refusal with the default `reason`, so its `VoicingRefusal` is lost; harmless while `reduce` uses only `voice_from_planes`, which refuses only by plane count.

### 3.7 Data flow

`read_score`; `analyze_texture`; `repertoire_warnings` over its phrases; `format_repertoire_warning` and standard error in `cli.py`; then, in `reduce`, the rest of the pipeline of spec 005 unchanged, and in `schema`, `format_textural_schema` unchanged.

## 4. Acceptance criteria

A criterion marked (7.N) takes its corpus value from item N of section 7; if the measurement contradicts it, this spec is amended before implementation.

1. `RepertoireWarningSettings` is immutable and rejects `maximum_phrase_bars` below 1; `RepertoireWarning` is immutable and its validators reject a bar count of 0, a `NO_FERMATAS` warning on a phrase closing with `FERMATA`, and a `LONG_PHRASE` warning on a phrase closing with `NO_FERMATAS`.
2. `phrase_bar_count` of a phrase from bar 0 to bar 4 is 5; from bar 3 to bar 3, 1.
3. **No fermatas** (synthetic, four parts, 3 bars, no fermata): one warning, of kind `NO_FERMATAS`, with the whole score as its phrase and bar count 3. A synthetic score of 20 bars without fermatas also gives exactly one warning, of kind `NO_FERMATAS` and none of kind `LONG_PHRASE`.
4. **Long phrase** (phrases of 4, 9 and 3 bars, threshold 8): one warning, `LONG_PHRASE` for phrase 2 with bar count 9. A phrase of exactly 8 bars gives none. A last phrase closing with `SCORE_END` of 12 bars gives one.
5. **A chorale with fermatas:** `repertoire_warnings` for `bach/bwv66.6` with the default settings is empty, and `reduce bach/bwv66.6` writes nothing to standard error.
6. **The 350 chorales** (7.1, 7.2, slow): with the default settings, exactly BWV 248.23 2 gives a `NO_FERMATAS` warning and exactly BWV 8.6 (phrase 1, 16 bars), BWV 161.6 (phrase 1, 13 bars) and BWV 248.42 4 (phrase 1, 53 bars) give a `LONG_PHRASE` warning.
7. **Text:** `format_repertoire_warning` gives exactly the two texts of section 3.4 for the warnings of criteria 3 (with the score of 119 bars of the example, synthetic) and 4.
8. **`reduce` warns and writes** (synthetic four part score without fermatas, in `tmp_path`): exit code 0, the file exists, standard error is exactly one line starting `aretz-texture reduce: warning: this score has no fermatas`, standard output is as without the warning.
9. **`reduce` warns, then stops** (synthetic three part score without fermatas): exit code 1, no file, standard error holds the warning line and then the refusal of section 3.6, in that order.
10. **`schema`** (the score of criterion 8): standard output equals the schema printed today for that score, and standard error holds the warning with the prefix `aretz-texture schema: warning:`.
11. **`piano`** never writes a warning (the score of criterion 8).
12. **A work outside the repertoire** (7.3, slow): `reduce` of the music21 identifier of Mozart K. 155, first movement, exits with 0, writes its file, and standard error holds at least one warning naming bars 1 to 119 (or the phrases of item 3, if the work has fermatas).
13. Properties of section 5 (hypothesis).
14. All commit checks pass; every committed evaluation file is unchanged; the glossary has the two new entries.

## 5. Test plan

### Concrete cases

* **BWV 66.6** (criterion 5): the reference chorale, with fermatas, gives no warning.
* **Mozart K. 155, first movement** (criterion 12): the measured case of 46 percent unidentified chords; it must warn. If item 3 shows that Beethoven op. 18 no. 1 or Der Lindenbaum is faster to parse, either may replace it, as long as it is one of the 5 that produce a reduction today.
* **Synthetic scores** with `tests/core_builders.py`: criteria 3, 4, 7 to 11. Criterion 9 uses three parts, since `voice_from_planes` refuses a phrase of three planes.
* **The corpus** (criterion 6): over the 350 distinct chorales, slow.

### Hypothesis properties

Strategy: tuples of `Phrase` numbered from 1, tiling a span, with increasing bar numbers and any closings that `segment_phrases` can produce (at most one phrase when one closes with `NO_FERMATAS`); and the scores of `scores()` segmented by `segment_phrases`.

* **No fermatas, one warning:** a `NO_FERMATAS` warning appears exactly when the phrases are one phrase closing with `NO_FERMATAS`, and then it is the only warning.
* **Long phrases are exactly the long ones:** every `LONG_PHRASE` warning has a bar count above the setting, and every phrase not closing with `NO_FERMATAS` whose bar count is above it has exactly one; warnings are in phrase order.
* **Monotony:** raising `maximum_phrase_bars` never adds a warning.
* **Part order:** permuting the parts of a score of `scores()` does not change its warnings.
* **Determinism:** the same phrases give the same warnings twice.

## 6. Decisions taken in this spec

1. **Warn, do not fix** (the main session's decision for 0.1.0, to be confirmed by Nico at gate 1). *Rejected:* refusing scores without fermatas, which would hide the 5 reductions a musician may still want to look at.
2. **Two triggers, from the phrases only** (project, decided by Claude on December 30, 2026, pending Nico's confirmation). *Rejected:* warning on the share of unidentified chords, which needs the harmonic analysis, a second threshold and a definition of "too many", and would also fire on chorales with many unidentified sonorities.
3. **Bars as the unit of a long phrase** (project, decided by Claude on December 30, 2026, pending Nico's confirmation), since a musician reads phrase length in bars and the message names bars. *Rejected:* tactus spans, independent of the meter but harder to read in a message.
4. **The `NO_FERMATAS` warning fires even for a short piece** (project, decided by Claude on December 30, 2026, pending Nico's confirmation): without fermatas the tool cannot know the phrases at all.
5. **Standard error, exit code 0, the file written** (project, recommended by the main session). *Rejected:* standard output, which would mix the warning with the schema that `schema` prints there.
6. **Warnings come before the rest of the pipeline** (project, decided by Claude on December 30, 2026, pending Nico's confirmation), so that an error that follows is explained by the warning above it.
7. **`schema` warns too** (project, decided by Claude on December 30, 2026, pending Nico's confirmation): its configurations are per phrase, so a single phrase of a whole sonata is as unreliable as its reduction.

## 7. To verify before implementation

Facts this spec relies on that need running code; the main session measures them and writes the answers here. **Read for this spec, without running code:** `cli.py`, `core/errors.py`, `analysis/phrases.py`, `core/texture.py`, `analysis/settings.py` at main 538caec; spec 002 sections 3.4 and 6 (2143 phrases in the 350 chorales); ADR 0005; spec 003; the main session's figures of December 24, 2026 (section 1).

1. **Chorales without fermatas:** how many of the 350 distinct chorales have a single phrase closing with `NO_FERMATAS`. Expected 0. If any, list them; Nico decides whether they warn.
2. **Phrase lengths in the chorales:** the distribution of the bar counts of section 3.2 over the 2143 phrases, its maximum, the chorale and phrase that hold it, and how many phrases exceed 8. The default of `maximum_phrase_bars` becomes the maximum if it is above 8 (open question 2).
3. **The 15 works that are not chorales:** their music21 identifiers; for each, whether it has fermatas, its phrases with bar counts, which warnings it would give with the default of item 2, and whether it is among the 5 that produce a reduction or the 10 that stop. Every one of the 5 must warn; if one does not, the triggers miss a case and this spec is amended.
4. **Errors of the 10:** for each, the exception and the message, and whether it is raised before `analyze_texture` returns (then no warning precedes it, section 3.6). This feeds the later issue.
5. **Bar numbers outside the chorales:** that `first_bar_number` and `last_bar_number` grow with the onset in the 15 works (repeats, first and second endings, renumbered bars), so the bar count of section 3.2 is meaningful; and the time `reduce` takes on the work chosen for criterion 12, to keep the slow test reasonable.

### Measured on December 30, 2026

By the main session with a throwaway probe of `segment_phrases` (main at 538caec).

* **Item 1:** one of the 350 distinct chorales has no fermata at all: BWV 248.23 2 (one phrase, bars 0 to 14). It warns, honestly: its phrase reading is coarse.
* **Item 2:** 2143 phrases. Bar counts: 1 bar 18, 2 bars 481, 3 bars 1278, 4 bars 252, 5 bars 92, 6 bars 4, 7 bars 5, 8 bars 6, 9 bars 2, 10 bars 1, 13 or more 4. Phrases over 8 bars: BWV 248.42 4 phrase 1 (53), BWV 8.6 phrase 1 (16), BWV 248.23 2 phrase 1 (15, no fermatas), BWV 161.6 phrase 1 (13), BWV 362 phrase 8 (10), BWV 304 phrases 5 and 6 (9 each).
* **Item 3, the 15 works** (phrases as first and last bar):
  * No fermatas: Mozart K. 80 first movement (1 to 67), K. 155 first movement (1 to 119), Monteverdi madrigal 3.1 (1 to 102), Palestrina Kyrie 1 (1 to 71), Corelli op. 3 no. 1 Grave (1 to 19), Joplin Maple Leaf Rag (0 to 84), Verdi La donna è mobile (1 to 35). All warn.
  * With fermatas: Beethoven op. 18 no. 1 first movement (1 to 277, 278 to 281, 282 to 313), Schubert Der Lindenbaum (1 to 58, 59 to 82), Chopin mazurka op. 6 no. 2 (1 to 72): all warn on long phrases. Schumann Dichterliebe no. 2 (1 to 5, 5 to 9, 9 to 17, 17 to 18): no warning with 12 bars (its longest phrase has 9).
  * Not readable: Haydn op. 74 no. 1 third movement, Beethoven op. 59 no. 1 third movement and Schumann op. 41 no. 1 first movement raise `UnsupportedScoreError` while reading (the bars of the parts do not line up), before any texture analysis; the identifier `handel/hwv56/movement3-05` does not exist in the corpus (it was a typo in the December 24 probe).
* Items 4 and 5 remain for the implementer.

## 8. Open questions for Nico

1. **A flag to make the warning an error?** For example `--strict`, exiting with 1 and writing no file when a warning fires, for scripts that run many scores. *Recommendation:* no flag in 0.1.0; the warning on standard error and the exit code 0 are enough for a musician at the command line, and a flag can be added when a user needs it.
2. **Where does a phrase become too long?** The measurement of section 7 rules out "no chorale warns" (the longest chorale phrase is 53 bars). *Recommendation:* 12 bars, which warns only on the three chorales whose phrases are known to be too coarse and stays silent on every other chorale phrase (at most 10 bars). With 8, three ordinary chorales would also warn (BWV 362 with 10 bars, BWV 304 with two of 9).
3. **The wording of the warnings** (section 3.4). They say what happened (one phrase, one key), why (fermatas) and what to expect (unidentified chords, wrong Roman numerals), and name the chorales as what this version is made for. *Recommendation:* adopt them as written; once ADR 0011 settles the language of user text, they move with the other messages.

## 9. Size

| Part | Source | Tests | Total, about |
|---|---|---|---|
| Models and setting | core 35, settings 10 | 40 | 85 |
| Function | `analysis/repertoire.py` 45 | 120 (cases and properties) | 165 |
| Text | `render/repertoire_warnings.py` 35 | 40 | 75 |
| Command | `cli.py` 25 | 80 (criteria 5, 8 to 12) | 105 |
| Docs | glossary 10 | | 10 |

About 440 changed lines, one pull request.
