# Journal: chord decisions, stacked pull requests and the first reduction

Dates: December 4 and 5, 2026
Phase: F1, spec 003 (slices 003a to 003c)

## Goal

Merge the two slices of spec 003 that were open (harmonic segmentation in 003a and chord identity with chord symbols in 003b), settle the musical reading of the chords that the corpus exposed, and produce the first reduction of a chorale that can be opened in Sibelius (003c).

## What happened

### Context

* Nico resumed after a week spent on other priorities. The chat session first had no GitHub access to the repository. The repository was attached again and cloned again, and the work continued from there.
* PR #28 had been merged on December 1. It made CI run its jobs in parallel, which brought a full run from about 15 minutes to about 2.5 minutes.

### PR #27 (003a) and the squash merge

* PR #27 (harmonic segmentation) was behind main. Claude updated the branch through the GitHub API. CI passed in about 2 minutes and Codex found no issues. Nico merged it as a squash.

### PR #29 (003b) and the rebase after a squash

* PR #29 (chord identity and chord symbols) was based on the 003a branch. Because #27 had been squashed, #29 showed conflicts with main, although its content was not in conflict.
* Claude rebased only the five 003b commits onto main with `git rebase --onto origin/main <old 003a head>`. Before doing so, it checked that the source tree of the 003a work in main was identical to the old 003a branch. The rebase had no content conflicts. The 804 fast tests and CI passed, and Nico merged #29.
* Lesson for the process: stacked pull requests combined with squash merges need a rebase onto main after each merge. A squash creates a new commit, so the commits of the next branch no longer have the old branch as their parent.

### Musical decisions of December 4

Nico made four decisions on the reading of chords. They are recorded in spec 003, in ADR 0007 (reading 8) and in the glossary.

1. A lone third is unidentified and is shown as `?`. Telling C E as C major from C E as an incomplete A minor needs harmonic context, which a single window does not have.
2. A seventh chord without its fifth is read by its third and its seventh, which give the chord its character. The absent fifth is diminished under a diminished seventh and perfect otherwise. A minor third with a minor seventh therefore reads as minor seventh, not as half diminished. Claude recommended this reading and Nico accepted it.
3. Nico read the group "major triad plus a minor sixth" as an augmented major seventh chord: C E G# B, written Cmaj7#5. He noted that this may be a harmonic expansion worth annotating. He chose to add it to the vocabulary so that it stays visible in the output. A later spec on accented non chord tones may read some of these cases as appoggiaturas instead.
4. Chords formed only by simultaneous unaccented passing tones keep disappearing from level 1, because those notes do not belong to the harmony.

### Implementation and corpus effects

* The implementer applied the four decisions with tests written first.
* Over the 350 chorales, 692 lone thirds became `?`. 28 diminished sevenths without fifth and 65 augmented major sevenths became named chords. The number of augmented major sevenths is higher than the 47 counted at first, because 18 windows use other spellings and were found once the rule was applied to all of them.
* The share of unidentified windows went from 8.8% to 12.0%.
* music21 10.5.2 writes the new chord as C+M7. Compared with music21, 16151 of the 16472 identified windows have the same symbol. The other 321 are declined by music21, which declines all seventh chords with three names. None is named differently.
* 122 of the 686 minor seventh windows lack their fifth. This number is to be revisited when deciding between m7 and half diminished.
* Two errors in the spec were corrected. The text said "nine qualities" where there are ten. It also listed BWV 66.6 among the corpus chorales, but BWV 66.6 is not one of the 350 distinct corpus chorales, so its line is not in the committed file.
* Nico merged #29.

### Estimate

Nico asked for an estimate of a first version "if we push". Claude estimated about one week to the first reduction that can be opened in Sibelius, which is the end of 003c, and about two weeks to close spec 003. The main risks are Nico's response time and the voicing. "First version" means a working reduction of the Bach chorales. It is not yet a version for other musicians.

### Slice 003c (PR #30)

* PR #30 covers voicing, rendering and the `reduce` command. It adds about 1236 lines in 18 files. CI is green, with 863 fast tests and 20 slow tests.
* A hypothesis property found a counterexample. A 13/4 chord in 3/4, written as three tied notes, read back as three separate events. This disproved the assumption in the spec that the reduction need not split durations. The reduction now splits chords into writable note values.
* `read_score` did not ignore `<harmony>` elements, because music21 reads them as chords. This was fixed in ingestion, so the reader skips chord symbols.
* Corpus results: 333 of the 350 chorales are voiced and 17 are refused, because they have more than four planes. 332 of the 333 round trip without differences. BWV 324 differs only in an irregular ten quarter bar. The existing piano round trip already fails on that bar, so the difference is not new.
* The reduction of BWV 66.6 has ten bars (pickup bar 0 and bars 1 to 9), two staves with two voices each, 34 chord symbols above the upper staff, and it ends on F# in bar 9 under the fermata.
* Opening the output in Sibelius (criterion 23) is left to Nico.

### Delegated decisions

Before going to sleep, Nico delegated the musical decisions of 003c to Claude, to be reviewed in the morning and adjusted if he disagrees. This introduces a new working mode. Each decision taken this way is marked in the spec with "(decided by Claude on December 5, 2026, pending Nico's confirmation)" and listed in the PR. The six decisions in PR #30 are:

1. Note values: a chord is split into tied pieces that are each a plain, dotted or double dotted value, longest first, after the split at bar lines. This resolves a contradiction in the spec, where section 3.7 says the reduction splits at durations that are not one note value and section 7 says it does not need to.
2. The bars of the refusal message come from the textural analysis, which the command passes to the error message.
3. The key signature of the lowest plane is taken from the part that holds the lowest plane. The last part is not always the bass.
4. Unidentified sonorities are voiced, but they carry no chord symbol. The alternative was to leave a gap.
5. A fermata on a tied or split chord goes on the first piece only.
6. The type of `chord_names` is `tuple[ChordSymbolMark, ...]` in 003c and is widened in 003d.

## Decisions

* Chord reading: a lone third is unidentified, a seventh chord without fifth is read by its third and seventh, and the augmented major seventh is named and kept visible (ADR 0007, reading 8).
* Process: stacked pull requests are rebased onto main after each squash merge.
* Process: musical decisions may be delegated to Claude for review the next morning. They are marked in the spec and listed in the PR, with the pending confirmation stated.

## Open items

* Nico confirms or changes the six decisions of PR #30 and the delegated decisions marked in spec 003.
* Nico opens the BWV 66.6 reduction in Sibelius (criterion 23 of spec 003c).
* Decide between m7 and half diminished for the 122 minor seventh windows that lack their fifth.
* Decide whether accented non chord tones read as appoggiaturas in a later spec.
* Decide whether the augmented major seventh chord needs an annotation as a harmonic expansion.
* Close spec 003 with slice 003d (key, Roman numerals and level 2).

## Notes for the article

* A stacked pull request that is squashed leaves its successor with a parent that is not in main. Rebasing only the successor's own commits onto main, after checking that the content of the squashed work is identical, resolved it without conflicts. The check before the rebase is what made it safe.
* The first count of augmented major sevenths (47) missed 18 windows written in other spellings. The corpus count (65) came only after the rule was checked against every spelling in the corpus.
* The decision on the lone third came from the musician, not from the code. The agent could show what each reading does to the corpus, but the reading itself needed a musical judgment about context.
* A property based test disproved an assumption of the spec: the 13/4 counterexample showed that the reduction cannot rely on music21 to choose the note values. The spec was then corrected to match.
* The delegation of decisions to Claude is a new working mode. The article should record how many of the decisions are accepted by Nico without change and which are changed on review.
