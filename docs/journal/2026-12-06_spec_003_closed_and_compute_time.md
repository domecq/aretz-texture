# Journal: spec 003 closed, the first reading and the compute time

Dates: December 6, 2026
Phase: F1, spec 003 closed (slices 003a to 003d); spec 004 opened as issue #31

## Goal

Read the first reduction of a chorale against the original score, close spec 003 with slice 003d (keys, Roman numerals and level 2), decide how textures with more than four planes are handled, and measure what building the app has cost in time, for the article.

## What happened

### First reading of the reduction

* Nico opened the original BWV 66.6 next to the level 1 reduction produced by slice 003c, in Sibelius. His verdict: "it is fine". He noted that this first version is already useful. Seeing the chords and the music condensed for piano makes the reading easier and makes Bach's resources easier to understand.

### Textures with more than four planes (issue #31, spec 004)

* Nico decided that textures with more than four planes must not be refused. They must be reduced by interpreting their most relevant planes with the project's criterion. In his words, that is the point of a reduction. He called this the core of the product.
* Issue #31 was opened with ten use cases taken from the 17 chorales that slice 003c refuses.
* Nico will study the works, the bibliography and his own criterion before the spec is written. No spec 004 exists yet.

### PR #32: work title in the output files

* After seeing "Music21 Fragment" as the title in Sibelius, Nico asked for the work title, the subtitle "Harmonic reduction" and the composer to be written in the output files. PR #32 implements this and was merged as 0f18159.
* The work was first started on the branch of PR #30, which Nico had already merged. The agent was redirected to a new branch from main.
* Lesson for the process: check the state of a pull request before adding work to it.

### PR #33: keys, Roman numerals and level 2 (spec 003d)

Slice 003d adds the following to the reduction:

* a key for each phrase, estimated with the Krumhansl and Kessler key profiles,
* Roman numerals written as lyrics,
* level 2 of the reduction, with the `--level` and `--names` options of the command.

Corpus facts:

* Level 1 has 18727 events. Level 2 has 17624 events, after 1103 merges, a reduction of 5.9%.
* The key estimate reads 1431 phrases as major and 712 as minor.
* 88 chorales failed until the Roman numeral could move to the next voice up when the bass rests.

Process:

* After PR #32 was merged, PR #33 had conflicts in `render/piano_score.py` and `cli.py`. Claude rebased the branch and kept both changes.
* Codex raised one P2 finding: a key profile with twelve equal weights passed validation and divided by zero in the ranking. It was fixed with a validator and a regression test (commit 9edc8f7 on the PR branch, squashed into 8914e97 on main).
* Nico merged PR #33 and closed issue #25. Spec 003 is complete.
* Eight decisions of slice 003d are pending Nico's confirmation. They are listed in the PR body.

### Key per phrase: a doubtful reading in BWV 66.6

Claude reviewed the key output for BWV 66.6 and found that the key per phrase is doubtful in three of the six phrases. Nico has not decided on this yet.

* Phrase 2 reads as E major (I6, IV, I, IV) and ends on A. A major with V6, I, V, I reads better.
* Phrase 3 reads as C sharp major (I6, iv, I, iv) and ends on F sharp minor. F sharp minor reads better.
* Phrase 6 reads as F sharp major because of the Picardy third, so the B minor chord becomes iv in a major key.
* Phrase 4 is a near tie: F sharp minor scores 0.728 and E major scores 0.727.

The code is correct. music21's own Krumhansl and Kessler solver gives the same keys. The limit is the criterion: it weighs pitch durations only, with no weight for the cadence, and the phrases are two bars long. music21's default `analyze("key")`, which uses the Aarden and Essen profiles, agrees with our reading in only 3 of the 6 phrases.

Claude proposed a short spec 003e in which the cadence carries weight. For example, the last chord of a phrase would have to be tonic or dominant. Nico has not answered.

### Compute time

Nico asked for the compute time of building the app, for the article. The figures below are measured, except where stated.

Calendar month, from November 6 to December 6:

* 26 pull requests merged.
* 112 GitHub Actions runs, with 10.8 runner hours. Parallel jobs are counted separately. The wall clock time of the runs is about 9.6 hours.

Agent wall clock time, measured since December 4:

| Run | Wall clock time |
|---|---|
| 003b, chord decisions | 13.1 min |
| 003c, voicing, rendering and reduce | 24.6 min |
| Documenter run | 38 s |
| Work title (PR #32) | 19.8 min |
| 003d, keys, Roman numerals and level 2 | 49.8 min (PR opened at 37 min) |
| Total | 1 h 48 min |

Estimate for the whole project: 5 to 10 hours of agent time. Confidence is low. The estimate extrapolates the measured rate of 25 to 50 minutes per large slice (1200 to 1700 lines). Earlier slices were smaller but needed more back and forth, because of music21 bugs, the turn to Fessel's model and Codex corrections.

Not counted: the main conversation's own work (corpus probes, specs and coordination), the OCR transcriptions of Fessel's articles and the local test runs.

Reading: the machine work over the month adds up to probably less than one full day. The rest is Nico's time for musical decisions, review and merges. The process keeps that time on purpose.

### Comparison with the black box experiment

The compute figures led Nico to the black box experiment. It is a separate repository in which the development is handed off entirely, measured from the first commit. Its purpose is to compare two things: the calendar compression, and the loss of the musical interventions that changed the course of Aretz Texture. Those interventions include the turn to Fessel's model, the full closeness scale, sevenths read by their third and seventh, and the recognition of Cmaj7#5.

Nico wants the experiment to use a domain less specialized than music. The domain is not chosen yet.

### Dependabot

* Dependabot PR #3 (setup-uv from 6 to 7) and PR #4 (checkout from 4 to 7) were reviewed. No breaking change applies. The workflow uses `pull_request` and `push`, not `pull_request_target`, and only `enable-cache` is passed to setup-uv.
* Both pull requests are behind main and wait for a rebase.

## Decisions

* Spec 003 is closed with slice 003d. Its key, Roman numeral and level 2 behavior is merged.
* Textures with more than four planes are reduced, not refused. Nico gave this direction, and spec 004 will be written after his study.
* The work title, subtitle and composer appear in the output files.
* Process: check the state of a pull request before adding work to it.
* The compute time is measured as described above, and the article keeps the two measures apart: runner hours and agent wall clock time.

## Open items

* Nico's answer on the key per phrase, and whether spec 003e is opened.
* Nico's criterion for spec 004, after his study of the works, the bibliography and his own method.
* Confirmation of the six decisions of slice 003c and the eight decisions of slice 003d.
* Rebase of Dependabot PRs #3 and #4.
* Choice of the domain for the black box experiment.

## Notes for the article

* The compute figures use two measures that must not be merged: GitHub runner hours, which count parallel jobs separately, and the agent wall clock time. The estimate for the whole project is marked as low confidence.
* The key result of phrase 3 and phrase 6 is a case where the code is correct and the criterion is the limit. music21 gives the same keys with the same profiles. The disagreement is musical, not technical.
* The title defect was found by the musician, who read the output in Sibelius. No test covered it. The same review produced the direction on textures with more than four planes.
* The branch mistake on PR #32 is a process error. It was caught during the work, and it adds to the lesson from the squash merge recorded on December 4.
* The black box experiment is a method question: what is lost when the musician's interventions are removed from the process.
