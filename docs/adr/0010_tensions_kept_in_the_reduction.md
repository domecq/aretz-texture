# ADR 0010: tensions kept in the reduction, color tones kept in the harmony

Date: December 25, 2026
Status: Accepted, December 26, 2026, with slice 005b of spec 005, as amended by Nico that day (readings 2, 3 and 8)

## Context

ADR 0007 gives a sounding note two fates: a chord tone, or a non chord tone removed from the harmony. Reading 6 replaces a suspension by its resolution from its tactus onset ("resolved directly", decided by Nico on November 26, 2026), and reading 5 leaves accented passing tones and appoggiaturas as chord tones. Two consequences surfaced on December 25, 2026. A student reading the reduction of a Bach chorale never sees its suspensions (9 8, 4 3, 7 6). And a seventh of color can be lost: at BWV 252, bar 4, beat 1 the seventh G of `Am7/C ii65` is held by horn 2 for the first eighth and by the alto from the second, and slice 004a1, which judges each instrumental note alone (ADR 0009, reading 4), drops it to `Am/C`. At the end of BWV 161.6 the only third of the final E major chord is the recorders' resolution G#5, an eighth under a fermata, which the same rule removes.

Nico decided on December 25, 2026 that every dissonance is classified by what it does (color, tension or surface ornament, weighing metric position, duration against the tactus, preparation, when and how it resolves, and how many voices sustain the pitch class); that tensions are kept as notes in the reduction at levels 1 and 2; that labels do not change and name the harmony a tension resolves into; and that a committed file guards against losing a strong pitch class. He asked for it in the first version, before slice 004a2. These readings change musical results, so they are recorded here (AGENTS.md).

## Decision

For the chorales, and until a later ADR replaces any of them. Each reading says whether it is **Nico**'s decision, **theory** (with source) or **project**.

1. **Three functions of a dissonance** (Nico). **Color**: a chord member, which sounds through its window or resolves only when the harmony changes; it is a chord tone and names the chord. **Tension**: a dissonance that resolves inside its harmony; it counts as its resolution from its tactus onset, so the chord names the harmony it resolves into, and the reduction shows it. **Surface ornament**: passing, neighbor and anticipation (ADR 0007, reading 5), and the supporting ornament of ADR 0009; removed at levels 1 and 2.
2. **Tension candidates** (theory: common practice voice leading, Aldwell, Schachter and Cadwallader 2011, Kostka, Payne and Almén 2018; thresholds project). A **suspension** as in ADR 0007, reading 6, with two changes. Its preparation is valid when consonant or when its verticality is a chord of the vocabulary (project), so that the root of a cadential six four or a chord seventh can prepare a 4 3. And a held note is judged at every tactus onset while it sounds, the first at which it is dissonant deciding, not only the first after its attack (Nico, December 26, 2026), so that a note held across several beats before it clashes is found. This changes the rule of spec 003, for every stream. An **appoggiatura**: attacked at a tactus onset, unprepared, dissonant there, and resolving by melodic step up or down within half a tactus by default; by its function it includes the accented passing and neighbor tones (replaces the last sentence of ADR 0007, reading 5, for these). It is judged against the harmony, that is, with suspensions read as their resolutions and percussion left out, and a note that is then the root, third or fifth of a chord of the vocabulary is a chord member and no appoggiatura (Nico, December 26, 2026): dissonance between two voices is mutual, and without this the chord member beside a dissonance was read as the dissonance.
3. **The fate of a candidate** (project, after Nico's criteria), in order: when its verticality is a major or minor triad in second inversion it is a chord tone, since the cadential six four is a chord of its own (Nico, November 26, 2026); when another voice sounds its pitch class both at the tactus onset and at the resolution it is a color tone (Nico, December 26, 2026: a voice that only arrives there with the resolution sustains nothing); when the harmony holds until the resolution (the resolution falls inside the tactus, or the lowest pitch class of the other voices is the same then as at the tactus onset) it is a tension; otherwise, when its verticality is a seventh chord it is a color tone (a prepared chordal seventh, which ADR 0007 read as a suspension), and when not, a tension (a suspension with a change of bass).
4. **Protections** (project). The resolution of a tension is never a passing tone, neighbor tone or anticipation. A note under a fermata is never a surface ornament. A note removed as a surface ornament that sounds at a tactus onset is a color tone when its pitch class, carried by two or more streams without a gap, sounds for half a tactus or more from that onset: the BWV 252 case. These run after the supporting note rule of ADR 0009, reading 4, whatever its wording (spec 004, section 4.4, and its amendment on PR #38).
5. **Tensions are judged in kept streams** (project). In phrases of more than four planes, the notes of supporting streams keep the classification of ADR 0009, reading 4, with only the protections of reading 4 above; a flute figure is not a chain of appoggiaturas.
6. **Labels are unchanged** (Nico): chord symbols and Roman numerals with inversion figures, computed from the chord tones; a tension is not named. **No new chord quality** (project, after a reading of the committed file: three dominant ninth sonorities among 2255 unidentified windows, two of them resolving within half a tactus): ADR 0007, reading 8 is unchanged.
7. **The reduction shows tensions** (Nico; the writing project). In harmonic rhythm a voice sings, inside one chord, its chord pitch, then each tension of its own stream as the dissonance and its resolution, cut at the chord's end; each part is attacked and written in note values as spec 003 writes a chord. Level 1 shows them as level 2 does; surface ornaments are removed at both levels. In phrases of more than four planes a voice shows the tensions of its source stream, moved by its octave transfer. This replaces "resolved directly" of ADR 0007, reading 6, for the reduction; the harmony is still read from the resolution.
8. **A regression guard** (Nico; the definition project): `tests/eval/expected_lost_pitch_classes.txt` lists every pitch class that sounds without a gap for half a tactus or more from a tactus onset, in streams other than percussion, and that is neither a chord tone of the window there nor the dissonance of a tension. A suspension of a supporting stream, which is no tension (reading 5), is listed with that as its reason (Nico, December 26, 2026). Its threshold is a setting of the evaluation, not of the analysis.

The thresholds live in typed settings: `NonChordToneSettings.maximum_appoggiatura_duration` and `minimum_sustained_pitch_class_duration` in `analysis/settings.py`, and `LostPitchClassSettings.minimum_strong_duration` in `eval/lost_pitch_classes.py`.

## Rationale

* **A reduction for study must show what makes a chorale sound like Bach.** Suspensions and accented dissonances are among the traits a student looks for; removing them made the reduction correct in its chords and poor in its voice leading. Naming the resolution's harmony keeps the chord names stable and the dissonance where a musician reads it, in the notes.
* **Function, not interval names.** The same seventh is a color tone in ii65 and a suspension in a 7 6; the same fourth is a suspension over V and a chord tone in a six four. The tests read what the note does: whether the bass holds through the resolution, whether another voice keeps the pitch class, whether the verticality is a chord of the vocabulary. Each is measurable from the score and explains itself in a musician's terms.
* **Composing with ADR 0009 by protection, not by rewriting it**, keeps 004a1 and its amendment reviewable on their own, and makes the BWV 252 case hold under either wording.
* **The guard watches the result, not a rule.** Any later rule, of any slice, that drops a strong pitch class shows as a new line in review; with the guard, the BWV 252 regression would have been seen before merging.

## Consequences

* `NonChordToneKind` gains `APPOGGIATURA`; `NonChordTone.resolution` is given for every tension kind; `HarmonicWindow` gains its tensions by plane and its color tones; `SoundingNote` gains `fermata`; `VoicedChord` gains its tensions; `VoiceName` enters the core before 004a2, which reuses it. Existing constructions keep working.
* Readings change in the four part chorales too: undetected 4 3 and 9 8 windows become the chord of their resolution, prepared sevenths read as suspensions become seventh chords, and accented dissonances resolving within half a tactus stop making unidentified sonorities. The committed reductions file shows each change, and two committed files are added, the guard and the tensions.
* The reduced score has more notes: a chord with a tension writes two notes in that voice. Every note still traces to the source.
* Architecture section 11, "Suspensions and anticipations: shown, or resolved directly?", is closed: tensions are shown and named by their resolution; anticipations are surface ornaments and are removed.
* Spec 004, section 4.6 gains, when 004a2 starts, the paragraph of spec 005, section 3.7 on tensions of a voice's source stream.

## Alternatives considered

* **Keep "resolved directly"** (ADR 0007, reading 6): the chords stay right and the student loses the suspensions; Nico rejected it.
* **Name the tension in the label** (`Dsus4`, figures 4 3): more text on the score for what the notes already show; Nico rejected it.
* **Ninth chord qualities now**: the corpus reading gives one ninth of color in the four part chorales; the cost is a vocabulary change for a case Nico can judge as an unidentified sonority.
* **Tensions in every stream**: instrumental figuration would make a tension of every accented sixteenth and add the pitch class of every short resolution, against the purpose of ADR 0009.
* **A guard on rules** (a test per rule) instead of on results: misses losses that come from two rules together, as BWV 252 did.

## References

Aldwell, E., Schachter, C., & Cadwallader, A. (2011). *Harmony and voice leading* (4th ed.). Schirmer.

Kostka, S., Payne, D., & Almén, B. (2018). *Tonal harmony* (8th ed.). McGraw Hill.

Spec 005, `docs/specs/005_tensions_and_color_tones.md`. ADR 0007, ADR 0009. Spec 003, open question 2. Spec 004, section 4.4.
