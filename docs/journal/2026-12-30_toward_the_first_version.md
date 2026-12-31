# Journal: toward the first version

Dates: December 24 to 30, 2026
Phase: F1, spec 003 closed with its cadence (003e); specs 004 and 005 implemented; release 0.1.0 prepared

## Goal

Nico finished his exams and set the goal of a first version. The scope is decided: version 1 is the Bach chorales well resolved, and other repertoires come after.

This entry covers December 24 to 30: the keys of the phrases, the textures of more than four planes, the tensions, the first corrections after opening the output in Sibelius, and the documentation of release 0.1.0.

## What happened

### Keys per phrase: the cadence (spec 003e, PRs #35 and #37)

* PR #35 proposed slice 003e, and Nico approved it on December 24. The final chord of a phrase limits the keys the phrase can take, and the key profile chooses among them.
* PR #37 implemented it the same day. Against main, 448 of the 2143 phrases change key, 113 of them in last phrases. The six keys of BWV 66.6 are the ones targeted in the spec.

### Textures of more than four planes (spec 004, PRs #36, #38, #50, #51)

* Spec 004 was approved and merged in PR #36 on December 25. Each plane gets a role, and textures of more than four planes are reduced, not refused.
* Slice 004a1 (PR #38) judges the notes of the other instruments as supporting notes, tactus by tactus (ADR 0009).
* After listening, Nico found that this rule had lost the seventh of ii65 at BWV 252, bar 4, beat 1: the G held by horn 2 and the alto. The amendment of PR #38 adds to a supporting note the time that a kept chord tone sounds the same pitch class, so the seventh stays.
* Slice 004a2 voices the chorales by roles. Part 1 (PR #50) is merged; part 2 (PR #51) is open. Its description reports 13 of the 17 chorales with more than four planes voiced in full, and 4 refused for instrumental stretches (BWV 41.6, 248.9, 248.23 and 248.42). Nico's listening check of six of the voiced chorales is still open.

### The principle behind the tensions (spec 005, PRs #39 and #41)

* A seventh or a ninth is sometimes a tension and sometimes a color tone. A reduction that drops them hides a feature of the work from a student. Nico made this the principle of spec 005 on December 25: tensions are classified internally and kept as notes, and the chord labels do not change (ADR 0010).
* Spec 005 was merged in PR #39 on December 26.
* The regression guard (slice 005a, PR #41) lists every pitch class that sounds without a gap for half a tactus or more and that the reduction does not keep. It has 2630 lines, 2440 of them suspensions. Before the guard, the 331 four part chorales had 2329 suspensions on main, which the reduction removed.

### The rules and their contradictions (slice 005b, PRs #42 and #43)

* Slice 005b implements the classification. It stopped on contradictions between the approved rules and the corpus. Spec 005, section 7, lists five, each measured with probes before any code changed.
* Nico decided on the contradictions on December 26: a held note is judged at every tactus onset, and the appoggiatura rule no longer takes a chord member. Some of the other decisions of those days were made by Claude and are marked as pending Nico's confirmation.
* The classification went in PR #42, and the protection of the notes under a fermata in PR #43.

### Bugs found by property tests, not by the corpus (PRs #44, #45, #49)

* PR #44 (December 27): the order of the parts could decide the roles. With a five part case, 40 of the 120 orders gave other roles. Ties of register are now broken by part names.
* PR #45 (December 27): an instrument doubling a kept tenor A an octave higher was read as a suspension, and added a pitch class.
* PR #49 (December 30): a doubling of a resolving note held the harmony under it, and turned a color tone into an appoggiatura.

### Tensions in the reduction (slice 005c, PR #47, December 29)

The reduction writes the tensions as notes inside the chord. BWV 66.6 shows its suspensions as two notes in one voice, with the chord names of the resolution.

### BWV 66.6, bar 7: three versions of one rule (PR #48, December 29)

Nico heard BWV 66.6, bar 7, beat 1 read as `E#dim7/B`, where the expected reading is `G#m7b5/B`, a half diminished chord from ii65 to V. The fix went through three versions.

1. The first rule read every change of the lowest note as leaving the harmony. It turned 300 candidates into color tones and left 16 identified stretches unidentified. Nico rejected it.
2. An adjustment proposed by the main session kept an ornamental lowest note in the harmony. The main session had not checked it on the target case before proposing it, and on that case it kept the wrong reading. Nico replaced it the same day.
3. The approved variant: a passing bass leaves the harmony only when another voice sounds its pitch class at that instant. It fixed both the target case and the regression that the first rule had caused.

Nico chose not to let functional syntax decide these readings, in order not to normalize Bach.

### The first output opened in Sibelius (PRs #52, #53, #54, December 30)

* The reduction read back correctly in music21 and opened well in MuseScore. Nico opened it in Sibelius, where both hands appeared on the upper staff. Sibelius merges equal MusicXML voice numbers across staves, and the lower staff used voices 1 and 2.
* PR #52 gives the lower staff voices 5 and 6. Nico confirmed in Sibelius that a file of BWV 161.6 with this numbering shows both staves correctly.
* Sibelius also imported the piano as a single staff instrument with no name. PR #53 proposed naming the grand staff part Piano, and Nico approved it on December 30. PR #54 implements it. Its check in Sibelius is still open.

### Documentation for release 0.1.0 (this PR)

* The README describes what the tool does on main, its limits and how to run it.
* `CHANGELOG.md` is created, with the 0.1.0 entry.
* ADR 0011 is added with status Proposed: a hosted web application as the interface for musicians. The architecture document points to it in sections 2, 11 and 12.

## Decisions

* The first version is the Bach chorales well resolved. Other repertoires come after (Nico).
* The cadence limits the keys of a phrase (spec 003e, approved by Nico on December 24).
* Tensions are kept as notes in the reduction, and the chord labels do not change (ADR 0010, Nico, December 25).
* The notes of other instruments are supporting notes, judged tactus by tactus (ADR 0009, decided by Claude on December 25, pending Nico's confirmation).
* The lower staff uses voices 5 and 6, and the grand staff part is named Piano (PRs #52 and #53, approved by Nico).
* The interface for musicians is proposed as a hosted web application, with the command line kept for development (ADR 0011, Proposed).
* Process: an agent that finds a contradiction in the approved rules stops and reports it, with measurements, before it changes the code.

## Open items

* Nico's confirmation of the decisions marked "pending Nico's confirmation" in spec 004, spec 005 and ADRs 0009 and 0010.
* Merge of PR #51, then Nico's listening check of criterion 31 of spec 004: BWV 27.6, 251, 70.11, 29.8, 161.6 and 252.
* Check in Sibelius that the grand staff part is named Piano (PR #54).
* Nico's review of the key of each phrase of BWV 66.6 in Sibelius (criterion 40 of spec 003e), and of the first output with tensions (spec 005, section 7).
* Acceptance or rejection of ADR 0011. Framework, hosting and running costs of the web interface remain open.
* Tag of version 0.1.0, after this PR is merged.

## Notes for the article

* The guard file checks results, not rules. It shows what a reduction loses, and it would have shown the BWV 252 loss of the seventh before the merge.
* Agents stop on contradictions instead of improvising. Slice 005b stopped on five of them, and each went to Nico with its measurement. It cost time, and it kept the musical results from changing without a decision.
* The main session made an error on BWV 66.6: its adjustment was proposed without checking the target case, and it undid the fix. Measuring the target case caught it, and the approved variant fixed both the case and the regressions.
* Tests that pass on the reread file can miss what a musician sees. The voice numbers read back correctly in music21 and opened well in MuseScore, but Sibelius showed both hands on one staff. Nico found it by opening the output.
* Figures for the article: 448 of 2143 phrases change key; 2329 suspensions in the 331 four part chorales were removed by the reduction on main before the guard.
