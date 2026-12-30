# Spec 005: tensions and color tones in the reduction

Issue: none yet; Nico's decisions of December 25, 2026, in the main conversation
Status: Draft, December 25, 2026, for gate 1
Related: spec 003 (sections 3.4, 3.7 and 7, item 2; open question 2), spec 004 (sections 4.4 to 4.6; section 4.4 is being amended on PR #38), ADR 0007 (readings 5, 6 and 13), ADR 0009 (reading 4), ADR 0010 (new, Proposed)

**Main points to review:** the three functions of a dissonance and the rule that assigns them (sections 3.2 to 3.4); what the reduction shows at levels 1 and 2 (section 3.7); the regression guard file (section 3.8); the measurement on ninths (section 3.9); the slices and their order with 004a1 and 004a2 (section 2, "Delivery"); the decisions taken by Claude (section 6) and the two open questions (section 8). Every musical choice is marked **Nico** (his decisions of December 25, 2026), **theory** (with source) or **project**.

## 1. Context

Today a sounding note has two fates in the harmonic analysis: it is a chord tone, or it is a non chord tone and is removed from the reduction (`analysis/non_chord_tones.py`, ADR 0007 readings 5 and 6). A suspension's resolution takes its place from the tactus onset. Nico's words (December 25, 2026, translated): a student reading the reduction of a Bach chorale never sees its suspensions (9 8, 4 3, 7 6), and "we have to be smart to tell which sevenths and ninths sometimes make tension and sometimes color. We cannot lose that in the reduction, since a student would lose an important trait of the work." And: "the tensions appear at both levels. The chord names stay the American chord symbols we have been using and the more academic one, 43. There is no need to name the tension: the musician sees it by looking at the chords; internally we identify the tensions so as not to get the reduction wrong."

Two cases raised it:

* **BWV 252, bar 4, beat 1.** Horn 2 sounds G4 from the tactus onset to its second eighth (tied from bar 3, beat 4), and the alto takes G4 from that eighth, after E4 and F#4 sixteenths, with soprano A4, tenor E4 and bass C3. The reading must be `Am7/C ii65`. Main has it (`tests/eval/expected_reductions.txt`, phrase 2: `4.1 Am7/C ii65`); the 004a1 branch drops it to `Am/C`, because the horn's G is a supporting ornament (spec 004, section 4.4, last row of the table) and the alto's G arrives only on the second eighth. The seventh is spread between two streams, and no single note holds it.
* **BWV 161.6, last bar.** The recorders hold A5 (tied) and resolve to G#5 as an eighth with a fermata, over the choir's E2, B3, B3 and E4. The only third of the final E major chord is that resolution in an instrument. Main reads `12.3 ?(E,A,B) | 12.3+1/2 E I`; the 004a1 branch loses the third (`?(E,B)`, reported by the main session).

Nico decided on December 25, 2026 (these are settled):

1. This goes into the first version, before slice 004a2.
2. Every dissonance is classified internally by what it does, not by its interval name: **color**, a chord member, which sounds through its window or resolves only when the harmony changes (a chordal seventh, the seventh of ii65); **tension**, a dissonance that resolves inside the same harmony (suspension, appoggiatura on a strong part of the beat); **surface ornament**, short and on a weak part (passing, neighbor, anticipation). The criteria to weigh are metric position, duration against the tactus, preparation, when and how it resolves, and how many voices sustain the pitch class.
3. **Tensions are kept as notes in the reduction at levels 1 and 2**: the voice shows the dissonance and its resolution. Only surface ornaments are removed.
4. **Labels do not change**: the chord symbols and Roman numerals with inversion figures already used. The tension is not named; the chord names the harmony the tension resolves into.
5. **A regression guard in this version**: a committed evaluation file listing every strong pitch class that the reading neither takes as a chord tone nor keeps as a tension, so that a later rule that loses one shows as a diff in review. It would have caught the BWV 252 regression.

## 2. Scope

### In

* The three functions of a dissonance (section 3.2) and the rule that assigns them to every sounding note (sections 3.3 and 3.4), with typed settings.
* A new kind of non chord tone, the appoggiatura, which covers every accented, unprepared dissonance resolving by step within half a tactus, accented passing and neighbor tones included (ADR 0007, reading 5 left them as chord tones).
* Preparation of a suspension by a chord member, so that the root of a cadential six four held over the dominant prepares a 4 3 (section 3.3).
* Color tones: a dissonance that resolves only when the harmony changes and belongs to the seventh chord sounding with it, or whose pitch class another voice sustains.
* Protection of resolutions and of notes under a fermata from removal as ornaments (the BWV 161.6 case).
* Windows that record their tensions by plane and their color tones (`core/harmony.py`).
* The voicing of four plane phrases (`voicing/planes.py`) and the reduced score (`core/reduction.py`) showing each tension as two notes of one voice inside a chord.
* Two new committed evaluation files, the guard and the tensions, and the regenerated reductions file.
* ADR 0010, the glossary, architecture sections 3, 7, 8 and 11.

### Out

* New chord qualities, ninth chords among them (section 3.9). The chord vocabulary of ADR 0007, reading 8 is unchanged.
* Any change to the label formats (chord symbols, Roman numerals, the evaluation line format of spec 003, section 3.10).
* Naming the tension on the score (no `sus4`, no figures such as 4 3).
* Escape tones, pedal points, retardations (suspensions resolving up) and appoggiaturas longer than half a tactus (open question 2): they stay chord tones, as today.
* Tensions in supporting streams of phrases of more than four planes (section 3.3, decision 9): they keep the classification of spec 004.
* The representative rhythm mode (architecture, section 6); only the harmonic rhythm mode shows tensions.
* Voicing by roles (004a2): section 3.7 says how it composes; 004a2 implements it.
* Beat strength inside the bar: "strong" means a tactus onset, as in ADR 0007, reading 3.

### Delivery

Three pull requests, in this order, each under about 1500 changed lines excluding committed evaluation files and mergeable on its own (section 9).

* **005a, the guard** (about 450 lines plus the committed file): `eval/lost_pitch_classes.py` and `tests/eval/expected_lost_pitch_classes.txt`, with no change to the analysis. The first file shows every strong pitch class the current rules lose, among them every suspension of the corpus that sounds for half a tactus or more, so the next slice shows its effect as lines disappearing.
* **005b, the classification** (about 1400 lines plus the committed files): the models, the rules of sections 3.3 and 3.4, the segmentation change, `eval/tensions.py` and `tests/eval/expected_tensions.txt`, the regenerated reductions and guard files, ADR 0010, glossary. Readings change where today a prepared seventh is read as a suspension, a 4 3 or a 9 8 goes undetected, or an accented dissonance resolving by step makes an unidentified sonority.
* **005c, tensions in the reduction** (about 750 lines): `VoiceName`, `VoicedTension`, `VoicedChord.tensions`, the voicing of four plane phrases and the reduced score with tensions, architecture sections 7 and 8. **The first output Nico can open in Sibelius with the suspensions written.**

**Order with spec 004** (project). 005 assumes that 004a1 is merged, with the wording of spec 004 section 4.4 on main or with the amendment of PR #38, and that 004a2 is not: 004a2 is implemented after 005c and takes `VoiceName` and tensions from it (section 3.7). If 005a or 005b starts before 004a1 is merged, every stream is a kept stream and there are no supporting ornaments nor percussion streams; the rules still apply.

## 3. Design

### 3.1 Modules touched

```text
src/aretz_texture/core/harmony.py                  NonChordToneKind.APPOGGIATURA, TENSION_KINDS,
                                                   ColorRule, ColorTone, DissonanceClassification,
                                                   PlaneTension, SoundingNote.fermata,
                                                   HarmonicWindow.tensions, HarmonicWindow.color_tones (005b)
src/aretz_texture/core/reduction.py                VoiceName, VoicedTension, VoicedChord.tensions,
                                                   reduction_score with tension segments (005c)
src/aretz_texture/analysis/settings.py             NonChordToneSettings: two fields (005b)
src/aretz_texture/analysis/sounding_notes.py       sets SoundingNote.fermata (005b)
src/aretz_texture/analysis/non_chord_tones.py      classify_dissonances; tension rules (005b)
src/aretz_texture/analysis/color_tones.py          protect_color_tones (005b, new)
src/aretz_texture/analysis/harmonic_segmentation.py   tensions by plane, protections, color tones (005b)
src/aretz_texture/voicing/planes.py                tensions of each voice (005c)
src/aretz_texture/eval/lost_pitch_classes.py       guard lines, committed file (005a, new)
src/aretz_texture/eval/tensions.py                 tension lines, committed file (005b, new)
```

Dependency direction (AGENTS.md): the classification is computed in `analysis/` and travels in `core/` (`HarmonicWindow.tensions`); `voicing/planes.py` reads only core models; `core/reduction.py` writes the segments; `render/` is unchanged, since it writes whatever note events the reduced score holds. All new code is pure. No new dependency.

### 3.2 The three functions of a dissonance (Nico, decision 2)

| Function | What it does | In the harmony | In the reduction (levels 1 and 2) | Code |
|---|---|---|---|---|
| **Color** | A chord member: it sounds through its window, or resolves only when the harmony changes | A chord tone: it names the chord (`Am7/C`) | Sung as a chord tone | Not a `NonChordTone`; recorded as `ColorTone` when a rule of section 3.3 or 3.4 kept it |
| **Tension** | A dissonance that resolves inside the same harmony: suspension, appoggiatura | Counts as its resolution from its tactus onset, so the chord names the harmony it resolves into | Sung: the dissonance, then the resolution, inside one chord | `NonChordTone` of a kind in `TENSION_KINDS` |
| **Surface ornament** | Short, on a weak part: passing, neighbor, anticipation; in phrases of more than four planes, the supporting ornament of spec 004 | Removed | Removed, at both levels | `NonChordTone` of the other kinds |

**Level 1 removes surface ornaments too** (decided by Claude on December 25, 2026, pending Nico's confirmation): level 1 is "every verticality, without passing or neighbor tones" (architecture, section 8; spec 003, level 1 is the windows), so it stays a reduction and not the source; the source is what a musician compares it with. The alternative, keeping ornaments at level 1, would turn level 1 into a copy of the score with chord names.

### 3.3 The classification rule (005b)

Notation: N is a sounding note; t a tactus onset at which N sounds; T the tactus of the bar holding t; R the next adjacent note of N's voice; r its onset, which is where N ends. "Sounding at a moment" reads every sounding note of the phrase, as in spec 003 and spec 004 decision 11. As today, only notes of voices without a divided event at N, at its previous note and at R are classified.

**Tension candidates** (theory: common practice voice leading, Aldwell, Schachter and Cadwallader 2011; Kostka, Payne and Almén 2018; thresholds project):

* **Suspension**: the rule of spec 003, section 3.4, with two changes, to the preparation and to the onset judged. A held note is judged at every tactus onset while it sounds, and t is the first of them at which it is dissonant, not only the first after its attack (decided by Nico on December 26, 2026). A clash from which the resolution lies further than `maximum_suspension_duration` × T and that is over before N ends is passed by, so that it does not hide a later one: at BWV 184.5 bar 4 the tenor's D4 is a fourth above the passing A3 of beat 2, two beats before it resolves, and consonant again before beat 3. A dissonance unbroken up to a late resolution stays no suspension, as in spec 003 (decided by Claude on December 26, 2026, pending Nico's confirmation); this holds for supporting streams too (decided by Claude on December 26, 2026, pending Nico's confirmation, since they follow the rule of spec 003 that changes). N is tied over t, or starts at t after an adjacent note of the same pitch; N is dissonant at t (a second or seventh with another pitch, or a fourth above the lowest); R is a melodic step below N and r ≤ t + `maximum_suspension_duration` × T. The preparation (N at its onset when tied, the previous note when repeated) is **valid** when it forms none of those dissonances with the pitches sounding at its onset, as today, **or** when the pitches sounding at its onset are identified as a chord of the vocabulary (`identify_pitches`, spec 004 section 4.4; ADR 0007, reading 8) (project, decided by Claude on December 25, 2026, pending Nico's confirmation). The second form lets a chord member prepare a suspension although it is dissonant there: the G of a cadential six four G/D held into the D chord, where it is the 4 of a 4 3 (BWV 318, bar 13, beat 2), or the seventh F of G7/B held into the C chord (BWV 291, bar 3, beat 3). The neighbor tone C4 of spec 003 criterion 6 (over G2, B3 and D4, which stack as no chord) stays a neighbor tone. A candidate that, with the pitches sounding at t, every suspension candidate read as its resolution and percussion notes left out, is the root, third or fifth of a chord of the vocabulary is a chord tone and no suspension: the same exemption as the appoggiatura's (decided by Nico on December 26, 2026).
* **Appoggiatura** (new kind): N starts at t, is not a suspension, is dissonant at t **against the harmony**, R is a melodic step above or below N, and r ≤ t + `maximum_appoggiatura_duration` × T. The harmony at t is the pitches sounding there with every suspension read as its resolution and percussion notes left out; a note that, with those pitches, is the root, third or fifth of a chord of the vocabulary is a chord member and no appoggiatura (decided by Nico on December 26, 2026). The approach is free (a step, a leap, or a rest). By its function this includes the accented passing tone and the accented neighbor tone; their names are not kept apart (Nico, decision 2).

**The fate of a candidate**, in this order (project, decided by Claude on December 25, 2026, pending Nico's confirmation, after Nico's decision 2 and its criteria):

1. **Six four stays a chord.** When the pitches sounding at t are identified as a major or minor triad in second inversion, N is a chord tone and no record is made. Nico decided on November 26, 2026 (spec 003, open question 2) that the cadential six four is named `I64`, a chord of its own; without this step a prepared six four (C held over G with E) would be read as a suspension and the window as `Em/G`.
2. **Sustained by another voice: color.** When one other notated voice sounds a note of N's pitch class both at t and at r (decided by Nico on December 26, 2026; two voices taking it in turn do not count), N is a color tone (`ColorRule.SUSTAINED_PITCH_CLASS`): the pitch class stays in the harmony after the "resolution", so it belongs to it. This is the four voice form of a seventh spread between voices (Nico's criterion "how many voices sustain the pitch class").
3. **The harmony holds: tension.** The harmony is left when the lowest pitch class of the other notated voices at r differs from the one at t and either r is not before the first tactus onset after t, or the lowest sounding note changes at r itself (**decided by Nico on December 29, 2026**: the change counts even when the resolution falls inside the tactus). The second case asks that the lowest note just before r belong to another voice than N's and not lie above N, and a bass that left and came back by r has not changed (BWV 66.6, bar 4, beat 1; both decided by Claude on December 29, 2026, pending Nico's confirmation). A lowest note that starts at r as a passing tone, neighbor tone or anticipation changes the harmony only when another voice sounds its pitch class at r and that voice is not itself one of those three where it starts; otherwise the harmony holds (**decided by Nico on December 29, 2026**). In BWV 66.6, bar 7, the bass C#3 passes from B2 to D3 and the tenor's C#4 makes it count; in BWV 65.7, bar 12, nothing does, and the alto's A4 stays a suspension. Otherwise the harmony holds and N is a tension: a `NonChordTone` of kind `SUSPENSION` or `APPOGGIATURA`, with `from_onset` t and `resolution` the pitch of R. An instrument that doubles N and R (a supporting notated voice sounding their pitch classes at t and at r) is one line with N and is left out of this judgement (spec 004, section 4.4; decided by Claude on December 29, 2026, pending Nico's confirmation).
4. **The harmony is left at the resolution.** Then N is a color tone (`ColorRule.CHORD_MEMBER`) when the notes sounding with it at t, suspensions of other voices read as resolved and percussion left out, form a chord of the vocabulary with N as a member; otherwise it stays a tension (**decided by Nico on December 29, 2026**; that this test also replaces the seventh chord test for a resolution in a later tactus is decided by Claude on December 29, 2026, pending Nico's confirmation). The rule is about what sounds: the progression of chords does not decide. BWV 66.6, bar 7, beat 1 is the case: the alto's F#4 over B2, D4 and G#4 falls to E#4 as the bass takes C#3, so it is the seventh of `G#m7b5/B` (iiø65), followed by `C#` on the next eighth.

**Resolutions are chord tones** (project, decided by Claude on December 25, 2026, pending Nico's confirmation): the note R of a tension is never a passing tone, neighbor tone or anticipation, and neither is the note a color tone of step 4 falls to (the latter decided by Claude on December 29, 2026, pending Nico's confirmation). In BWV 66.6, bar 7, the alto's F#4 falls to E#4, which spec 003 also classified as a neighbor tone between two F#4 (spec 003, section 7, item 2); the reduction must show where the tension goes.

**Surface ornaments** keep the rules of spec 003 (passing, neighbor, anticipation, ADR 0007 reading 5), applied to the notes that are neither tension candidates nor resolutions of a tension. A candidate whose fate is step 1, 2 or 4 is a chord tone and is not tested again as a passing tone.

**Order and determinism.** Suspension candidates and their fate read only the raw notes; appoggiaturas read the harmony those suspensions leave; the protection of resolutions reads the tensions; the unaccented rules read the raw notes and that protection. Three passes in a fixed order, so the result does not depend on the order of the notes (hypothesis, criterion 32).

**Phrases of more than four planes** (decided by Claude on December 25, 2026, pending Nico's confirmation): the tension candidates and the fate of this section are judged only for notes of kept streams (spec 004, section 4.3). The notes of supporting streams keep the classification of spec 003 that spec 004 section 4.4 step 1 reads, and then the supporting note rule of section 4.4 step 5 (in either wording), so a flute figure is not read as a chain of appoggiaturas whose resolutions add foreign pitch classes for a sixteenth each. In spec 004's doubling clause, "a suspension counting as its resolution" reads "a tension counting as its resolution". Percussion notes never count, as in spec 004. An instrument of a supporting stream that doubles the dissonance of a kept tension is not a chord seventh under spec 004 section 4.4: the harmony reads that dissonance as its resolution, and without this the doubling of an appoggiatura added its pitch class, against spec 004's property that an octave doubling adds none. Nor do later notes of kept streams make such a doubling count by the duration clause, when the supporting note ends no later than the dissonance it doubles (decided by Claude on December 26, 2026, pending Nico's confirmation).

**A supporting doubling takes the reading of the kept note** (decided by Claude on December 27, 2026, pending Nico's confirmation); it follows from the principle of spec 004 that an octave doubling is the same line with density and adds no pitch class. A supporting note that sounds the pitch class of a kept note at the instant a rule would take it out (the tactus onset of a suspension, the onset of a passing tone, neighbor tone or anticipation) is a chord tone there when that kept note is one, the root, third and fifth exemption, a color tone and a six four included: it is never read as a suspension or appoggiatura of its own, the harmony hears it as written, and the supporting note rule of spec 004 section 4.4 step 5 then judges it. Before this, a flute doubling at the octave a tenor A that was the root of its chord was read as a suspension and added the pitch class of its resolution.

### 3.4 Protections after the supporting note rule (`analysis/color_tones.py`, 005b)

`protect_color_tones` runs in every phrase after the classification of section 3.3 and, in a phrase of more than four planes, after `classify_supporting_notes`. It turns back into chord tones some notes that a removal rule took out, whatever wording spec 004 section 4.4 has. The resolution of a tension is spared by the unaccented rules of section 3.3; this step protects the notes under a fermata:

1. **Notes under a fermata** (project, kept by Nico on December 26, 2026): a note whose last event carries a fermata (`SoundingNote.fermata`) is never a passing tone, neighbor tone, anticipation or supporting ornament. A fermata marks the arrival of a cadence, so its notes belong to the final chord. This gives the final chord of BWV 161.6 its third: the recorders' G#5 counts whether or not the A5 before it is a tension. In a four plane phrase it changes nothing, since a fermata note is the last of its voice in the phrase and has no next note to be passing or neighbor (criterion 12).
A second clause, which made a removed note a color tone when two or more streams sustained its pitch class, was dropped (decided by Nico on December 26, 2026, after the measurement of section 7). A protected note leaves `non_chord_tones`.

### 3.5 Models and settings (005b)

```python
class NonChordToneKind(StrEnum):
    PASSING = "passing"
    NEIGHBOR = "neighbor"
    SUSPENSION = "suspension"
    ANTICIPATION = "anticipation"
    SUPPORTING_ORNAMENT = "supporting_ornament"  # spec 004a1
    APPOGGIATURA = "appoggiatura"  # new: accented, unprepared, resolving by step


# The kinds whose dissonance the reduction shows: they resolve inside their harmony.
TENSION_KINDS = frozenset({NonChordToneKind.SUSPENSION, NonChordToneKind.APPOGGIATURA})


class NonChordTone(BaseModel):
    note: SoundingNote
    kind: NonChordToneKind
    from_onset: Fraction  # the tactus onset for a tension; the note's onset for the others
    resolution: SpelledPitch | None  # given exactly for the kinds of TENSION_KINDS


class ColorRule(StrEnum):
    CHORD_MEMBER = "chord_member"  # resolves only when the harmony changes, in a seventh chord
    SUSTAINED_PITCH_CLASS = "sustained_pitch_class"  # its pitch class sounds on in another stream


class ColorTone(BaseModel):
    note: SoundingNote
    rule: ColorRule
    onset: Fraction  # the tactus onset at which the rule judged it


class DissonanceClassification(BaseModel):
    non_chord_tones: tuple[NonChordTone, ...]  # in the order of classify_non_chord_tones
    color_tones: tuple[ColorTone, ...]  # by onset, then highest first


class PlaneTension(BaseModel):
    plane_number: int  # the plane holding the tension's stream
    tone: NonChordTone  # of a kind in TENSION_KINDS; its resolution starts at tone.note.end


class SoundingNote(BaseModel):
    ...  # spec 003 fields
    fermata: bool = False  # the last event of its tie chain carries a fermata, unclipped


class HarmonicWindow(BaseModel):
    ...  # spec 003 and 004 fields
    tensions: tuple[PlaneTension, ...] = ()  # the tensions among non_chord_tones, by from_onset
    color_tones: tuple[ColorTone, ...] = ()  # judged at an onset inside the window
```

Validators: `NonChordTone.resolution` is given exactly for the kinds of `TENSION_KINDS` (it was "exactly for a suspension"); every `PlaneTension.tone` is in the window's `non_chord_tones` and has a tension kind, and its plane number lies from 1 to the plane count; tensions are ordered by `from_onset`. Defaults keep every existing construction valid.

```python
def classify_dissonances(
    score: Score,
    notes: tuple[SoundingNote, ...],
    settings: NonChordToneSettings,
    *,
    tension_streams: frozenset[tuple[int, int]] | None = None,  # (part, voice); None: every stream
    percussion_streams: frozenset[tuple[int, int]] = frozenset(),  # left out of the harmony
) -> DissonanceClassification: ...  # analysis/non_chord_tones.py


def classify_non_chord_tones(
    score: Score, notes: tuple[SoundingNote, ...], settings: NonChordToneSettings
) -> tuple[NonChordTone, ...]: ...  # unchanged signature: classify_dissonances(...).non_chord_tones


def protect_color_tones(
    score: Score,
    notes: tuple[SoundingNote, ...],  # the phrase's notes without percussion streams
    classification: DissonanceClassification,  # supporting ornaments included
    settings: NonChordToneSettings,
) -> DissonanceClassification: ...  # analysis/color_tones.py
```

Settings, two new fields of `NonChordToneSettings`:

```python
    # Ratio of the tactus, from 0 to 1. Longest an appoggiatura (an unprepared dissonance
    # attacked on a tactus onset) may sound before it resolves by step; a longer one stays a
    # chord tone (open question 2). 1/2 is an eighth in 4/4.
    maximum_appoggiatura_duration: Proportion = Fraction(1, 2)
```

The six four, the seventh chord of step 4 and the valid preparation use the vocabulary of ADR 0007, reading 8; they add no threshold.

### 3.6 Segmentation and labels (005b)

`segment_harmony` keeps its signature. Per phrase: sounding notes; `classify_dissonances` with the kept streams (every stream in a phrase of at most four planes); in a phrase of more than four planes, `classify_supporting_notes` as in spec 004; `protect_color_tones`; then the walk of spec 003 with two generalizations:

* In `_chord_tone_spans`, every tension kind is handled as a suspension is today: before `from_onset` it counts as itself, from `from_onset` to its end as its resolution. An appoggiatura has `from_onset` equal to its onset, so its dissonance never counts.
* The reading instants include the `from_onset` of every tension.

Each window records its tensions with the plane of their stream (`PlaneTension`) and its color tones. **The labels follow the chord tones**, so a tension's window is named by the harmony of its resolution (Nico, decision 4): BWV 66.6, bar 4, beat 1 stays `E/G#` with the alto's F#4 a tension. A color tone is a chord tone, so it names the chord: the seventh of `Am7/C`.

### 3.7 Tensions in the reduction (005c)

```python
class VoiceName(StrEnum):  # as spec 004 section 4.6 defines it; 004a2 reuses it unchanged
    SOPRANO = "soprano"
    ALTO = "alto"
    TENOR = "tenor"
    BASS = "bass"


class VoicedTension(BaseModel):
    voice: VoiceName
    pitch: SpelledPitch  # the dissonance, as voiced
    onset: Fraction  # the tension's tactus onset, inside the chord span
    resolution: SpelledPitch  # what the voice sings from resolution_onset on
    resolution_onset: Fraction  # where the dissonance ends; at most the chord's end
    tied_into: bool  # the source ties the dissonance over from the same pitch (open question 1)


class VoicedChord(BaseModel):
    ...  # spec 003 fields (and, with 004a2, spec 004 fields)
    tensions: tuple[VoicedTension, ...] = ()  # by voice, then onset
```

Validators: the voice of a tension sounds in the chord; `span.onset ≤ onset < resolution_onset ≤ span.end`; the tensions of one voice do not overlap; `pitch` differs from `resolution`.

**What a voice sings in one chord** (harmonic rhythm mode; project, decided by Claude on December 25, 2026, pending Nico's confirmation): its chord pitch (the plane note of the event's first window, spec 003) from the chord onset to its first tension; then each tension's dissonance from `onset` to `resolution_onset` and its resolution from there to the next tension or to the chord's end. A tension that resolves after the chord ends is cut at the end, and the next chord starts with its own plane note, the resolution. A tension whose tactus onset lies in an earlier chord is not shown in a later one.

**`voice_from_planes`** (four plane phrases) gives a voice the tensions of all windows of the event whose `plane_number` is the voice's plane and whose stream is the stream of the voice's plane note in the first window. So a fused plane (Bass and Continuo) shows only the tensions of the stream it voices, and a level 2 event shows the tensions of every level 1 window it covers (Nico, decision 3). `tied_into` is true when the tension's note starts before its `from_onset` (tied over in the source).

**`reduction_score`** writes each voice of each chord as segments: chord pitch, dissonance, resolution. Each segment is attacked and split at bar lines and into note values exactly as spec 003, section 3.7 splits a chord (plain, dotted or double dotted values, longest first, tied, not placed by beat). Two consecutive segments of one voice with the same pitch are joined by a tie only when the second is a dissonance with `tied_into`; otherwise each is attacked, as spec 003 decision 5 attacks every chord. At a chord onset this tie joins the dissonance to the last piece of the voice in the previous chord when it has the same pitch and ends there, and only when another voice attacks at that onset, so the Roman numeral always has a carrier (spec 003, section 3.8). The fermata stays on the first piece of each voice of a chord with a fermata, a dissonance included (decided by Claude on December 25, 2026, pending Nico's confirmation: the fermata belongs to the chord's attack, as spec 003 places it). Chord symbols and numerals are written at the chord onset, unchanged.

Worked example, BWV 66.6, bar 4, beat 1 (facts of spec 003, section 7, item 2; durations to verify, item 3): the alto repeats F#4 at onset 13, a seventh over the bass G#3, and falls to E4 at 14, where the bass is G#3 again after its neighbor F#3. The harmony holds, so F#4 is a suspension; the window from 13 reads `E/G#`; the reduced alto sings F#4 for a quarter, attacked (repeated in the source), then E4.

**Composition with 004a2** (to be written into spec 004 section 4.6 when 004a2 starts; it does not change 004a1): each voice of a phrase of more than four planes shows the tensions of its source stream (`VoiceSource.stream`) inside the chord span, with dissonance and resolution moved by the voice's `octave_shift`, so a transferred tension keeps its step; coverage of chord members (spec 004, section 4.6, step 4) reads the window's chord tones, which hold the resolution, unchanged; the line format of `expected_voicings.txt` appends to a voice ` (DISSONANCE to RESOLUTION at POSITION)` for each tension. Since supporting streams have no tensions in this version (section 3.3), only vocal and bass plane streams can show one.

### 3.8 Evaluation files

**`tests/eval/expected_lost_pitch_classes.txt`, the guard** (new in 005a, `eval/lost_pitch_classes.py`; Nico, decision 5; the definition is decided by Claude on December 25, 2026, pending Nico's confirmation).

* A **strong pitch class** of a phrase at a tactus onset t is a pitch class of the notes sounding at t, none of them percussion, that sounds without a gap from t for at least `minimum_strong_duration` × T, carried by one or more streams (each note starting no later than where the previous one ends). "Strong" is a tactus onset, the only metric weight of the project (ADR 0007, reading 3).
* It is **taken** when it is the pitch class of a chord tone of the window holding t, or of the dissonance of a tension sounding at t (`from_onset ≤ t <` its end).
* One line per strong pitch class not taken, in phrase and onset order: `identifier: phrase N, POSITION NAME: CARRIER; CARRIER`, where `NAME` is the pitch name of its first carrier and each `CARRIER` is a note sounding at t, `LABEL PITCH KIND`, with the stream label of `StreamReference.label()` and the kind with spaces for underscores, or `chord tone` if it is one. Illustrative, not real output: `bach/bwv252: phrase 2, 4.1 G: Horn 2 (part 2, voice 1) G4 supporting ornament`.
* Lines of one tactus onset, and the carriers of one line, are ordered from the highest pitch down, then by part and voice. A carrier that no rule removes reads `no window` where no harmonic window holds t, since it is a chord tone of nothing and the removals are recorded in windows: in BWV 41.6, phrase 3, the trumpets at bar 4 beat 4 and bar 5 beat 1 sound before the first window of the phrase (both points decided by Claude on December 26, 2026, pending Nico's confirmation).
* A suspension in a supporting stream is not a tension in this version (section 3.3), so it stays a line of the guard, with its own reason as its kind: `suspension of a supporting stream, judged by spec 004` (decided by Nico on December 26, 2026).
* Its setting lives in the evaluation module, not in the analysis, so that tuning the analysis never moves the net that watches it:

```python
class LostPitchClassSettings(BaseModel):  # eval/lost_pitch_classes.py
    # Ratio of the tactus, from 0 to 1. Shortest time a pitch class must sound without a gap
    # from a tactus onset to be strong, so that losing it shows in review. 1/2 is an eighth in 4/4.
    minimum_strong_duration: Proportion = Fraction(1, 2)
```

* Expected content. In 005a, the suspensions of the corpus that sound for at least half a tactus after their tactus onset (they are replaced by their resolution there), any supporting ornament of 004a1 at a tactus onset lasting half a tactus, and nothing else in four plane phrases: an unaccented ornament starts after a tactus onset and lasts at most half a tactus, so it sounds less than half a tactus after the next one. After 005b, no line in four plane phrases (a hypothesis property, criterion 30), and in phrases of more than four planes only supporting ornaments of a single stream lasting at least half a tactus on a beat and suspensions of supporting streams (decided by Nico on December 26, 2026). **For BWV 66.6**, which is not among the 350 distinct chorales (spec 003, section 3.10), the test reads the lines from the generator: in 005a its suspensions at bar 4 beat 1 (alto F#), bar 8 beat 3 (tenor C#) and any other lasting half a tactus (item 3); after 005b, no line.

**`tests/eval/expected_tensions.txt`** (new in 005b, `eval/tensions.py`): one line per phrase holding at least one tension or color tone, `identifier: phrase N: POSITION LABEL DISSONANCE to RESOLUTION KIND | POSITION LABEL PITCH color RULE | ...`, in onset order, where POSITION is the tactus onset. Illustrative, not real output: `bach/bwv66.6: phrase 3: 4.1 Alto (part 2, voice 1) F#4 to E4 suspension`. It is how Nico reads the classification in text, and how a later change of it shows in review.

**`tests/eval/expected_reductions.txt`**: unchanged by 005a and 005c; regenerated by 005b, with the line format of spec 003. Lines change where a reading changes (section 3.11); the PR lists how many changed and why, by rule (item 5).

Each file has a slow test comparing it and a `python -m` entry to regenerate it.

### 3.9 Ninths (measured by reading the committed file of main)

The question was whether v1 needs ninth chords. Read from `tests/eval/expected_reductions.txt` at main 0530327 by text search (December 25, 2026; the classification itself was not run):

* **Dominant ninth without its fifth** (root, third, seventh and ninth; the only ninth chord four voices can sound with its third and seventh): 3 windows among the 2255 unidentified ones. Two, `9.4 ?(D,E,F#,G#)` in BWV 45.7 and `9.2 ?(D,E,F#,G#)` in BWV 60.5, are followed at the next eighth by `E7 V7`, whose names are all in the set, so by the window rule the lowest pitch class changed there: an accented dissonance resolving within half a tactus, a tension. The third, `11.4 ?(D,E,F#,G#)` in BWV 94.8, moves to `12.1 A I`: the only ninth of color found.
* **A triad with the second above its root** (the sets of thirteen added ninths, such as D G A B or C D F Bb): 148 unidentified windows; 48 of them start at a tactus onset and are followed at the next eighth by an identified chord. These are candidates for 9 8 tensions and accented dissonances, which the rules of section 3.3 turn into the triad.

**Decision** (decided by Claude on December 25, 2026, pending Nico's confirmation): no ninth quality in v1. In the four part chorales a ninth is almost always a tension, and the vocabulary already names the harmony it resolves into; the one ninth of color found stays an unidentified sonority, visible in the files, and Nico can judge it in BWV 94.8. Item 6 measures the ninths left after 005b; a ninth chord quality is a later spec if that count, or Nico's ear, asks for it.

### 3.10 Data flow

`read_score`; `analyze_texture` (planes, roles); `analyze_harmony`, whose `segment_harmony` per phrase classifies dissonances (section 3.3), applies the supporting note rule in phrases of more than four planes, protects color tones (section 3.4) and walks the windows recording tensions and color tones; identification, key and level 2 as in spec 003; `cut(level)`; `voice_from_planes` (or, after 004a2, `voice_reduction`) with tensions; `reduction_score` with segments; `chord_name_marks`, `piano_layout`, `write_piano_score` unchanged.

### 3.11 How the cases fall

Corpus facts come from spec 003 section 7 item 2 (BWV 66.6), the committed file of main, and the main session's description of BWV 252 and 161.6; every row is to verify (item 4). The other chorales are four part chorales. A 4 3 resolving on the next eighth has today a window with the fourth and no third followed by the chord with its third, a new pitch class, at `+1/2`.

| Place | Today (main) | Expected function | Expected reading after 005b |
|---|---|---|---|
| BWV 252, 4.1 | `Am7/C ii65` (004a1 branch: `Am/C`) | horn 2 G4 counts by the duration clause of spec 004 as amended | `Am7/C ii65` |
| BWV 161.6, 12.3 and 12.3+1/2 | `?(E,A,B)`, then `E I` (004a1 branch: `?(E,B)`) | recorders G#5 chord tone under a fermata | final event `E`, with G# among its chord tones |
| BWV 66.6, 4.1 | `E/G#` (alto F#4 a suspension) | alto F#4 to E4, 7 6, tension | unchanged |
| BWV 66.6, 7.1 | alto F#4 a suspension, its resolution E#4 a neighbor tone | color, the seventh of G#ø7; E#4 a chord tone (Nico, December 29, 2026) | `G#m7b5/B iiø65` then `C# V` |
| BWV 66.6, 8.3 | `?(E,F#,B)`, tenor C#4 a suspension over B2 | tenor C#4 to B3 (9 8) and alto E4 to D4 (4 3), a double suspension over B, both tensions | `Bm` (decided by Nico on December 26, 2026) |
| BWV 318, 13.2 | `13.1 G/D I64 \| 13.2 ?(D,G,A) \| 13.2+1/2 D V` | the G of the six four held as a 4, prepared by a chord member, resolving to F#: tension | `13.1 G/D I64 \| 13.2 D V` |
| BWV 322, 8.2; 334, 2.2; 264, 3.4 | the same pattern after `I64` (`i64` in 334) | 4 3, tension | `D V` at each |
| BWV 291, 3.3 | `3.2+1/2 G7/B II65 \| 3.3 ?(C,F,G) \| 3.3+1/2 C V` | the seventh F of G7/B held as the 4 of C: tension | `3.3 C V` |
| BWV 86.6, 4.2 | `?(C#,E,F#,B) \| 4.2+1/2 F#7 V7` | B to A#, 4 3 over V7, tension | `4.2 F#7 V7` |
| BWV 184.5, 4.3 and 13.3 | `4.2 Bm7/A vi42 \| 4.3 ?(D,E,A) \| 4.4 A7 V7` | D prepared by Bm7/A, held over A, to C# on the next beat while the bass holds A: tension | `4.3 A V \| 4.4 A7 V7` |
| BWV 351, 9.3 | `9.1 D V \| 9.3 ?(C,D,G) \| 9.3+1/2 G I` | C over G to B at the final cadence; no C in the D chord before it, so probably an appoggiatura | `9.3 G I` |
| A 9 8 and a 7 6 outside BWV 66.6 | invisible today, since recognized suspensions leave no trace in the reductions file | tension | unchanged; the guard of 005a lists them (item 4) |
| A prepared seventh read as a suspension | unknown | color, chord member | a seventh chord where today a triad or another chord (item 5) |

## 4. Acceptance criteria

A criterion marked (7.N) takes its corpus value from item N of section 7; if the measurement contradicts the value written here, this spec is amended before the slice starts.

### 005a: the guard

1. `LostPitchClassSettings` is immutable and rejects a duration outside (0, 1].
2. Strong pitch classes (synthetic, 4/4): a pitch class sounding from a tactus onset for half a tactus in one stream is strong, for a quarter of a tactus it is not; a quarter in one stream followed at once by a quarter in another stream is strong; the same with a gap of a sixteenth between them is not; a percussion stream never carries one.
3. Taken (synthetic): a chord tone of the window holding t gives no line; a suspension tied over t for half a tactus, resolving down by step, gives one line naming its stream, pitch and `suspension` (with the rules of main).
4. BWV 66.6 (7.3): the lines from the generator are exactly its suspensions that sound at least half a tactus after their tactus onset, among them bar 4 beat 1 (alto F#4) and bar 8 beat 3 (tenor C#4).
5. BWV 252 (7.1): with 004a1 merged, the file has the line for phrase 2 at 4.1 with pitch name G if spec 004 section 4.4 has the wording of main, and none if it has the amendment of PR #38; the PR states which.
6. `tests/eval/expected_lost_pitch_classes.txt` equals `corpus_lost_pitch_class_lines` (slow); no other committed file changes; the PR reports the number of lines, how many fall in four plane phrases and how many are suspensions (7.5).

### 005b: the classification

7. The models of section 3.5 are immutable; the validators reject a resolution on a kind outside `TENSION_KINDS`, a missing resolution on an appoggiatura, a window tension not among its non chord tones, and unordered tensions; every existing construction of the models is still valid.
8. Every suspension test of spec 003 (criterion 6 and the tests of `tests/analysis/test_non_chord_tones.py`) passes unchanged, the tied neighbor tone C4 over G2, B3 and D4 included, except a test whose note now meets the appoggiatura rule (an unprepared dissonance attacked on the beat and resolving by step within half a tactus) or the rule of a later tactus onset (section 3.3), and `test_the_tactus_onset_of_a_suspension_is_read_even_when_no_voice_attacks_there`, whose C4 is sustained by the bass and is now a color tone (decided by Nico on December 26, 2026); each is updated in the same PR with this criterion as its reason.
9. Preparation by a chord member (synthetic): a G held from G/D (G, B, D over D) into D, A over D and resolving to F# on the next eighth is a suspension; the same G attacked unprepared on the beat is an appoggiatura; both read `D` from the beat.
10. Appoggiatura (synthetic, 4/4, G2, B3, D4 held): an F4 attacked on the beat and falling to E4 after an eighth is an appoggiatura and the window reads the chord with E; rising to G4 after an eighth, an appoggiatura; falling after a quarter, a chord tone; leaping to C4, a chord tone; an F4 attacked off the beat is not an appoggiatura. With `maximum_appoggiatura_duration` at 1, the quarter is an appoggiatura. A note that is the root, third or fifth of the chord the harmony forms is none, also when a suspension or a percussion note clashes with it, and a held note whose first dissonant tactus onset is the second after its attack is a suspension there (decided by Nico on December 26, 2026).
11. Fate of a candidate (synthetic): a prepared C tied over the beat into G, C, E (a six four) and falling to B within the beat is a chord tone and the window reads `C/G`; a suspended C whose pitch class another voice sounds at the beat and at its resolution is a color tone `SUSTAINED_PITCH_CLASS`, and one that another voice takes only at the resolution stays a suspension (decided by Nico on December 26, 2026); a C tied over D, F, A that falls to B on the next beat while the bass moves to G is a color tone `CHORD_MEMBER` and the window reads `Dm7`; the same C with the bass still on D at the next beat is a suspension; a C tied over G and D that falls to B as the bass moves to E is a suspension (no seventh chord at its tactus onset).
12. Protections (synthetic): the resolution of a suspension that also meets the neighbor rule is a chord tone; in a four plane phrase no note with a fermata was ever a passing tone, neighbor tone or anticipation (the corpus, slow); in a phrase of five planes, a supporting eighth with a fermata counts (its clause on a sustained pitch class was dropped by Nico on December 26, 2026).
13. Supporting streams (synthetic, five planes): a supporting note meeting the appoggiatura rule is not a tension, and its classification equals the one spec 004 gives without this spec.
14. **BWV 252** (7.1): at levels 1 and 2, bar 4 beat 1 reads `Am7/C ii65`, and the guard has no line at that place.
15. **BWV 161.6** (7.2): the last level 1 event reads E major, with a G# among its window's chord tones from the recorders' stream, and the reduction file ends the phrase with an `E I` event.
16. **BWV 66.6** (7.3): its tensions are those of item 3, at least the alto F#4 to E4 at bar 4 beat 1 and the tenor C#4 to B3 at bar 8 beat 3, each a suspension; the reading of the window at each tension's onset is the one of main, except bar 8 beat 3, which reads `Bm`, the double suspension 9 8 and 4 3 over B (decided by Nico on December 26, 2026); bar 7 beat 1 holds no tension and reads `G#m7b5/B`, then `C#` on the next eighth (decided by Nico on December 29, 2026); the resolution E#4 of bar 7 is a chord tone; the guard lines from the generator are empty.
17. **Other chorales** (7.4): BWV 184.5 bar 4 beat 3 has the tenor's D4 as a suspension, judged at the second tactus onset after its attack (decided by Nico on December 26, 2026); BWV 318 bar 13 beat 2 reads `D V` with a 4 3 tension; BWV 291 bar 3 beat 3 reads `C V`; BWV 86.6 bar 4 beat 2 reads `F#7 V7`; BWV 351 bar 9 beat 3 reads `G I` with an appoggiatura (or a suspension, if item 4 finds the C prepared); one 9 8 and one 7 6 of other chorales, chosen in item 4 from the guard of 005a, are tensions with unchanged readings; each appears in the tensions file.
18. **No new chord quality:** `ChordQuality` and the vocabulary are unchanged; the PR reports the ninths left after 005b (7.6).
19. Monotony (hypothesis): raising `maximum_appoggiatura_duration` never removes a tension.
20. The three committed files are regenerated and equal the output (slow): the reductions file keeps the line format; the guard file has no line in a four plane phrase, and in the other phrases only supporting ornaments and suspensions of supporting streams (decided by Nico on December 26, 2026); the tensions file is new. The PR reports the counts of item 5.

### 005c: tensions in the reduction

21. `VoicedChord.tensions` defaults to empty, and its validator rejects a tension of a resting voice, one outside the span, overlapping tensions of one voice, and a dissonance equal to its resolution; every existing test of `voice_from_planes` and `reduction_score` passes unchanged, except the two corpus tests of spec 003 on the attacks and ties of BWV 66.6: criteria 22 and 24 put tensions into that reduction, so they keep their assertions and read its chords without the tensions (decided by Claude on December 27, 2026, pending Nico's confirmation).
22. `voice_from_planes` gives a voice the tensions of its plane whose stream is that of its plane note in the event's first window, from every window of the event, cut at the chord's end; a tension of another stream of the same plane is not shown (synthetic).
23. `reduction_score` (synthetic, 4/4): a quarter chord whose alto has a 4 3 in eighths writes the alto as two attacked eighths and the other voices as quarters; a half note chord with a suspension of a quarter writes the dissonance and the resolution as quarters; a tension crossing a bar line is split and tied there; a dissonance with `tied_into` is tied to the voice's previous piece of the same pitch, also across chords, and attacked when no other voice attacks at that onset; the fermata is on the first piece of each voice.
24. **BWV 66.6** (7.3): in the output of `reduce bach/bwv66.6`, the alto at onset 13 sings F#4 for a quarter, attacked, then E4; the tenor at bar 8 beat 3 sings C#4 then B3; at level 1 and at level 2 alike.
25. Reading back with `read_grand_staff_file` the file written for any reduction with tensions gives `reduction_score` of it (hypothesis and BWV 66.6), extending spec 003 criterion 21.
26. **Manual, by Nico:** BWV 66.6, 318 and 291 opened in Sibelius after 005c show their suspensions as two notes in one voice inside a chord, with the chord names of the resolution. Recorded as checked boxes in the PR.

### All pull requests

27. Every new function is deterministic, and permuting the parts of a score does not change tensions, color tones, guard lines or voiced tensions (hypothesis).
28. All commit checks pass and the full suite passes in CI, with the committed files of specs 001, 002 and 004 unchanged except as this spec states.
29. Documentation: ADR 0010 accepted with 005b; glossary entries for appoggiatura, color tone, tension, surface ornament, strong pitch class, sustained pitch class, guard (lost pitch class file) and voiced tension, and the changed entries for chord tone, non chord tone, suspension, harmonic window, level 1 and voiced chord; architecture section 3 step 2, section 7, section 8 level 1 and section 11 (the open decision on suspensions is closed).

### Properties numbered for the test plan

30. **The guard is empty for four voices:** for any four part score of `scores()` with default settings, after 005b, `lost_pitch_class_lines` is empty.
31. **A tension does not change the harmony:** inserting into a chord of a generated score a 4 3 (the fourth tied over a tactus onset, prepared consonantly, falling by step within half a tactus while the bass holds) leaves the pitch classes of every window unchanged and adds exactly one tension.
32. **Order independence:** permuting the notes given to `classify_dissonances` does not change its result.

## 5. Test plan

### Concrete cases

* **BWV 66.6**, the reference chorale: its suspensions (criteria 4, 16, 24), the resolution E#4 of bar 7 (criterion 16), the guard lines before and after (criteria 4, 16), the manual check (criterion 26).
* **BWV 252, bar 4, beat 1**: the seventh spread across streams (criteria 5, 14).
* **BWV 161.6, last bar**: the third of the final chord from a fermata note in an instrument (criterion 15).
* **BWV 318, 322, 334, 264**: the cadential six four whose root is held as the 4 of a 4 3 (criteria 9, 17).
* **BWV 291, bar 3, beat 3**: a 4 3 prepared by a chord seventh (criterion 17).
* **BWV 86.6, bar 4, beat 2; BWV 184.5, bars 4 and 13, beat 3**: 4 3 over V7 and over a held bass on the next beat (criterion 17).
* **BWV 351, bar 9, beat 3**: the appoggiatura case (criterion 17).
* **BWV 94.8, bar 11, beat 4**: the ninth of color left unidentified (criterion 18).
* **Synthetic scores** with `tests/core_builders.py` and `tests/analysis/harmony_scores.py`: criteria 2, 3, 9 to 13, 21 to 23.

### Hypothesis properties

New strategy: `scores_with_tensions()`, a score of `scores()` into which suspensions (tied or repeated, 4 3, 7 6, 9 8) and appoggiaturas are inserted at tactus onsets where their shape is valid.

* **The guard is empty for four voices** (criterion 30).
* **A tension does not change the harmony** (criterion 31), and the tension's dissonance pitch class is never among the chord tones of its window unless another voice sounds it.
* **Resolutions stay:** the resolution note of every tension is a chord tone.
* **Order, part order and determinism** (criteria 27, 32).
* **Transposition:** transposing a score with spelling transposes every tension and color tone and keeps their kinds and rules.
* **Monotony of the settings** (criterion 19).
* **Voicing invariants** (voice leading): a voiced tension lies inside its chord; its resolution is a melodic step from its dissonance; a voice's pitches inside a chord are its chord pitch, its dissonances and their resolutions; no tension in a resting voice.
* **Harmonic rhythm with tensions:** in `reduction_score`, every voice attacks at each chord onset where it sounds (except a dissonance with `tied_into` when another voice attacks), at each tension onset and at each resolution onset, and nowhere else; the voices never overlap; the total duration equals the span of the chords.
* **Round trip of the reduction with tensions** (criterion 25).

## 6. Decisions taken in this spec

Musical readings go to ADR 0010. Each names its alternative.

1. **Three functions of a dissonance** (Nico, December 25, 2026, decision 2): color, tension, surface ornament, by what the note does.
2. **Tension candidates** (theory, common practice voice leading; thresholds project, decided by Claude on December 25, 2026, pending Nico's confirmation): the suspension of spec 003, and the appoggiatura, accented and unprepared, resolving by step either way within half a tactus. *Rejected:* separate kinds for the accented passing and neighbor tone, which name intervals and motion rather than function (Nico, decision 2).
3. **Preparation by a chord member** (project, decided by Claude on December 25, 2026, pending Nico's confirmation): a preparation is valid when consonant or when its verticality is a chord of the vocabulary. *Rejected:* consonance alone, which misses the 4 3 after a six four and the 4 3 prepared by a seventh (section 3.11).
4. **The harmony holds** (project, decided by Claude on December 25, 2026, pending Nico's confirmation): resolution inside the tactus, or the same lowest pitch class at the resolution. *Rejected:* comparing whole verticalities, which a moving inner voice would always change.
5. **Color at a change of harmony** (Nico, decision 2; the operational test decided by Claude on December 25, 2026, pending Nico's confirmation): a dissonance resolving only when the bass changes is a color tone when its verticality is a seventh chord, and a tension otherwise. *Rejected:* every such dissonance a color tone, which would turn suspensions with a change of bass into unidentified sonorities.
6. **Sustained pitch class** (Nico's criterion "how many voices sustain the pitch class"; the operational rule decided by Claude on December 25, 2026, pending Nico's confirmation): another voice sounding the pitch class at the resolution makes a color tone (section 3.3, step 2). A protection of pitch classes sustained across streams from removal was dropped (Nico, December 26, 2026).
7. **The six four stays a chord** (Nico, November 26, 2026, spec 003 open question 2; the test decided by Claude on December 25, 2026, pending Nico's confirmation).
8. **Resolutions and fermata notes are chord tones** (project, decided by Claude on December 25, 2026, pending Nico's confirmation). *Rejected:* letting the neighbor rule remove a resolution, which hides where the tension goes.
9. **A resolution sounding only in an instrument gives the chord its tone** (decided by Claude on December 25, 2026, pending Nico's confirmation), through the fermata rule in BWV 161.6; tensions are not judged in supporting streams in this version. *Rejected:* tensions in every stream, which would read flute figuration as chains of appoggiaturas and add the pitch class of every short resolution.
10. **Level 1 removes surface ornaments** (decided by Claude on December 25, 2026, pending Nico's confirmation; section 3.2).
11. **Labels name the harmony of the resolution, no ninth quality** (Nico, decision 4; the ninth decided by Claude on December 25, 2026, pending Nico's confirmation, after section 3.9).
12. **The guard** (Nico, decision 5; definition decided by Claude on December 25, 2026, pending Nico's confirmation): strong means sounding for half a tactus from a tactus onset, in any streams but percussion; its setting lives in the evaluation module. *Rejected:* sharing the analysis setting, which would let a change of the analysis move the net.
13. **Voiced tensions** (decided by Claude on December 25, 2026, pending Nico's confirmation): shown for the voice's own stream, from every window of the chord, cut at its end; the fermata on the attack. *Rejected:* only the first window's tensions, which would hide a 4 3 in the second half of a merged level 2 chord.
14. **Three pull requests, the guard first** (decided by Claude on December 25, 2026, pending Nico's confirmation), so that the effect of the rules shows as lines leaving the guard file. *Rejected:* one pull request of about 2600 lines.
15. **The harmony left at the resolution** (Nico, December 29, 2026; section 3.3, steps 3 and 4): a change of the lowest note counts inside the tactus too, and an ornamental lowest note counts only when another voice makes its pitch class more than an ornament. *Rejected:* counting every change of the lowest note, the first rule, which also fired on passing basses (300 candidates of the four plane chorales turned color and 16 identified stretches became unidentified). *Rejected:* never counting an ornamental lowest note, which left BWV 66.6, bar 7, the case the rule was made for, reading `E#dim7/B`, since its C#3 is a passing tone.

## 7. To verify before implementation

Facts this spec relies on that need running code; the main session measures them and writes the answers here before the slice that needs them starts. **Read for this spec, without running code:** the committed `tests/eval/expected_reductions.txt` at main 0530327 (every reading quoted in sections 1, 3.9 and 3.11), spec 003 section 7 item 2 (the BWV 66.6 notes), spec 004 section 4.4 and section 7 (the measurements of December 8, 2026), and the main session's description of BWV 252 and 161.6. The corpus files under `.venv` are compressed MusicXML (`.mxl`) and were not read.

1. **BWV 252, bar 4, beat 1** (005a, 005b): the sounding notes of every stream from 3.4 to 4.2 with onsets and ends. In particular, whether horn 2's G4 is one sounding note tied from bar 3 beat 4 (then it lasts a tactus and a half, and spec 004's duration clause would already count it) or an eighth attacked at 4.1 (as spec 004's table says, "an eighth, then D4"): the two descriptions disagree. Also the readings of 4.1 on the 004a1 branch with each wording of section 4.4, and the state of PR #38.
2. **BWV 161.6, last bar** (005b): the events of the Recorders part from 12.2 to the end (a divided event? where the A5 is attacked, the G#5 and its fermata), why main does not read the A5 as a suspension at 12.3 (a divided event, or the dissonant preparation at 12.2, where main reads `?(C,E,A,B)`), and the reading on the 004a1 branch (reported `?(E,B)`).
3. **BWV 66.6** (005a to 005c): its four suspensions (spec 003 names three: alto bar 4 beat 1, alto bar 7 beat 1, tenor bar 8 from beat 2), with the onset, the tactus onset, the end, the resolution, the bass at the tactus onset and at the resolution, and the interval over the bass; whether the bass sounds B at bar 8 beat 4; whether the alto E4 of bar 8 becomes an appoggiatura or a suspension prepared by a chord member; the phrase number of each; the guard lines of 005a; any reading that changes with 005b.
4. **The cases of section 3.11** (005b): at BWV 318 13.2, 322 8.2, 334 2.2, 264 3.4, 291 3.3, 86.6 4.2, 184.5 4.3 and 13.3, and 351 9.3, which voice holds the dissonance, whether it is tied, repeated or attacked, its preparation, the resolution and its onset, and the bass at both moments; the rule that decides; the reading after 005b. From the guard file of 005a, the first chorale in file order, outside BWV 66.6, with a 9 8 and the first with a 7 6, for criterion 17. If a case fails, the next case of its row replaces it.
5. **Corpus counts** (005a and 005b), over the 333 four plane chorales and the 17 others: the guard lines of 005a, by kind; after 005b, the tensions by kind; the suspensions of main that become color tones, by rule, with the first ten places; the suspensions gained by the chord member preparation; the appoggiaturas; the six fours kept by step 1 that main read as suspensions; the protections fired (resolution, fermata, sustained pitch class); the windows, the unidentified windows and the level 2 events before and after; the changed lines of the reductions file; the guard lines left. Also the suspensions whose resolution, at the next tactus onset, meets a bass passing tone, which the test of the harmony holding reads as a change of bass.
6. **Ninths after 005b**: the windows whose names stack as root, third, seventh and ninth (with or without fifth), and as a triad with an added ninth, with places, against the 3 and 148 of section 3.9.
7. **Writing tensions** (005c): that music21 writes and reads back a tie from the last piece of one chord into the first of the next in one staff voice, and the segments of a tension crossing a bar line; how Sibelius shows them.
8. **Time**: the time of the full evaluation with the two new files against today's.

### Measured on December 26, 2026

By the main session, with throwaway probes outside the package (music21 10.5.2, main at 0530327 unless said otherwise). Items 5, 6 and 8 need the implementation and stay open.

* **Item 1, BWV 252.** Horn 2 has G4 as a quarter at bar 3 beat 4 tied to an eighth at bar 4 beat 1, then D4: one sounding note of a tactus and a half. Spec 004's table read only the tied tail. In the same tactus the alto sings E4 and F#4 as sixteenths and G4 from bar 4 beat 1 plus 1/2, so pitch class G sounds through the whole beat, split between horn and alto; soprano A4, tenor E4, bass C3 (then B2 and C3 as sixteenths). Main reads `4.1 Am7/C ii65 | 4.1+1/2 ?(D,E,G,A)`; the 004a1 branch at f9ab2c2 reads `4.1 Am/C ii6 | 4.1+1/2 ?(E,G,A)`, because its tactus by tactus rule judges the horn alone. PR #38 is being amended (decided by Nico on December 25, 2026) to add, in each tactus, the time a kept stream sounds the same pitch class, which restores `Am7/C`; the protection of section 3.4 must therefore be a no op there, as this spec expects. The second half of the beat stays unidentified on both, because the bass B2 cuts the window: a limit of spec 003 that this spec does not address.
* **Item 2, BWV 161.6.** The Recorders part has no divided events in the last bar: C5, E5 sixteenths, A5 attacked at 12.2 plus 1/2 and tied to an eighth at 12.3, then G#5 as an eighth with a fermata at 12.3 plus 1/2; the choir holds E2, B3, B3, E4 from 12.3 with fermatas. Main does not read the A5 as a suspension because its preparation is dissonant: at its attack the alto sounds B3 (a seventh below A5 modulo the octave), itself a passing tone before A3. So the chord member preparation of section 3.3 does not rescue it either (A, C, E, B is not in the vocabulary); the fermata protection of section 3.4 is what gives the final chord its G#. **Consequence for 005b:** judge a preparation against the chord tones of its window, not against every sounding note, or accept that only the protection fixes this case; the implementer measures how many corpus suspensions each choice adds and reports it before deciding (decided by Claude on December 26, 2026, pending Nico's confirmation).
* **Item 3, BWV 66.6.** Main recognizes four suspensions, not three: alto F#4 to E4 at bar 4 beat 1 over G#3 (7 6, sounds one tactus); alto F#4 to E#4 at bar 7 beat 1 over B2 (dissonant against an upper voice, half a tactus); tenor C#4 to B3 at bar 7 beat 2 over D3 (7 6, half a tactus); tenor C#4 to B3 at bar 8 beat 3 over B2 (9 8, one tactus, tied from beat 2). **Corrected by 005b:** the bass sounds B2 at bar 8 beat 3 and moves to C#3 at beat 4 (this item first said B2 at beat 4). All four are expected tensions of criterion 17, and all four are lines of the 005a guard file on main.
* **Item 4, corpus suspensions on main.** In the 331 chorales of four parts main recognizes 2329 suspensions, all removed from the reduction today. **Corrected by 005a:** the split by figure first given here (726 4 3, 600 9 8, 495 7 6, 476 other) came from a cruder probe that measured against the lowest chord tone of the window, not the lowest other voice at the beat, and is withdrawn. The guard of 005a reads the figure over the lowest other voice at the beat, holding its pitch class until the resolution; over the 333 four plane chorales it gives 546 4 3, 288 9 8, 318 7 6 and 1179 others (against an upper voice, over a moving lowest note, or another figure). First 9 8 outside BWV 66.6 in corpus order: BWV 269 bar 15 beat 2, alto A4 to G4 over G2. First 7 6: BWV 269 bar 12 beat 1, alto A4 to G4 over B2. First 4 3: BWV 269 bar 12 beat 3, alto G4 to F#4 over D3. The candidates of section 3.11 were not checked one by one; the implementer does it in 005b.
* **Item 7, ties.** music21 writes and reads back, in one staff voice, a quarter tied to an eighth followed by a resolution eighth (two `<tied>` elements, values and tie types unchanged). Ties across a bar line and the display in Sibelius are checked by Nico on the first output of 005c.

### Measured with 005a on December 26, 2026

By the implementer, on main at 9ddcf4e, with 004a1 merged; 333 chorales with four planes in every phrase and 17 others.

* **Guard lines:** 2630. In the 333, 2331, all suspensions: 546 4 3, 288 9 8, 318 7 6 and 1179 against an upper voice, over a moving lowest note or with another figure. In the 17, 299: 184 supporting ornaments, 109 suspensions (13 4 3, 7 9 8, 10 7 6, 79 others) and 6 notes in no window (BWV 41.6). A figure here is the interval over the lowest note of the other voices at the tactus onset, when that note keeps its pitch class until the resolution.
* **Recognized suspensions:** 2329 in the 331 chorales of four parts, the total measured on main at 0530327. The split by figure above does not reproduce the one of item 4, which uses another reading of the figure. Of the 2348 suspensions of the 333, 17 have no line of their own: 11 pitch classes taken by another chord tone, 5 sounding less than half a tactus and 1 sharing a line.

**Item for 005b, a question for Nico (BWV 252, bar 9, beat 3).** In phrase 5, on the second eighth of beat 3, the alto falls from its suspended B4 to A4 and horn 2 moves to A4 over F3 and C. Main reads `9.3+1/2 ?(C,F)`; before 004a1 it read `F VI`. The alto's A4 is classified as an anticipation (it is repeated on beat 4), and the supporting note rule adds to the horn's A only the time a kept stream has sounded A as a chord tone: the resolution of a kept suspension does not count before it sounds, so the horn's A is a supporting ornament. The guard does not show the lost A, which starts between beats; its line at that beat is the suspension itself, `bach/bwv252: phrase 5, 9.3 B: Alto (part 4, voice 1) B4 suspension`. The rule of section 3.3 that a resolution is a chord tone is expected to bring back the alto's A4 (not run). **Question:** should this eighth be read `F VI`, with the A4 counting as the arrival of the suspension, and should the time of a suspension's resolution count for an instrument's note of the same pitch class in the supporting note rule?

### Measured during 005b on December 26, 2026, before the decisions of that day

By the implementer, on main at d141822: the rules of section 3.3 implemented as written, and the protections of section 3.4 and every amendment below reproduced by probes outside the package. 333 chorales of four planes and 17 others (BWV 66.6 apart). The rules of section 3.3 as first approved contradicted criterion 16, section 3.11 and spec 004 criteria 12 and 13. **Nico decided on December 26, 2026:** amendments (a) to (c) below; a held note judged at every tactus onset (contradiction 4); `Bm` at BWV 66.6 bar 8 beat 3 (contradiction 3); suspensions of supporting streams listed in the guard with their own reason (contradiction 5); the changed spec 003 test added to criterion 8; and the preparation by a chord member kept (item 2). The sections above state the amended rules.

**Contradictions.**

1. **The appoggiatura rule takes chord members.** "Dissonant at t" is symmetric, so the consonant partner of a suspension, a root under a seventh or a note a second from a percussion note qualifies. BWV 66.6 bar 4 beat 1: the bass G#3, a seventh under the suspended F#4, falls to F#3 and becomes an appoggiatura, so the reading is `?(E,F#,B)` where criterion 16 asks for `E/G#`. BWV 136.6 bar 1 beat 4: the tenor's root C#4 gives `Em/G` for `C#m7b5/G`. BWV 91.6 bar 8 beat 1: the timpani D makes the soprano's C5 an appoggiatura and `Am` is lost. Of 964 appoggiaturas in the four plane chorales, 453 sound where all the pitches already form a chord of the vocabulary, and 500 are in the lowest voice.
2. **Step 2 reads a bass that arrives with the resolution as sustaining.** BWV 66.6 bar 8: the bass sounds B2 at beat 3 and C#3 at beat 4 (item 3 above says B2 at beat 4, which is wrong). The tenor's C#4 to B3 therefore meets step 2 and is a color tone, where criterion 16 asks for a suspension.
3. **The reading at bar 8 beat 3 of BWV 66.6 changes under any variant.** The alto E4 to D4 is a suspension prepared by a chord member, so the window reads `Bm` where main reads `?(E,F#,B)`, against "the reading of main" of criterion 16.
4. **A tied note is judged only at the first tactus onset after its attack** (spec 003). BWV 184.5 bars 4 and 13 (the tenor D4 held from beat 1 to beat 4) cannot read as section 3.11 expects. 61 notes of the corpus would be suspensions only at a later onset.
5. **Supporting streams keep their suspensions out of the tensions**, so 18 of them remain guard lines in the 17, against section 3.8 and criterion 20, which expect only supporting ornaments.

**Amendments adopted.** E: (a) the dissonance of an appoggiatura is judged against the harmony (suspensions read as resolved, percussion left out); (b) a note that is then the root, third or fifth of a chord of the vocabulary is no appoggiatura; (c) step 2 asks the other voice to sound the pitch class at t and at the resolution. E meets criteria 9 to 11, keeps every spec 004 draft reading and reads `E/G#` at BWV 66.6 bar 4; contradictions 3 to 5 remain. Excluding every chord member instead would break criterion 10 (F4 over G, B, D forms G7).

| Count (333 / 17) | main | as written | E |
|---|---|---|---|
| Suspension tensions | (2329 in 331, item 4) | 1891 / 69 | 1929 / 71 |
| Appoggiaturas | none | 964 / 62 | 777 / 46 |
| Color, chord member | none | 611 / 45 | 618 / 45 |
| Color, sustained pitch class | none | 168 / 375 | 13 / 354 |
| Windows | 17362 / 1119 | 17256 / 1162 | 17247 / 1162 |
| Unidentified windows | 1962 / 192 | 1573 / 201 | 1452 / 193 |
| Level 2 events | 16361 / 1042 | 16196 / 1082 | 16153 / 1081 |
| Changed reduction lines | | 1264 / 58 | 1178 / 57 |
| Guard lines | 2331 / 299 | 0 / 104 | 0 / 105 |

As written, the protections of section 3.4 fire only in the 17: the sustained pitch class 351 times and the fermata once.

**Item 2, the preparation.** Suspension candidates before the fate tests: consonant preparation 2348 / 97; chord member (section 3.3) 2660 / 120; chord tones of the window (unaccented ornaments left out of the preparation) 2643 / 121. Neither choice affects BWV 161.6: the Recorders are a supporting stream, which has no tensions, and the fermata protection alone gives the final `E` its G#.

**The 1179 other suspension lines of the guard**, as written: 1015 over a lowest voice that moves before the resolution (542 color as chord member, 428 suspensions, 39 color as sustained, 6 chord tones), 84 in the lowest voice (all suspensions), 68 against an upper voice (67 suspensions, 1 color) and 12 with another figure over a held lowest note (all suspensions). Of the 546 4 3 lines, 459 stay suspensions, 83 become chord tones (six four) and 4 color; 9 8: 287 suspensions, 1 color; 7 6: 318 suspensions.

**Readings** (as written and under E unless said). BWV 252 bar 4 beat 1: `Am7/C`, unchanged. BWV 252 bar 9 beat 3: `?(C,F)` becomes `F` on the second eighth, because the alto's A4 is now a resolution and so a chord tone. BWV 269 bar 12 beats 1 and 3 and bar 15 beat 2: the 7 6, 4 3 and 9 8 are suspensions, readings unchanged. BWV 161.6 final chord: `E`, with the recorders' G#5. BWV 318 13.2 and BWV 322, 334, 264: `D`. BWV 291 3.3: `C`. BWV 86.6 4.2: `F#7`. BWV 351 9.3: `G`, a suspension (the C is prepared). BWV 94.8 11.4: `E7`, no longer a ninth sonority.

Not measured: ninths (item 6), time (item 8) and resolutions that meet a bass passing tone.

**Found while testing criterion 30** (decided by Claude on December 26, 2026, pending Nico's confirmation): a random four part score can have a note carried into a phrase before its first attack, which lies in no window (spec 003), so the guard lists it as `no window`. No rule removes it, and the property leaves those lines out; the 333 four plane chorales have none.

### Measured with 005b (the rules of section 3.3) on December 26, 2026

On the code of the branch, 333 chorales of four planes / 17 others, before the protections of section 3.4, with the root, third and fifth exemption of suspensions.

* **Item 5.** Tensions: suspensions 1897 / 74, appoggiaturas 771 / 45. Color tones: chord member 608 / 45, sustained pitch class 8 / 6. Windows 17362 to 17237 / 1119 to 1117; unidentified 1962 to 1408 / 192 to 169; level 2 events 16361 to 16141 / 1042 to 1038. Changed reduction lines 1179 / 57. Guard lines 2331 to 0 / 299 to 208 (182 supporting ornaments, 6 notes in no window, 18 of supporting stream suspensions and 2 with both).
* **Windows since December 29, 2026** (section 3.3, steps 3 and 4; four planes / the others, then all 350 in the test of spec 003, section 7, item 6): windows 17237 to 17237 / 1121 to 1122; unidentified 1408 to 1406 / 159 to 159. The test counts, in the four plane chorales, 17237 windows, 3623 shorter than a tactus (3620 before) and 93 with a voice crossing, and over the 350 18359, 3966 and 120 (18358, 3962 and 120 before). Tension candidates turned color: 156 / 20.
* **The suspensions of main** (2348 / 153) are now: suspensions 1679 / 61, color as chord member 542 / 34, color as sustained 3 / 0, six fours 90 / 1, other chord tones 34 / 1, supporting stream suspensions 0 / 56. New suspensions: 191 / 9 by the chord member preparation, 27 / 4 at a later tactus onset.
* **A bass passing on the beat of the resolution** (the last count of item 5): 148 / 14 suspensions resolve on the next beat while the lowest voice passes by step there. The rule of the harmony holding reads it as a change of bass: 97 / 9 become color tones, 36 / 2 stay suspensions and 15 / 3 are neither.
* **Item 6.** Unidentified windows stacking as root, third, seventh and ninth: 4 / 16 (3 dominant ninths in section 3.9, in the whole corpus); as a triad with an added ninth: 55 / 6 (148 before). No chord quality is added.
* **The guard's suspensions that were no 4 3, 9 8 or 7 6** (1179 of the 2331 lines of the four plane chorales before 005b, counted line by line): 615 are now tensions, 541 are color tones as chord members and 23 are chord tones. By the figure read before: over a moving lowest note 1015 (452 tensions, 541 color, 22 chord tones), in the lowest voice 84 (83 tensions, 1 chord tone), against an upper voice 68 and another figure over the held lowest note 12 (all tensions). Of the other three figures, 4 3 546 are 452 tensions and 94 chord tones, 9 8 288 are 284 tensions and 4 chord tones, and 7 6 (318) are all tensions.
* **The root, third and fifth exemption for suspensions** (decided by Nico on December 26, 2026), measured. Of 270 / 24 suspensions that hold a note a fifth or a tritone above the lowest sounding note and resolve to a fourth or a tritone above it, 11 / 0 are no longer suspensions. It changes 42 reading positions in 30 chorales, all of four planes, names 27 that were unidentified and loses no name. BWV 252, bar 4, beat 2+1/2, still reads `?(D,F#,G,A)` where main read `D V`: the alto's G4 is no suspension, since its preparation is dissonant in no chord, so it is not read as its resolution and the soprano's A4 is judged against D, G and A. In all, readings that main identified at a surface position and are now unidentified remain far fewer than the unidentified windows that gained a name.
* **Known case, for Nico to judge in practice: BWV 252, bar 4, beat 2+1/2 reads `?(D,F#,G,A)`** (accepted as is, decided by Claude on December 27, 2026, reported to Nico). The alto's G4 is a fourth over D that falls to F#4, but its preparation is invalid, so it is no suspension and the exemption cannot reach the soprano's A4 beside it. A wider reading was tried, in which every dissonance falling by step counts as resolved: it changes 409 reading positions, loses 53 chord names and still does not reach this place. The rule is not widened.
* **Section 3.4, clause 1 (notes under a fermata), measured.** It fires once, at BWV 161.6, and changes one position of the reductions: the last one reads `E`, with the recorders' G#5. With that final chord the key of the chorale reads E minor where main read A minor, so its Roman numerals change. No four plane chorale changes.
* **Section 3.4, clause 2 (a pitch class sustained across streams), measured and dropped** (decided by Nico on December 26, 2026). As written it fired 350 times, all in the 17 other chorales, changed 104 positions in 11 of them and left 22 more unidentified. It counted a note that is itself removed, so a doubled passing tone or a doubled appoggiatura became color, against spec 004's rules that an octave doubling adds no pitch class and that a passing tone does not complete a beat. Counting only notes that the harmony counts, it fired 76 times and changed no reading. BWV 252 bar 4 already reads `Am7/C` without it.
* **The key of BWV 161.6** (decided by Nico on December 26, 2026). Version 1 keeps E minor, as ADR 0008 and spec 003 slice 003e say: the last phrase of a piece is never a half cadence. The Phrygian reading (A minor closing on a Phrygian half cadence) is deferred to issue #40.

## 8. Open questions for Nico

Answered by Nico on December 25, 2026: he adopted both recommendations. Question 1: a suspension is tied into its chord only when the source ties it and another voice attacks there; a repeated suspension stays attacked. Question 2: the appoggiatura limit stays at half a tactus in v1, and whole tactus cases are judged in the output.

1. **Tie a suspension into its chord when the source ties it?** In harmonic rhythm every chord is attacked in every voice (spec 003, decision 5), so a suspension prepared by a tie would be written attacked, and a student would read it as an appoggiatura. *Recommendation:* tie it, only when the source ties it (`tied_into`), and only where another voice attacks, so the chord change stays visible and the Roman numeral keeps its carrier; a repeated suspension (BWV 66.6, bar 4) stays attacked, as Bach wrote it. If you say no, `tied_into` is removed and every dissonance is attacked.
2. **Appoggiaturas of a whole tactus.** An unprepared dissonance on the beat that resolves on the next beat over the same bass, such as BWV 86.6 bar 1 beat 2 (`?(E,A,B)`, then `E V` on beat 3), stays a chord tone with the default of half a tactus, so its window stays unidentified. In the chorales the harmony changes about once per beat, so a whole beat dissonance is as often a chord of its own (a suspended chord, a passing six four) as an appoggiatura. *Recommendation:* keep half a tactus in v1, judge the remaining whole beat cases in the output (they are the unidentified sonorities of a tactus in the reductions file), and widen the setting later if your ear asks for it.

## 9. Size

| Slice | Source | Tests | Committed files | Total, about |
|---|---|---|---|---|
| 005a | `eval/lost_pitch_classes.py` 170 | 280 | guard file (one line per lost strong pitch class) | 450 plus file |
| 005b | core harmony 130, settings 20, `sounding_notes.py` 15, `non_chord_tones.py` 260, `color_tones.py` 150, segmentation 80, `eval/tensions.py` 110 | 650 | tensions file (one line per phrase with a tension), reductions and guard regenerated | 1415 plus files |
| 005c | core reduction 170, `voicing/planes.py` 50, architecture sections 7 and 8 | 480 | none | 700 |

If 005b passes 1500 lines in practice, the natural cut is the tension rules and the segmentation first (section 3.3, with the tensions file), then the protections of section 3.4 with the regenerated guard.

## References

Aldwell, E., Schachter, C., & Cadwallader, A. (2011). *Harmony and voice leading* (4th ed.). Schirmer.

Kostka, S., Payne, D., & Almén, B. (2018). *Tonal harmony* (8th ed.). McGraw Hill.
