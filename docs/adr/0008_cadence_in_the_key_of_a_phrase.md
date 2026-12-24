# ADR 0008: the cadence in the key of a phrase

Date: December 8, 2026
Status: Accepted, December 24, 2026, with slice 003e of spec 003

## Context

ADR 0007, reading 9, finds the key of a phrase as the one of the 24 whose Krumhansl and Kessler profile correlates best with the durations of the pitch classes of the phrase. Reading the keys of BWV 66.6 after slice 003d (journal of December 6, 2026), three of six phrases are doubtful: phrase 2 reads E major and ends on A, where A major with V6, I, V, I reads better; phrase 3 reads C sharp major and ends on F sharp minor; phrase 6 reads F sharp major because of the Picardy third, so the B minor chord before it becomes iv in a major key. The code is correct, since music21's own Krumhansl and Kessler solver gives the same keys. The limit is the criterion: it weighs durations only, over phrases about two bars long, and gives the cadence no weight, although the rationale of ADR 0007 already says that a phrase normally cadences in the key that governs it.

Chord identity does not depend on the key (ADR 0006; `identify_chord` takes only a window, and every level 1 event is computed before any key), so the final chord of a phrase can inform its key without circularity.

Measured on December 8, 2026 with a probe of the rule (spec 003, section 3.12): it fixes phrases 2 and 3 of BWV 66.6, moves phrase 4 from F sharp minor to A major, and leaves phrase 6 in F sharp major unless the last phrase decides the Picardy test by the key signature (open questions 7 and 8 of slice 003e). Over the corpus, 442 of the 2143 phrases change key.

## Decision

For the chorales, extending ADR 0007, reading 9 (spec 003, section 3.12):

1. **The final chord limits the key** (theory: a cadence confirms the tonal center, Caplin 2004, p. 70; Quinn 2010 finds cadential progressions the most key defining in the Bach chorales; the filter is project). The reading of the last level 1 event of a phrase gives a set of candidate keys, and the key profile chooses among them, with the exact ranking and tie breaks of spec 003, section 3.6. No weight is added to the correlation.
2. **Readable final chord** (theory: a cadence closes on a stable consonant triad, Caplin 2004, p. 70; the restriction is project): a major or minor triad, in any inversion. Any other reading leaves all 24 keys, so the key is the one of reading 9.
3. **Tonic reading** (theory, as 1): the key on the root of the final chord, minor for a minor triad, major for a major triad unless the Picardy test says minor.
4. **Picardy test** (theory: the Picardy third is a major tonic chord ending a section in a minor key, frequent at the end of Bach's minor key chorales; the test is project): a major final chord is a Picardy third when, before it in the phrase, its minor third sounds longer than its major third; on equal durations, when the key signature spells the third above its root as a minor third. In the last phrase of a piece the key signature alone decides (decided by Nico on December 24, 2026).
5. **Half cadence reading** (theory: a half cadence ends on the dominant, a stable major triad, Caplin 2004, p. 70): a major final chord also allows the major and the minor key a perfect fifth below its root.
6. **The last phrase of a piece ends on its tonic** (project, decided by Nico on December 24, 2026): it has no half cadence reading.
7. Both behaviors are settings of `KeySettings` (`cadence_limits_key`, `final_phrase_closes_on_tonic`), so the plain reading of ADR 0007 remains available for comparison.

## Rationale

* **The cadence is the musician's evidence for the key of a phrase.** Students and analysts name the key of a chorale phrase by where it cadences; the key profile describes the pitch content, which in two bars can lean to the key of IV or V.
* **A filter keeps the reason readable and the arithmetic exact.** The result is "the key in which the last chord is tonic or dominant that best fits the notes". An additive weight would need a number with no source, of another unit than the correlation, which the exact ranking of spec 003 cannot add without square roots.
* **The filter changes only what the cadence contradicts.** When the key of reading 9 is a candidate it is still the result, so a phrase that already reads well keeps its key, and the corpus diff shows exactly the phrases where cadence and notes disagree.
* **The penultimate chord is not read.** The same two chords are an authentic cadence in one key and a half cadence in another (A7 to D is V7 to I in D and V7 of V to V in G); only the rest of the phrase tells them apart, which is what the profile measures among the candidates.

## Consequences

* Keys and Roman numerals change in the phrases whose final chord is neither tonic nor dominant of their 003d key; windows, chord readings, level 2 and voicing do not. The committed evaluation file shows each change.
* A phrase that ends on a minor triad is always read in the minor key on its root, a deceptive cadence at a fermata included.
* A phrase whose final sonority is unidentified, most often a lone third, keeps the key of reading 9. Reading a final lone third as a triad is left to a later decision.
* A phrase that closes on IV through I7 is read in the key of IV, which shows the tonicization in the key label.
* `phrase_key` gains a keyword parameter with a default; `analysis/cadences.py` is new and pure; no new dependency.

## Alternatives considered

* **An additive weight for the cadence.** Rejected for this version, for the reasons above; it remains possible if the review shows the cadence winning where the notes should.
* **Reading the cadence type from the last two chords** (authentic, plagal, half, deceptive). Ambiguous without the key, as above, and larger.
* **Other profiles** (music21's default, Aarden and Essen, agrees with the musical reading in phrases 2 and 3 of BWV 66.6 and reads B minor in phrase 6). A different profile changes all phrases for reasons a musician cannot read in the score, and still ignores the cadence.
* **A key per cadence instead of per phrase, or a sliding key window** (ADR 0007, alternatives). Larger, and it would change the domain of the key that the evaluation and the labels rely on.

## References

Caplin, W. E. (2004). The classical cadence: Conceptions and misconceptions. *Journal of the American Musicological Society*, *57*(1). Page 70: "It is thus the role of a cadential progression to confirm a tonal center as such"; the half cadence's dominant must remain "a stable, fully consonant triad". Page 71: the plagal progression is not a genuine cadence in the classical repertory. Checked December 8, 2026. The rule does not distinguish plagal from authentic endings, so this point does not affect it.

Quinn, I. (2010). Are pitch-class profiles really "key for key"? *Zeitschrift der Gesellschaft für Musiktheorie*, *7*(2), pages 151 to 163. A key finding model trained and tested on the Bach chorales, which finds that the most key defining progressions are those associated with cadences. Checked December 8, 2026.

"Picardy third", Wikipedia: a major chord of the tonic at the end of a section in a minor key or mode; many of Bach's minor key chorales end with one. Checked December 8, 2026; a textbook source (for example Aldwell and Schachter) should replace it when checked.

Krumhansl, C. L. (1990). *Cognitive foundations of musical pitch*. Oxford University Press. (As in ADR 0007.)
