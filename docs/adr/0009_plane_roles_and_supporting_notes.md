# ADR 0009: plane roles and supporting notes for textures of more than four planes

Date: December 8, 2026
Status: Accepted, December 24, 2026, with spec 004 (slice 004a)

## Context

Spec 003 voices only phrases of exactly four planes; 17 of the 350 corpus chorales have phrases of five to ten planes and are refused at voicing, although their harmony is already read. That reading hears every plane alike: the timpani A2 under the vocal bass G3 of BWV 29.8, bar 6, beat 3 sets the inversion (`A7` instead of A7/G), the timpani D of BWV 91.6, bar 8, beat 1 makes A minor unidentified, and flute figuration makes many short unidentified windows in BWV 161.6. Nico's draft of December 8, 2026 asks for rules that keep the lines that organize the passage and the notes that explain its harmony: melody and bass chosen per stretch, the bass line kept distinct from the lowest sounding note, the harmonic contribution of an instrument judged before choosing voices, inner voices from source lines with octave transfer, and percussion and pedals classified by passage.

These are project decisions that change musical results, so they are recorded here (AGENTS.md), as ADR 0005 and ADR 0007 did for specs 002 and 003. ADR 0008 is reserved by the cadence ADR on another branch.

## Decision

For the chorales, in phrases of more than four planes, and until a later ADR replaces any of them:

1. **Every plane of a phrase gets a role** after spec 002 has identified the planes: melody, bass, inner line, doubling, harmonic filler, pedal or percussion, with the rule that assigned it. Roles are the function of each stratum (Fessel 2000, p. 84: strata are characterized by their function), not the classification of parts that ADR 0004 replaced: they never form, split or join planes.
2. **Part names are evidence of timbre and of the melody's carrier**, read only to assign roles, by their first word (instrument names carry no evidence in the corpus): whether a stream is sung or played (Fessel's timbral similarity and dissimilarity, architecture section 5), which instrument is percussion, and which part sings the soprano. The melody plane holds the vocal soprano (Soprano 1 when there are two); the bass plane holds the vocal bass, else the continuo. A phrase without them is left to slice 004b.
3. **Phrases of at most four planes keep spec 003**: roles by register (ADR 0007, reading 12), every note counting, the same windows and voicing.
4. **Kept and supporting notes.** The notes of vocal streams and of the bass plane count for the harmony as in spec 003. The notes of other instruments are supporting notes, judged tactus by tactus (decided by Claude on December 25, 2026, pending Nico's confirmation): the part of a note inside one tactus counts when its pitch class sounds for at least one tactus inside it, adding the time its voice sounds that pitch, ties and repetitions included, to the time any kept stream sounds that pitch class as a chord tone, so that a kept passing tone adds nothing (decided by Nico on December 26, 2026) (a typed setting, at most 1; decided by Nico on December 25, 2026, for the G of horn 2 and the alto at BWV 252 bar 4 beat 1), or it doubles a pitch class of the kept notes sounding where the part starts, or it is a chord seventh that its voice resolves down by step, with the next note or with the first note at or after the next tactus onset, so that an ornamented resolution counts (theory: the seventh of a seventh chord resolves down by step in common practice voice leading). Otherwise that stretch is a supporting ornament, removed like a passing tone. A pedal's notes count only by doubling. The tactus is the unit because horn 2 of BWV 91.6 fills bar 5 with separate eighths on D, the root, which judging each tied note once at its onset gets wrong.
5. **Percussion never counts for the harmony.** Its notes are recorded in each window as reinforcing (a chord tone's pitch class) or as an accent.
6. **The bass line and the lowest note stay distinct** (extends ADR 0007, reading 12): the bass voice is the plane with role bass; the reading's inversion follows the lowest counting chord tone; when their pitch classes differ the voiced chord records the source's lowest note.
7. **Voicing by roles, without a cost**: the soprano is the melody plane's note and the bass the bass plane's; alto and tenor are the pair of other plane notes that best covers root, third, seventh and fifth, in that order, then keeps vocal lines, then continues the previous chord's streams, then needs fewer octave transfers. Only instrumental notes are moved by octaves, to fit between the outer voices; vocal lines keep their pitch and their crossings. Every voice records its source stream and transfer.
8. **Phrases with an instrumental stretch** (melody or bass plane silent for two tactus spans or more while an instrument attacks; voices entering one after another make none, decided by Claude on December 25, 2026, pending Nico's confirmation) are not voiced in this version.

The thresholds live in typed settings (`analysis/settings.py`): `PlaneRoleSettings` and `NonChordToneSettings.minimum_supporting_chord_tone_duration`.

## Rationale

* **The harmony of the reduction should be the choir's harmony with what the instruments add to it**, not every sound alike. Duration, doubling and the resolution of a seventh are the three things the draft names to decide whether a short note belongs to the chord, and they are measurable from the score.
* **Names are the only evidence in the corpus of which line sings the chorale melody**: a descant above the soprano is higher, and in BWV 161.6 it is higher in most beats (draft). Timbre is one of Fessel's association and dissociation factors, and the instrument of a part is how the architecture measures it.
* **Leaving four plane phrases alone** makes the 333 chorales a fixed regression test for this change: any difference there is a bug.
* **Priority rules before a cost** give a first version that can be checked against the draft's cases one by one; the cost of architecture section 7 (slice 004c) is tuned against it.

## Consequences

* `PhraseTexture` gains its roles; `HarmonicWindow` gains its percussion notes; `NonChordToneKind` gains `SUPPORTING_ORNAMENT`; `VoicedChord` gains sources, the source's lowest note and the omitted chord tones. Existing constructions keep working, except test builders of `PhraseTexture`, which use `register_roles`.
* The committed readings change only in phrases of more than four planes; two committed files are added for the roles and the voicings.
* Thirteen chorales become voiceable (if the measurement of spec 004, section 7 confirms them); four wait for 004b.
* A chorale whose parts are not named as voices or instruments falls back to register and is refused; BWV 41.6, which encodes voice and instruments in single parts, needs another reading in 004b.

## Alternatives considered

* **A database of reference melodies** to find the melody: a new dependency with no source in the corpus.
* **Register alone** for every role: the descants of BWV 161.6, 172.6 and 70.11 would become the melody.
* **Every note counts** (spec 003 as it is): keeps the timpani in the bass and the figuration in the harmony.
* **Duration alone for supporting notes**: drops the eighth note seventh of BWV 70.11, bar 2, beat 2, which the draft keeps.
* **A cost based voicing now**: needs weights that only practice can tune; it is slice 004c.

## References

Fessel, P. (2000). Condiciones de linealidad en la música tonal. *Arte e Investigación*, *4*(4), 84 to 89. https://sedici.unlp.edu.ar/handle/10915/18668

Spec 004, `docs/specs/004_more_than_four_planes.md`. ADR 0004, ADR 0005, ADR 0007. Nico's draft of December 8, 2026.
