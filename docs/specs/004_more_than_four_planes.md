# Spec 004: reduction of textures with more than four planes

Issue: #31, "Reduction of textures with more than four planes"
Status: Approved by Nico, December 24, 2026 (gate 1). He confirmed every decision of section 8 to judge them in practice on the output, not on paper
Related: spec 002 (planes, fusion of doublings), spec 003 (section 3.7 and its decision on the bass plane and inversion, open question 3), ADR 0004, ADR 0005, ADR 0007, ADR 0009 (new, Accepted), issue #22, Nico's draft of December 8, 2026 (`spec_004_draft_nico.pdf`, in Spanish, outside the repository)

**Main points to review:** the division in three slices and the membership rule of 004a (section 2); which notes count for the harmonic reading (section 4.4), the only change to the analysis, which leaves the 333 chorales of four planes untouched; the inner voice rule (section 4.6); the decisions taken by Claude and by the main conversation (section 8); the open question on issue #22 (section 9). Every musical choice is marked **theory** (with source), **draft** (Nico's draft of December 8, 2026) or **project**.

## 1. Context

Spec 003 voices only phrases of exactly four planes, so 17 of the 350 chorales are analyzed and named but refused (`UnsupportedTextureError`). Issue #31 lists what those 17 contain, in its own terms: a real fifth voice (BWV 27.6); an instrumental descant above the soprano (BWV 161.6, 172.6, 136.6, 248.23 2); brass in harmony (BWV 29.8, 19.7, 91.6, 250, 248.9 1); brass partly doubling (BWV 112.5, 251, 252); timpani (BWV 41.6, 248.9 1, 91.6, 29.8, 19.7, 190.7); independent strings (BWV 70.11); large mixed orchestration (BWV 190.7, 41.6, 248.42 4); one part with two notated voices (BWV 248.23 2); a plane count changing by phrase (BWV 41.6, 29.8, 190.7, 250); long phrases without fermatas (BWV 248.42 4, 53 bars; BWV 248.23 2, 14 bars).

Nico's draft of December 8, 2026 states the musical aim: reduce to four voices a texture of more than four planes, **keeping the lines that organize the passage and the notes that explain its harmony**. It evaluates the 17 chorales bar by bar, proposes five rules (melody and bass per stretch; bass line distinct from the lowest sounding note; harmonic contribution judged before choosing voices; inner voices from source lines with octave transfer; percussion and pedals classified by passage) and six acceptance cases, and leaves four decisions to refine. Fessel gives the frame to recognize planes and doublings; the priorities for choosing voices and keeping chord tones are Aretz decisions (draft, citing ADR 0004 and architecture section 7). The main session checked eight observations of the draft against the corpus on December 8 and all match (BWV 27.6 bar 2 beat 2; 251 bar 1 beat 2; 70.11 bar 2 beat 2; 91.6 bar 8 beat 1; 29.8 bar 6 beat 3; 172.6 bar 6 beat 2; 19.7 bar 11 beat 1; 252 bar 4 beat 1).

**What the code already does.** The harmonic analysis of spec 003 already hears every plane: segmentation and the phrase key read the notes of all leaves. The refusal happens only at voicing. So this spec is less about adding notes from omitted planes than about deciding **which notes should not count, or how they count**, and about **redistributing an already read chord into four chosen lines**. Today's committed readings show the cost of hearing everything alike: BWV 29.8 bar 6 beat 3 reads `A7 V7` in root position because the timpani A2 lies under the vocal bass G3 (the draft reads A7/G); BWV 91.6 bar 8 beat 1 reads `?(C,D,E,A)` because the timpani D joins A, C and E; BWV 70.11 bar 2 beat 2 reads `G7 V7` with an eighth note F5 of the violin as its seventh. Many of the draft's readings are already right (`D7` at BWV 251 bar 1 beat 2, `C7` at 172.6 bar 6 beat 2, `C7/E` at 19.7 bar 11 beat 1, `D7/A` at 91.6 bar 5 beat 1, `Bm` at 190.7 bar 6 beat 1, `C#m7b5/G` at 136.6 bar 1 beat 4) and must stay so.

## 2. Division of the work

Agreed with Nico on December 8, 2026. Each slice has its own spec or section and its own gate.

* **004a, the choir sings throughout** (this spec, complete design). Chorales in which every phrase of more than four planes has a vocal soprano for the melody, a vocal bass (or a continuo) for the bass, and no instrumental stretch. Melody and bass are chosen per phrase; every plane gets a role; the notes of instruments and timpani count for the harmony by role; inner voices come from source lines with octave transfer; simple priority rules, no numeric cost. Expected members, from the draft and spec 002's facts: BWV 27.6, 161.6, 172.6, 136.6, 19.7, 91.6, 250, 112.5, 251, 252, 190.7, 70.11, 29.8 (13).
* **004b, stretches inside a phrase** (outline below). Chorales where the choir falls silent inside a phrase while instruments go on: BWV 248.23 2, 248.9 1, 248.42 4, 41.6 (draft: the choir is silent in bars 3, 10 and 14 of 248.23 2; in bars 3, 10, 14 and 15 of 248.9 1; enters only in bar 5 of 248.42 4; trumpets and timpani alone in bars 10 and 35 of 41.6).
* **004c, voice leading cost** (outline below). The cost based voicing of architecture section 7 and draft rule 4, last sentence.

**Membership is decided by code, not by this list.** The rule of section 4.9 refuses a phrase of more than four planes when it has an instrumental stretch, no vocal soprano, or neither vocal bass nor continuo; a chorale belongs to 004a when no phrase is refused. The list above could not be checked against the data while writing this spec (section 7, item 2). The member most at risk is **BWV 161.6**: it is one phrase of 12 bars, so its choir has no fermata inside it, and if the choir rests between lines while the flutes play on for two tactus or more, it moves to 004b. **BWV 190.7** (13 phrases, trumpets and timpani) is the second to check. Any chorale that moves is named in section 7, item 2, and its criteria move to 004b.

### 004b outline: stretches inside a phrase

* Segment each phrase into **stretches**: stretches where the choir sings and instrumental stretches (draft rule 1), using the instrumental stretches 004a already detects (section 4.3).
* Reassign melody and bass per stretch: in an instrumental stretch, the melody goes to the plane that carries a recognizable figure (the flutes of 248.23 2) and the bass to the continuo or the lowest sustaining plane (the oboe da caccia of 248.23 2; the timpani C as low support in 41.6, draft); a rule for how long a reassignment must hold (draft decision to refine 2, contrasting 248.23 2 and 248.42 4).
* Two notated voices in one instrumental part (248.23 2) are already two streams; if one of them is written as divided events, segregation is needed.
* Long phrases without fermatas (248.42 4, 53 bars; 248.23 2, 14 bars): whether a sub phrase segmentation is needed before voicing. It must not depend on slice 003e (PR #35) until that is merged.
* BWV 41.6 encodes voice and instruments in single parts (spec 002, section 5), so its vocal streams cannot be found by part name; 004b needs another reading there.
* The effect of issue #22 on 248.42 4, 248.23 2 and 248.9 1 (section 9) is judged here, with the reduction in hand.

### 004c outline: voice leading cost

* Dynamic programming over candidate voicings (architecture section 7): stepwise motion, parallel fifths and octaves, doublings, spacing, the piano hand spans, including the links between phrases (draft rule 4).
* It replaces the tie breaks of section 4.6 (vocal line, continuity, fewer transfers) by a cost, keeping the coverage of decisive chord members as a hard constraint, unless Nico decides otherwise.
* Weights in typed settings, tuned in practice against the output of 004a, which is the baseline in `tests/eval/expected_voicings.txt`.

## 3. Scope of 004a

### In

* A role for every plane of a phrase (melody, bass, inner line, doubling, harmonic filler, pedal, percussion), with the rule that assigned it, in the textural analysis (`core/texture.py`, `analysis/plane_roles.py`).
* Which notes count for the harmonic reading in phrases of more than four planes: kept streams, supporting notes judged by one typed setting, percussion recorded apart (`analysis/supporting_notes.py`, `analysis/harmonic_segmentation.py`).
* Voicing of phrases of more than four planes by roles, with traceability of the source of every voice and of octave transfers (`voicing/roles.py`, `core/reduction.py`).
* The refusal of phrases that need 004b, with the reason.
* Two new committed evaluation files and the regenerated reductions file.

### Out

* Everything in 004b and 004c.
* Any change to the analysis of phrases of at most four planes, and so to the 333 chorales that spec 003 voices (section 4.4).
* Rendering the difference between the bass line and the lowest sounding note on the score (decision 16): it is recorded in the model and in the evaluation file only.
* Changes to the non chord tone rules of spec 003 and to the key of a phrase (decision 11).
* Voicing phrases of fewer than four planes (refused, as in spec 003).
* Repertoire other than the chorales.

### Delivery

Two pull requests, in this order, each under about 1500 changed lines and mergeable on its own (section 10).

* **004a1, plane roles and the harmonic reading** (about 1450 lines plus committed files): roles in the core and the textural analysis, the supporting note rule, percussion notes, the changes to segmentation and plane notes, `tests/eval/expected_plane_roles.txt`, the regenerated `tests/eval/expected_reductions.txt`, glossary and ADR 0009. Nico sees which plane got which role and how the readings of the 17 chorales change before any voicing.
* **004a2, voicing by roles** (about 1250 lines plus the committed file): voice sources, `voice_reduction`, the refusal reasons, the command, `tests/eval/expected_voicings.txt`, architecture section 7. **The first output of the 13 chorales Nico can open in Sibelius.**

## 4. Design of 004a

### 4.1 Modules touched

```text
src/aretz_texture/core/texture.py                 PlaneRole, RoleRule, PlaneAssignment, PhraseRoles,
                                                  register_roles, PhraseTexture.roles (004a1)
src/aretz_texture/core/harmony.py                 NonChordToneKind.SUPPORTING_ORNAMENT, PercussionNote,
                                                  HarmonicWindow.percussion_notes (004a1); ChordMember,
                                                  ChordIdentity.member (004a2)
src/aretz_texture/core/reduction.py               VoiceName, VoiceSource, VoicedChord.sources,
                                                  VoicedChord.source_lowest, VoicedChord.omitted,
                                                  PhraseRefusal (004a2)
src/aretz_texture/core/errors.py                  VoicingRefusal, UnsupportedTextureError.reason (004a2)
src/aretz_texture/analysis/settings.py            PlaneRoleSettings, TexturalAnalysisSettings.roles,
                                                  NonChordToneSettings.minimum_supporting_chord_tone_duration
                                                  (004a1); DoublingSettings.minimum_attack_count_ratio if
                                                  Nico adopts it (section 9)
src/aretz_texture/analysis/plane_roles.py         assign_plane_roles, instrumental_stretches (004a1)
src/aretz_texture/analysis/texture.py             roles of each phrase (004a1)
src/aretz_texture/analysis/supporting_notes.py    classify_supporting_notes (004a1)
src/aretz_texture/analysis/chords.py              identify_pitches, extracted from identify_chord (004a1)
src/aretz_texture/analysis/harmonic_segmentation.py   kept, supporting and percussion notes (004a1)
src/aretz_texture/analysis/doublings.py           attack count ratio, only if Nico adopts it (section 9)
src/aretz_texture/voicing/roles.py                voice_reduction, refused_phrases (004a2)
src/aretz_texture/voicing/planes.py               unchanged
src/aretz_texture/eval/plane_roles.py             role lines, committed file (004a1)
src/aretz_texture/eval/voicings.py                voicing lines, committed file (004a2)
src/aretz_texture/eval/reductions.py              not voiced lines from refused_phrases (004a2)
src/aretz_texture/cli.py                          reduce uses voice_reduction (004a2)
```

Dependency direction (AGENTS.md): roles are computed in `analysis/` and travel in `core/` (`PhraseTexture.roles`); `voicing/roles.py` reads `HarmonicAnalysis` and `TexturalAnalysis`, both core models, and imports nothing from `analysis/`. All new code is pure. No new dependency, no change to `pyproject.toml`.

### 4.2 Plane roles (`core/texture.py`, 004a1)

The roles are assigned after the planes are identified, so they are the function of each stratum, not the "role classification" of parts that ADR 0004 replaced (ADR 0009).

```python
class PlaneRole(StrEnum):
    MELODY = "melody"  # gives the soprano
    BASS = "bass"  # gives the bass
    INNER_LINE = "inner line"  # a vocal line other than melody and bass
    DOUBLING = "doubling"  # an instrument doubling a kept plane in this phrase
    HARMONIC_FILLER = "harmonic filler"  # an instrument adding or reinforcing harmony
    PEDAL = "pedal"  # an instrument holding one pitch class through the phrase
    PERCUSSION = "percussion"  # timpani: never counts for the harmony


class RoleRule(StrEnum):
    REGISTER_ORDER = "register_order"  # at most four planes: spec 003 order
    VOCAL_SOPRANO = "vocal_soprano"
    HIGHEST_PLANE = "highest_plane"  # fallback; 004a refuses it
    VOCAL_BASS = "vocal_bass"
    CONTINUO = "continuo"
    LOWEST_PLANE = "lowest_plane"  # fallback; 004a refuses it
    VOCAL_LINE = "vocal_line"
    PERCUSSION_INSTRUMENT = "percussion_instrument"
    SINGLE_PITCH_CLASS = "single_pitch_class"
    PHRASE_DOUBLING = "phrase_doubling"
    INSTRUMENTAL_PLANE = "instrumental_plane"


class PlaneAssignment(BaseModel):
    plane_number: int  # as in spec 002: 1 is the highest plane of the phrase
    role: PlaneRole
    rule: RoleRule
    kept_streams: tuple[StreamReference, ...]  # streams whose notes count in full
    percussion_streams: tuple[StreamReference, ...] = ()  # streams that never count
    doubled_plane_number: int | None  # only for DOUBLING: the kept plane it doubles
    explanation: str  # one sentence for a musician, naming the streams


class PhraseRoles(BaseModel):
    planes: tuple[PlaneAssignment, ...]  # one per leaf, by plane number
    melody_stream: StreamReference | None  # the vocal soprano; None under REGISTER_ORDER
    instrumental_stretches: tuple[TimeSpan, ...]  # empty under REGISTER_ORDER


def register_roles(configuration: TexturalConfiguration) -> PhraseRoles: ...


class PhraseTexture(BaseModel):
    phrase: Phrase
    configuration: TexturalConfiguration
    roles: PhraseRoles  # new, required
```

Validators: `PhraseTexture` has one assignment per leaf, numbered 1 to the leaf count in order; each `kept_streams` is a subset of the streams of its leaf, as is each `percussion_streams`, and the two share no stream; with two or more planes exactly one `MELODY` and one `BASS`, on different planes (one plane: one `MELODY`); `doubled_plane_number` is given exactly for `DOUBLING` and names a plane with role melody, bass or inner line; `melody_stream`, when given, is a stream of the melody plane; stretches lie inside the phrase. `register_roles` is pure core: plane 1 melody, the last plane bass, the others inner lines, every stream kept, rule `REGISTER_ORDER`. Test builders that construct a `PhraseTexture` by hand use it (three test files).

### 4.3 Assigning roles (`analysis/plane_roles.py`, 004a1)

```python
def assign_plane_roles(
    score: Score,
    phrase: Phrase,
    planes: tuple[TexturalConfiguration, ...],
    settings: PlaneRoleSettings,
) -> PhraseRoles: ...


def instrumental_stretches(
    score: Score,
    phrase: Phrase,
    silent_groups: tuple[tuple[StreamReference, ...], ...],  # kept streams of melody, of bass
    instrument_streams: tuple[StreamReference, ...],  # neither vocal nor percussion
    minimum_tactus_spans: int,
) -> tuple[TimeSpan, ...]: ...
```

`analyze_texture` calls `assign_plane_roles` for every phrase with the leaves in register order; its signature does not change, since `TexturalAnalysisSettings` gains `roles: PlaneRoleSettings` with a default.

**Phrases of at most four planes** (project, decision 4): `register_roles`. In a phrase of four planes this is exactly spec 003 (ADR 0007, reading 12), whatever the part names, so the 333 chorales and the four plane phrases of BWV 29.8, 41.6 and 248.9 1 keep their analysis. Register order breaks its ties by part names and then by notes, as the role rules for more than four planes do, so that the order of the parts decides no role (criterion 30; decided by Claude on December 27, 2026, reported to Nico).

**Phrases of more than four planes** (project, ADR 0009). Names are read from `Part.name` only, as evidence of timbre (voice or instrument, and which instrument; Fessel's timbral similarity and dissimilarity, architecture section 5) and of the carrier of the chorale melody (decision 1). `Part.instrument_name` is not read: in the corpus it is a generic `Instrument N` or absent, so it carries no evidence (section 7, item 1). A name is normalized by lowering its case and removing dots; its **key** is its first word, and its **number** is the word right after the first word when it is written in digits or as a Roman numeral from I to IV, else none: "Soprano 1", "Soprano I" and "SOPRANO" have key `soprano` and numbers 1, 1 and none. A name belongs to a name set when its key is in the set, so the combined names of BWV 41.6 are read by their first word: `Soprano Oboe 1 Violin1` is a soprano without number and `Bass Continuo` a vocal bass (section 7, item 1). A stream is **vocal** when the name of its part belongs to one of the vocal name sets. Roles are assigned in this order, each plane taking the first that applies:

A **percussion stream** is a stream of a part whose name belongs to the percussion name set. Percussion is decided per stream, not per plane: fusion of doublings (spec 002) can join a timpani stream to a vocal bass that it doubles on nine of ten attacks, and the notes of a percussion stream never count in any plane, whatever role the plane takes (section 4.4).

1. **Percussion**: a plane all of whose streams are percussion streams. Its notes never count (section 4.4).
2. **Melody** (decided by the main conversation, decision 1): the plane holding the soprano stream with the lowest number, ties to the plane of higher mean register (spec 002 order); that stream is `melody_stream`; rule `VOCAL_SOPRANO`. Without a vocal soprano, the highest plane that is not percussion, rule `HIGHEST_PLANE` (refused in 004a). So a descant above the soprano (the flutes of 161.6, the violin of 172.6 and 70.11) is never the melody.
3. **Bass** (decision 5): the plane holding a vocal bass stream, rule `VOCAL_BASS`; else a plane holding a continuo stream, rule `CONTINUO`; else the lowest plane that is not percussion, rule `LOWEST_PLANE` (refused in 004a).
4. **Inner line**: a plane holding a vocal stream, rule `VOCAL_LINE` (Soprano 2, Alto and Tenor in BWV 27.6).
5. **Pedal** (decision 9): an instrumental plane whose sounding notes in the phrase all have one pitch class and together sound for at least `minimum_pedal_coverage` of the phrase span, rule `SINGLE_PITCH_CLASS`.
6. **Doubling** (decision 10): an instrumental plane whose attacks in the phrase reach `minimum_phrase_doubling_proportion` with the attacks of the kept streams of a melody, bass or inner line plane, measured by `coinciding_attack_proportion` of spec 002; `doubled_plane_number` is the plane with the highest proportion, ties to the lower plane number; rule `PHRASE_DOUBLING`. This is how horn 1 of BWV 250, which doubles the soprano in some phrases and leaves it in bar 7, is recognized phrase by phrase without being fused over the whole score (draft).
7. **Harmonic filler**: any other plane, rule `INSTRUMENTAL_PLANE`.

**Kept streams** (decision 6): never a percussion stream; in the melody plane its vocal streams (all its streams that are not percussion under `HIGHEST_PLANE`); in the bass plane all its streams that are not percussion, since a continuo doubling is the actual bass (spec 003, section 3.4); in an inner line its vocal streams; in the other roles none. So the cornett fused with the soprano in BWV 112.5 is a supporting stream of the melody plane, and its B in bar 6 beat 2, against the soprano's A, is judged as a supporting note (draft: "evaluar por separado las notas de la corneta allí donde diverge").

**Instrumental stretches** (decision 17), only for phrases of more than four planes: a maximal span of the phrase in which no note of the kept streams of the melody plane sounds (or none of the bass plane), that contains an attack of an instrumental stream, neither vocal nor percussion, and that covers at least `minimum_instrumental_stretch` whole tactus spans. Stretches of the melody plane and of the bass plane are joined and listed in order. That the attack must be an instrument's (decided by Claude on December 25, 2026, pending Nico's confirmation) follows a corpus fact the measurement of section 7 missed: in BWV 27.6 alto, tenor and bass sing three beats of bar 1 before the two sopranos enter, which with any attack would refuse a chorale whose choir sings throughout. *Rejected:* an attack of any plane that is not percussion.

```python
class PlaneRoleSettings(BaseModel):
    # Keys of normalized part names (lower case, no dots, first word only). Parts whose name
    # has one of these keys carry the chorale melody when sung (decision 1).
    soprano_names: frozenset[str] = frozenset({"soprano", "canto", "cantus"})
    # The same for the vocal bass, which gives the bass of the reduction first (decision 5).
    bass_names: frozenset[str] = frozenset({"bass", "bassus"})
    # The same for the other choir voices, kept as inner lines.
    inner_vocal_names: frozenset[str] = frozenset({"alto", "altus", "alt", "tenor", "tenore"})
    # The same for the continuo, which gives the bass when no vocal bass sings.
    continuo_names: frozenset[str] = frozenset({"continuo", "organo", "organ"})
    # The same for percussion, whose notes accent or reinforce but never make the harmony.
    percussion_names: frozenset[str] = frozenset({"timpani", "tympani", "timpano", "pauken"})
    # Ratio from 0 to 1. Share of the attacks of the sparser of an instrumental plane and a
    # kept plane that must coincide, sharing a pitch class, for the instrument to double that
    # plane in this phrase; the same as the fusion threshold of ADR 0005 (decision 10).
    minimum_phrase_doubling_proportion: Proportion = Fraction(9, 10)
    # Ratio from 0 to 1. Share of the phrase span that an instrumental plane holding one pitch
    # class must sound for to be a pedal, not a held note.
    minimum_pedal_coverage: Proportion = Fraction(1, 2)
    # Tactus spans. Shortest stretch in which the melody or the bass plane is silent while
    # another plane attacks for the phrase to need 004b; a shorter link between lines, such
    # as a breath of one beat, leaves the voice resting in the reduction.
    minimum_instrumental_stretch: PositiveCount = 2
```

The name sets come from the names measured in the 17 chorales (section 7, item 1). Every entry is a single word, since only the first word of a name is matched. "basso" is left out on purpose: it does not appear in the corpus, and as a first word it could name the singer or the continuo ("Basso continuo").

### 4.4 Which notes count for the harmonic reading (`analysis/`, 004a1)

The change is entirely inside `segment_harmony`; `analyze_harmony` and `segment_harmony` keep their signatures, since the roles arrive in the `TexturalAnalysis` they already receive.

**Four planes or fewer: nothing changes.** Under `REGISTER_ORDER` every stream is kept and no plane is percussion, so the notes, the windows, the plane notes and the readings are those of spec 003, by construction. The committed lines of the 333 chorales do not change (criterion 14).

**More than four planes.** Per phrase:

1. Sounding notes of all streams and their non chord tones, classified exactly as in spec 003 over all notes of the phrase, percussion included (decision 11). So a kept note gets the same classification it gets today. Amended by spec 005, section 3.3, (decided by Claude on December 27, 2026, pending Nico's confirmation): a supporting note that sounds the pitch class of a kept note at the instant a rule would take it out is a chord tone there when the kept note is one, so a doubling adds no pitch class of its own.
2. The notes split into **kept notes** (of kept streams), **percussion notes** (of percussion streams, in any plane) and **supporting notes** (all others).
3. Kept notes count as in spec 003.
4. **Percussion notes never count** (draft rule 5; decision 8): they are not chord tones, open no window and are no reading instant. Each window records the percussion notes attacked in it, as `PercussionNote(note, reinforces)`, where `reinforces` says whether its pitch class is among the window's chord tones; one that does not reinforce is an **accent**. The draft case: the timpani D of BWV 91.6 bar 8 beat 1, over A, C and E, is an accent, and the reading is A minor.
5. **Supporting notes** that spec 003 left as chord tones (not passing, neighbor, anticipation or suspension) are judged by the **supporting note rule** (decided by the main conversation, refined by Claude, decision 2), **tactus by tactus** (decided by Claude on December 25, 2026, pending Nico's confirmation): each note is judged in every tactus span where it sounds, on its part inside that span. The part counts when at least one of these holds:
   1. **Duration** (project): inside the span, its pitch class sounds for at least `minimum_supporting_chord_tone_duration` times the tactus of the bar, adding up the time its voice sounds that pitch (ties and repetitions) and the time any kept stream sounds that pitch class as a chord tone, an instant sounded by both counting once (decided by Nico on December 25, 2026). A kept note adds only the time it sounds as a chord tone: a passing tone, neighbor or anticipation adds none (decided by Nico on December 26, 2026), and a suspension adds only the time before its tactus onset, its resolution counting once it sounds (decided by Claude on December 26, 2026, pending Nico's confirmation, as the narrower reading: BWV 252 bar 9 beat 3 would otherwise change too). The case that decided it is BWV 252 bar 4 beat 1: horn 2 holds G4 from the start of the beat to its half, tied from bar 3 beat 4, and the alto takes G4 from the half, so G sounds through the whole beat and colors the chord, `Am7/C`.
   2. **Doubling** (draft rule 3: "los doblajes cuentan como refuerzo"): where its part in the span starts, a kept chord tone of the same pitch class sounds (a suspension counting as its resolution from its tactus onset, as in spec 003).
   3. **Chord seventh** (theory: the seventh of a seventh chord resolves down by step in common practice voice leading; draft, "la duración, la preparación y la resolución de una nota breve ayudan a decidir"): the kept chord tones sounding where its part in the span starts, with this pitch added, are identified as a seventh chord (`identify_pitches`, the vocabulary of ADR 0007 reading 8) whose seventh has this note's pitch name, and its notated voice resolves it: the next adjacent note of that voice, or the first note of that voice that starts at or after the next tactus onset, lies a melodic step below. The second form admits an ornamented resolution, as at BWV 70.11 bar 2 beat 2, where the violin goes F5, G5, then E5 on the next beat (decided by Claude on December 8, 2026 after the measurement of section 7, item 5, confirmed by Nico on December 24, 2026, to judge in practice; with the next note only, the F5 the draft wants kept would be dropped).

   Judging by tactus (decided by Claude on December 25, 2026, pending Nico's confirmation) rests on a corpus fact that the rule first approved did not meet: horn 2 of BWV 91.6 repeats D4 in eight separate eighths through bar 5, so each attack is short although the beat is full of D, the root of `D7/A`. *Rejected:* judging each tied note once at its onset, which reads `F#dim/A` at BWV 91.6 bar 5 beat 1.

   A note of a pedal plane counts only by clause 2: a pedal is held through harmonies it does not belong to, so neither its length nor a seventh makes it a chord tone. A part that does not count becomes a `NonChordTone` of the new kind `SUPPORTING_ORNAMENT`, from `from_onset` to `until` (no resolution), recorded in its window and treated like a passing tone over that stretch: it is no chord tone there. The sounding note stays whole, and the stretch is explicit, so the ornament can be audited against the source (decided by Claude on December 25, 2026, pending Nico's confirmation). Where a note starts or stops counting inside its duration, that instant is a reading instant, as the onset of a suspension is.
6. Windows, chord tones and their walk as in spec 003, over kept notes and counting supporting notes. The last window ends at the latest end of a counting note, so a timpani roll after the fermata stays outside.

```python
class NonChordToneKind(StrEnum):
    ...  # the four kinds of spec 003
    SUPPORTING_ORNAMENT = "supporting_ornament"


class NonChordTone(BaseModel):
    ...  # spec 003 fields
    until: Fraction | None = None  # only for SUPPORTING_ORNAMENT: where the stretch ends


class PercussionNote(BaseModel):
    note: SoundingNote
    reinforces: bool  # its pitch class is among the window's chord tones; else an accent


class HarmonicWindow(BaseModel):
    ...  # spec 003 fields
    percussion_notes: tuple[PercussionNote, ...] = ()  # attacked in the window, by onset


def classify_supporting_notes(
    score: Score,
    kept: tuple[SoundingNote, ...],
    supporting: SupportingNotes,  # moving notes, and pedal notes that count only by doubling
    tones: tuple[NonChordTone, ...],  # spec 003's classification of all notes of the phrase
    settings: NonChordToneSettings,
) -> tuple[NonChordTone, ...]: ...  # the supporting ornaments


def identify_pitches(pitches: tuple[SpelledPitch, ...]) -> ChordIdentity | UnidentifiedSonority: ...
```

`identify_chord(window)` becomes `identify_pitches(window.chord_tones)`, with the same results. The new setting:

```python
class NonChordToneSettings(BaseModel):
    ...  # spec 003 fields
    # Ratio of the tactus, greater than 0 and at most 1. Shortest time a supporting stream
    # (an instrument that carries neither the melody, nor the bass, nor a vocal line) must
    # sound a pitch inside one tactus for it to count in the harmony on its own; a shorter
    # one counts only when it doubles a pitch class of the kept streams or acts as a chord
    # seventh resolving down by step. 1 is a quarter in 4/4 (decision 2).
    minimum_supporting_chord_tone_duration: Proportion = Fraction(1)
```

How the draft's cases fall under the rule. The rows of 70.11, 136.6, 161.6 and 252 were measured on December 8, 2026 (section 7, item 5); the others are expected and are confirmed by criterion 12:

| Place | Supporting note | Expected clause | Expected reading |
|---|---|---|---|
| BWV 251, bar 1, beat 2 | Cornetto 2 C5 over D major, then B4 | duration, or seventh | `D7`, as today |
| BWV 172.6, bar 6, beat 2 | Violin B flat over C, E, G | duration, or seventh | `C7`, as today |
| BWV 19.7, bar 11, beat 1 | Horn 2 C5, held | duration | `C7/E`, as today |
| BWV 91.6, bar 5, beat 1 | Horn 2 D4, repeated eighths (measured) | duration within the tactus | `D7/A`, as today |
| BWV 190.7, bar 6, beat 1 | Oboe 3 F sharp | duration | `Bm`, as today |
| BWV 29.8, bar 6, beat 3 | Trumpet 3 A4 (and the timpani A2, percussion) | duration | `A7/G`, today `A7` |
| BWV 70.11, bar 2, beat 2 | Violin 1 F5, an eighth, then G5, then E5 on beat 3 (measured) | seventh, ornamented resolution | `G7`, as today |
| BWV 136.6, bar 1, beat 4 | Violin B5, a sixteenth, then A#5 (measured); kept voices E5, G4, C#4, G3 | seventh, next note a step below | `C#m7b5/G`, as today |
| BWV 161.6, bar 2, beat 1 | Recorders C5, a sixteenth, figure C5, E5, D5, C5, then B4 on beat 2 (measured) | seventh, ornamented resolution | `Dm7/F`, as today |
| BWV 252, bar 4, beat 1 | Horn 2 G4, tied from bar 3 beat 4, half a tactus left, then D4, and D4 on beat 2 (measured); the alto takes G4 for the second half | duration, with the alto (decided by Nico on December 25, 2026) | `Am7/C`, as today |

The last two are the cases the draft names to test the threshold (decision to refine 1); the reduction makes their outcome visible and Nico judges it in review (criterion 31).

### 4.5 Plane notes (004a1)

Spec 003 takes the lowest pitch of the voices of the last plane and the highest of the others. With roles: the lowest pitch for the plane with role bass and the highest for the others, except that the **melody plane takes the chord tone of its melody stream** when that stream has one in the window, and otherwise its highest (decision 7). Under `REGISTER_ORDER` the bass plane is the last plane and there is no melody stream, so this is spec 003. Percussion planes have no plane notes. In BWV 112.5 bar 6 beat 2 the plane note of the melody plane is the soprano's A4, not the cornett's B (decided by Claude on December 25, 2026, pending Nico's confirmation; the A4 is a chord tone by spec 005, section 3.3, step 4, amended here by Claude on December 29, 2026, pending Nico's confirmation).

### 4.6 Voicing by roles (`voicing/roles.py`, 004a2)

```python
class VoiceName(StrEnum):
    SOPRANO = "soprano"
    ALTO = "alto"
    TENOR = "tenor"
    BASS = "bass"


class VoiceSource(BaseModel):
    voice: VoiceName
    stream: StreamReference  # the notated voice of the source it comes from
    source_pitch: SpelledPitch  # as written in the source
    octave_shift: int  # 0, or the octaves it was moved, negative downwards


class VoicedChord(BaseModel):
    ...  # spec 003 fields, unchanged
    sources: tuple[VoiceSource, ...] = ()  # one per sounding voice, soprano first
    source_lowest: SpelledPitch | None = None  # section 4.7
    omitted: tuple[PitchName, ...] = ()  # pitch names of the window that no voice sings


class ChordMember(StrEnum):
    ROOT = "root"
    THIRD = "third"
    FIFTH = "fifth"
    SEVENTH = "seventh"


class ChordIdentity(BaseModel):
    ...

    def member(self, name: PitchName) -> ChordMember | None: ...  # by letters above the root


class PhraseRefusal(BaseModel):
    phrase_number: int
    plane_count: int
    reason: VoicingRefusal
    stretch: TimeSpan | None  # the first instrumental stretch, for that reason only


def refused_phrases(texture: TexturalAnalysis) -> tuple[PhraseRefusal, ...]: ...


def voice_reduction(
    analysis: HarmonicAnalysis, texture: TexturalAnalysis, level: GranularityLevel
) -> Reduction: ...
```

`VoicedChord` validators: at most one source per voice and only for sounding voices; each voice's pitch equals its source's pitch moved by `octave_shift` octaves (same step and alter), so a source F5 voiced as F4 has shift minus 1 (criterion 20). The new fields have defaults, so `voice_from_planes` and every existing construction are unchanged.

`voice_reduction` raises `UnsupportedTextureError` with the reason of the first refused phrase (section 4.9); otherwise it walks the phrases in order, with the events of `level` of each, and voices each event from its first window and the fermata of its last, as spec 003 does:

* **A phrase of four planes**: the pitches, spans and fermatas of `voice_from_planes`, with the plane notes' streams as sources and no transfer, plus `source_lowest` and `omitted`.
* **A phrase of more than four planes**, by these steps (project; draft rules 2 to 4; decisions 12 to 15):

1. **Soprano** is the plane note of the melody plane; **bass** the plane note of the bass plane. A missing plane note leaves the voice resting.
2. **Candidates** for alto and tenor: the plane notes of the planes with role inner line, harmonic filler or doubling. Pedal and percussion planes give none.
3. **Placement**: a candidate of an inner line keeps its pitch, even below the bass, so a vocal crossing stays as spec 003 keeps it (decision 13). Any other candidate keeps its pitch when it lies from the bass up to the soprano, and otherwise is moved by the fewest octaves that bring it there (**octave transfer**, draft rule 4); a candidate with no octave there is dropped. A resting outer voice sets no bound.
4. **Choice**: among all pairs of distinct candidates (a single candidate or none when fewer exist), take the pair with the greatest key, compared in order:
   1. **coverage** of the chord members present in the window, in the order root, third, seventh, fifth: for each, whether soprano, bass or the pair sings its pitch name (draft, the BWV 251 case: keep melody, bass, third and seventh, and omit the fifth first). An unidentified sonority has no members, so this step ties;
   2. the number of candidates from inner lines (draft rule 4: prefer original lines that already represent the harmony);
   3. the number of voices whose stream is the stream of the same voice in the previous voiced chord, across phrase boundaries too (section 4.8);
   4. fewer octave transfers;
   5. the lower plane numbers, compared in order (a deterministic last tie).
5. **Alto** is the higher of the two placed pitches and **tenor** the lower; equal pitches go by lower plane number to the alto (decision 14).
**Tensions** (spec 005, section 3.7, written here when 004a2 started). Each voice shows the tensions of its source stream (`VoiceSource.stream`) inside the chord span, with dissonance and resolution moved by the voice's `octave_shift`, so a transferred tension keeps its step. Coverage reads the window's chord tones, which hold the resolution. Since supporting streams have no tensions, only vocal and bass plane streams can show one. `expected_voicings.txt` appends ` (DISSONANCE to RESOLUTION at POSITION)` to a voice for each.

**Points the steps above left open** (all decided by Claude on December 29, 2026, pending Nico's confirmation):

* The members of step 4 are those of the event's reading, looked for among the pitch names of its first window. A note sung by no voice of an unidentified sonority is omitted but never marked incomplete.
* A single candidate is the alto, unless its stream sang the tenor in the previous chord.
* "Fewer octave transfers" counts the voices moved, not the octaves they are moved by.
* A resting bass records no `source_lowest`.
* The reduced score takes its key signatures from the part of the first voiced bass.
* `voicing/planes.py` voices nothing new but now exposes `voiced_tensions`, so that both voicings read tensions in one place.

6. `omitted` lists the pitch names of the window's chord tones that no voice sings. An omission is **admissible** when only the fifth is missing and **incomplete** when the root, the third or the seventh is (draft, decision to refine 3). Both are visible in the evaluation file.

Worked example, the draft's BWV 251 bar 1 beat 2: soprano D5 and bass D3; candidates the vocal alto F#4, the vocal tenor A3 and Cornetto 2 C5 (in range, no transfer). The pair {C5, F#4} covers root, third and seventh; {F#4, A3} lacks the seventh. So the voices are D5, C5, F#4, D3, the fifth omitted, as the draft writes them. BWV 70.11 bar 2 beat 2: Violin 1 F5 above the soprano B4 is moved to F4 and keeps the seventh in an inner voice.

### 4.7 Bass line and lowest note (extends spec 003, open question 3)

Spec 003 decided (open question 3, ADR 0007 reading 12) that the bass voice keeps the bass plane while the chord's inversion follows the lowest note. That stays, with two extensions, and nothing else is duplicated:

* The bass voice is the plane with role **bass** (plane 4 under `REGISTER_ORDER`), chosen per phrase by section 4.3.
* The reading's inversion follows the lowest **counting** chord tone (section 4.4), so percussion and supporting ornaments never set it: BWV 29.8 bar 6 beat 3 becomes `A7/G`.
* When the lowest chord tone of the event's first window has another pitch class than the voiced bass, the voiced chord records it as `source_lowest` (draft rule 2). The chord symbol and the Roman numeral follow the reading, which describes the source sonority; the voiced bass shows the line. Draft cases: BWV 250 bar 7 beat 4 (tenor G3 below the bass B3), BWV 136.6 bar 9 beat 2 (tenor below the vocal bass), BWV 190.7 bar 1 beat 2 (tenor and viola below bass and continuo). Rendering this on the score is left for later (decision 16).

### 4.8 Continuity when the plane count changes

The plane numbers of two phrases are unrelated, so continuity is by **stream**: the third comparison of step 4 of section 4.6 prefers, for each inner voice, the stream that sang it in the previous voiced chord, also when that chord was in the previous phrase and was voiced from four planes. In BWV 29.8 (8, then 4, then 8 planes, draft) the inner voices return to the same vocal streams when the brass come back, unless an instrument then holds a decisive member the choir lacks, which coverage puts first. Within a phrase of four planes the voicing is spec 003, so nothing there can break its lines.

### 4.9 Refusals

```python
class VoicingRefusal(StrEnum):  # core/errors.py
    PLANE_COUNT = "plane_count"  # fewer than four planes
    INSTRUMENTAL_STRETCH = "instrumental_stretch"
    NO_VOCAL_MELODY = "no_vocal_melody"
    NO_VOCAL_OR_CONTINUO_BASS = "no_vocal_or_continuo_bass"
```

`UnsupportedTextureError` gains a keyword argument `reason: VoicingRefusal = VoicingRefusal.PLANE_COUNT`; its other arguments are unchanged. `refused_phrases` lists, in order, each phrase with fewer than four planes, and each phrase of more than four planes with an instrumental stretch, a melody by `HIGHEST_PLANE` or a bass by `LOWEST_PLANE`, with that reason. These are exactly the phrases 004b must handle. The `reduce` command words the refusal with bars, as spec 003 does: `aretz-texture reduce: phrase 2 (bars 3 to 6) has an instrumental stretch in bars 3 to 3, where the choir is silent; voicing it needs a later spec.`

### 4.10 Evaluation files

* **`tests/eval/expected_reductions.txt`** (regenerated in 004a1 and 004a2). Phrase lines change only for phrases of more than four planes (in all 17 chorales, 004b included, since the reading is computed for every chorale). In 004a2 the `not voiced` line follows `refused_phrases`: the 13 chorales of 004a lose it; a refused chorale keeps one line naming its first refused phrase and reason, `identifier: not voiced: phrase N has P planes` (unchanged form, for fewer than four planes), `... phrase N has an instrumental stretch, bars A to B`, `... phrase N has no vocal soprano`, `... phrase N has no vocal or continuo bass`.
* **`tests/eval/expected_plane_roles.txt`** (new, 004a1, `eval/plane_roles.py`). One line per phrase of more than four planes in the 350 chorales: `identifier: phrase N, bars A to B: ROLE STREAMS by RULE | ...`, planes in register order, supporting streams of a kept plane marked `(supporting)`, and the instrumental stretches at the end. Illustrative, not real output: `bach/bwv27.6: phrase 1, bars 1 to 5: melody Soprano 1 (part 1, voice 1) by vocal soprano | inner line Soprano 2 (part 2, voice 1) by vocal line | ... | bass Bass (part 5, voice 1) by vocal bass`.
* **`tests/eval/expected_voicings.txt`** (new, 004a2, `eval/voicings.py`). One line per level 2 event of each voiced phrase of more than four planes: `identifier: phrase N, POSITION SYMBOL: S PITCH STREAM | A PITCH STREAM [from SOURCE_PITCH] | T ... | B ... [| source lowest PITCH] [| omits NAMES [(incomplete)]]`, with `rest` for a resting voice. Illustrative, not real output: `bach/bwv251: phrase 1, 1.2 D7: S D5 Soprano (part 1, voice 1) | A C5 Cornetto 2 (part 3, voice 1) | T F#4 Alto (part 4, voice 1) | B D3 Bass (part 6, voice 1) | omits A`.

Each file has a slow test comparing it and a `python -m` entry to regenerate it; the PR that changes one explains why, as in spec 003.

### 4.11 Command (004a2)

`reduce` replaces `voice_from_planes` by `voice_reduction(analysis, texture, level)`; the rest of the flow of spec 003 section 3.9 is unchanged. `reduce bwv27.6` now writes a file; spec 003 criterion 22's case of a refused chorale moves to one of the 004b chorales.

### 4.12 Data flow

`read_score`; `analyze_texture` gives planes and, per phrase, `PhraseRoles`; `analyze_harmony` segments each phrase counting notes by role (section 4.4), identifies, keys and merges as in spec 003; `cut(level)`; `voice_reduction` refuses or voices by roles; then `reduction_score`, `chord_name_marks`, `piano_layout` and `write_piano_score` as in spec 003.

## 5. Acceptance criteria

A criterion marked (7.N) takes its corpus value from item N of section 7; if the measurement contradicts the value written here, this spec is amended before the slice starts.

### 004a1: plane roles and the harmonic reading

1. The models of section 4.2 and `PercussionNote` are immutable, and the validators of section 4.2 reject a missing or repeated assignment, two melodies, a kept stream outside its plane, a doubled plane number on a role other than doubling, and a melody stream outside the melody plane.
2. `register_roles` gives melody, inner lines and bass in register order with every stream kept; every phrase of at most four planes in the 350 chorales has these roles (slow).
3. Name normalization: "Soprano 1", "Soprano I", "soprano." and "SOPRANO" are soprano with numbers 1, 1, none and none; "Violino II" is `violino` with number 2; "Timpani" is percussion (synthetic).
4. Synthetic six plane phrase with Soprano 1, Soprano 2, Alto, Tenor, Bass and a Violin above the soprano: melody is Soprano 1 (not the higher violin), Soprano 2, Alto and Tenor are inner lines, the violin a harmonic filler; with the vocal names removed, melody and bass fall back to `HIGHEST_PLANE` and `LOWEST_PLANE`.
5. Synthetic: a part named Timpani is percussion whatever its register; a Timpani part fused with the vocal bass (attacks coinciding on nine of ten, one divergent note lower than the bass) is not a kept stream of the bass plane, and its divergent note is never a chord tone, the lowest note of a reading or the voiced bass; an instrumental plane holding one pitch class over the whole phrase is a pedal, over a third of it a harmonic filler; an instrumental plane coinciding with the soprano in 9 of 10 attacks is a doubling of the melody plane, in 8 of 10 a harmonic filler.
6. Corpus roles (7.1, 7.3): in every phrase of more than four planes, BWV 27.6 has its melody in the plane of Soprano 1 and Soprano 2 as an inner line; BWV 161.6, 172.6 and 70.11 have their melody in the vocal soprano's plane, not in the flute or violin plane above it; in BWV 112.5, 251 and 252 the melody stream is the Soprano and its fused cornett or horn is a supporting stream; the timpani of BWV 29.8, 91.6, 19.7 and 190.7 are percussion in every phrase where they sound.
7. Instrumental stretches (synthetic): with the melody silent for two tactus spans while a violin attacks, one stretch over those spans; for one tactus span, none; with the melody sounding and only the bass silent for two spans, one stretch.
8. Membership (7.2): `refused_phrases` refuses no phrase of the 004a chorales and at least one phrase of each 004b chorale, with the reasons listed in section 7, item 2.
9. Percussion (synthetic): a timpani note never adds a chord tone, opens a window or is a reading instant; it is recorded in the window where it is attacked, as reinforcing when its pitch class is a chord tone and as an accent otherwise.
10. Supporting note rule (synthetic, 4/4, kept G3, B3, D4, G4 in a phrase of five planes): a violin quarter F5 counts (duration); a violin eighth F5 followed by E5 counts (seventh); followed by G5 it is a `SUPPORTING_ORNAMENT` and the window reads G; a flute sixteenth D6 counts (doubling); a horn half note A4 counts (duration); a violin eighth F5 that then leaps counts with `minimum_supporting_chord_tone_duration` at 1/2 and is an ornament at 1; the setting is refused above 1, since a pitch cannot sound longer than a tactus inside it (decided by Claude on December 25, 2026, pending Nico's confirmation). A pedal note foreign to the kept chord tones never counts.
11. Plane notes: in a phrase of more than four planes, the bass plane takes its lowest voice even when a percussion plane lies lower; the melody plane takes its melody stream's chord tone where an instrument of the same plane is higher (synthetic, and BWV 112.5 bar 6 beat 2, the soprano's A4, in the reading `Bm7b5/D`, since it falls as the bass moves: spec 005, section 3.3, step 4) (decided by Claude on December 25, 2026, pending Nico's confirmation).
12. Corpus readings that must stay (7.5): `D7` at BWV 251 bar 1 beat 2; `C7` at 172.6 bar 6 beat 2; `C7/E` at 19.7 bar 11 beat 1; `D7/A` at 91.6 bar 5 beat 1; `Bm` at 190.7 bar 6 beat 1; `C#m7b5/G` at 136.6 bar 1 beat 4; `G7` at 70.11 bar 2 beat 2 (ornamented resolution, section 4.4); `Dm7/F` at 161.6 bar 2 beat 1.
13. Corpus readings that change (7.5): BWV 29.8 bar 6 beat 3 reads `A7/G` (`V42`); BWV 91.6 bar 8 beat 1 reads an A minor triad, with the timpani D recorded as an accent in that window; BWV 252 bar 4 beat 1 reads `Am7/C` (`ii65`), as on main: horn 2 sounds G4 for the first half of the beat, tied from bar 3 beat 4, and the alto takes G4 for the second, so the horn's G counts and is no supporting ornament (decided by Nico on December 25, 2026).
14. **No change at four planes:** the lines of `tests/eval/expected_reductions.txt` for the 333 chorales, and for every phrase of four planes in the other 17, are unchanged; every changed line belongs to a phrase of more than four planes, and the PR states how many changed (slow).
15. `tests/eval/expected_plane_roles.txt` equals `corpus_plane_role_lines` (slow); `tests/eval/expected_textural_configurations.txt` changes only in the lines of BWV 248.9 1, 248.23 2 and 248.42 4 (issue #22, criterion 16).
16. Issue #22 rule (section 9, adopted): two voices with 1 of 4 the attacks of the other, all coinciding, do not fuse at ratio 1/2 and do fuse at 1/4 (synthetic); BWV 8.6, 248.59 6 and 190.7 keep the fusions of spec 002 criteria 17 and 18; the changed lines of the committed textural file are listed in the PR.

### 004a2: voicing by roles

17. The fields added to `VoicedChord` default to empty, and its validator rejects a source whose pitch is not the voice's pitch moved by whole octaves; every existing test of `voice_from_planes` passes unchanged.
18. For any phrase of four planes, `voice_reduction` gives the pitches, spans and fermatas of `voice_from_planes`, with the plane notes' streams as sources (hypothesis and the 333 chorales, slow).
19. Inner voices (synthetic, the BWV 251 shape): soprano D5, bass D3, vocal alto F#4, vocal tenor A3, Cornetto C5: the voices are D5, C5, F#4, D3 and `omitted` is A. With the cornett on A4 instead, the vocal pair F#4, A3 wins (equal coverage, more inner lines).
20. Octave transfer (synthetic): a violin F5 above a soprano B4 becomes F4 with shift minus 1; a candidate with no octave between bass and soprano is dropped; an inner line below the bass keeps its pitch.
21. **BWV 27.6** (7.6): at level 1, the voiced chord sounding at bar 2 beat 2 has B flat in the alto, from Soprano 2.
22. **BWV 251** (7.6): the level 2 chord at bar 1 beat 2 is D5, C5, F#4, D3, the alto from Cornetto 2, omitting only A.
23. **BWV 70.11** (7.6): the level 2 chord at bar 2 beat 2 has B4 in the soprano and F4 in an inner voice from Violin 1, transferred from F5 (if criterion 12 kept `G7`).
24. **BWV 29.8, 19.7, 136.6** (7.6): at 29.8 bar 6 beat 3 an inner voice sings A4 from Trumpet 3 and the bass G3; at 19.7 bar 11 beat 1 an inner voice sings C from Horn 2; at 136.6 bar 1 beat 4 an inner voice sings B from the violin, transferred from B5. No voice of any chorale comes from a percussion plane.
25. **Bass line and lowest note** (7.6): at BWV 250 bar 7 beat 4, BWV 136.6 bar 9 beat 2 and BWV 190.7 bar 1 beat 2 the bass voice is the bass plane's note and `source_lowest` is the lower tenor (or viola) pitch; the chord symbol follows the reading.
26. **Continuity** (synthetic, then BWV 29.8 (7.7)): across a boundary from eight planes to four and back, where coverage and inner lines tie, each inner voice keeps the stream of the previous chord.
27. Refusals: `voice_reduction` raises `UnsupportedTextureError` with the reason of the first refused phrase; `reduce` of a 004b chorale exits with 1, names the phrase, its bars and the stretch, and writes no file; `reduce bwv27.6 --output PATH` exits with 0 and writes PATH.
28. `tests/eval/expected_voicings.txt` equals `corpus_voicing_lines` (slow); the `not voiced` lines of `expected_reductions.txt` are exactly those of `refused_phrases`.
29. The PR reports, over the 13 chorales at level 2, how many voiced chords omit only the fifth and how many are incomplete (7.8).

### All pull requests

30. Every new function is deterministic, and permuting the parts of a score with distinct names changes neither roles, readings nor voicing (hypothesis).
31. **Manual, by Nico:** BWV 27.6, 251, 70.11, 29.8, 161.6 and 252 opened in Sibelius after 004a2 read as the draft intends, and the outcome of the supporting note rule at 161.6 bar 2 beat 1 and 252 bar 4 beat 1 is acceptable. Recorded as checked boxes in the 004a2 PR.
32. All commit checks pass and the full suite passes in CI, with the committed files of specs 001 and 002 unchanged (except criterion 16).

## 6. Test plan

### Concrete cases

* **BWV 27.6** (five vocal planes): roles (criterion 6); Soprano 2's B flat at bar 2 beat 2, level 1 (criterion 21).
* **BWV 251, 252, 112.5** (cornett or horn fused with the soprano): melody stream and supporting stream (criteria 6, 11); 251 bar 1 beat 2 (criterion 22); 252 bar 4 beat 1 as the test of the threshold (criteria 13, 31).
* **BWV 70.11, 172.6, 136.6, 161.6** (descant above the soprano): melody stays vocal (criterion 6); octave transfer at 70.11 bar 2 beat 2 and 136.6 bar 1 beat 4 (criteria 23, 24); 161.6 bar 2 beat 1 as the second threshold case.
* **BWV 29.8, 91.6, 19.7, 190.7** (brass and timpani): `A7/G` at 29.8 bar 6 beat 3 and A minor with an accent at 91.6 bar 8 beat 1 (criterion 13); decisive brass notes in inner voices (criterion 24); continuity in 29.8 (criterion 26).
* **BWV 250, 136.6, 190.7**: bass line and lowest note (criterion 25); horn 1 of 250 as a phrase doubling where the rule says so (7.3).
* **BWV 41.6, 248.9 1, 248.23 2, 248.42 4**: refused with their reasons (criteria 8, 27).
* **Synthetic scores** with `tests/core_builders.py`, which gains parts with names and instrument names: criteria 3 to 5, 7, 9 to 11, 16, 19, 20, 26.

### Hypothesis properties

New strategy: `named_ensembles()`, a five to eight plane score built from a four part chorale of `scores()` with vocal names, plus instrumental parts drawn from doublings of a vocal part at the octave, independent lines, a held note and a part named Timpani.

* **Four planes are untouched**: for any four part score, roles are `REGISTER_ORDER`, windows equal those computed with every stream kept, and `voice_reduction` equals `voice_from_planes` in pitches (criteria 2, 18).
* **Percussion never counts**: adding a Timpani part with any notes to a score of more than four planes never makes a timpani note a chord tone, a plane note or the lowest note of a reading, and never creates a window boundary. The property does not claim that readings are unchanged: percussion still takes part in the classification of non chord tones (section 4.4, step 1, decision 11), so a timpani note can change whether a kept note is a suspension, and with it the chord tones of a window. That indirect effect is accepted for 004a and is listed by the evaluation if it occurs in the corpus.
* **Doublings add no pitch class**: adding an instrument that doubles a vocal part at the octave above, in its rhythm, leaves the pitch classes of every window unchanged.
* **The setting is monotone**: raising `minimum_supporting_chord_tone_duration` never adds a counting note.
* **Voicing invariants** (voice leading, crossings): the soprano is the melody plane's note and the bass the bass plane's; the inner voices come from distinct planes that are neither melody, bass, pedal nor percussion; a transferred pitch keeps its pitch name and lies from the bass up to the soprano, so a transfer never crosses an outer voice; an inner line is never transferred.
* **Coverage is optimal**: no other admissible pair of candidates has a greater coverage (brute force over the candidates).
* **Transposition**: transposing a named ensemble with spelling transposes voiced pitches and keeps roles and sources.
* **Part order and determinism** (criterion 30).

## 7. To verify before implementation

Facts this spec relies on that need running code. Items 1, 2, 4 and 5, and part of 6, were measured by the main session on December 8, 2026 with a probe outside the package (music21 10.5.2, main at b3f27fe); their answers follow the list. The others are measured by the implementer.

1. **Names** (004a1): every `Part.name` and `Part.instrument_name` of the 17 chorales, normalized as in section 4.3; which are vocal, continuo and percussion; whether "Basso" appears and for what. The name sets of `PlaneRoleSettings` are fixed from this list.
2. **Membership** (004a1): for each of the 17 chorales and each phrase, the plane count, the melody and bass rules, and the instrumental stretches with the default of two tactus spans. Expected: no refusal in the 13 of 004a and at least one in each of the 4 of 004b. Check BWV 161.6 (choir rests between lines while the flutes play?) and BWV 190.7 first. Also: any phrase of fewer than four planes in the 13; any phrase of four planes in the 17 that holds a percussion stream.
3. **Roles** (004a1): the full role table of the 17 (the future `expected_plane_roles.txt`): how many pedals, which phrases make horn 1 of BWV 250 a doubling, and the plane of every instrument named in criterion 6.
4. **Issue #22** (004a1): the figures of the probe of November 24, 2026 (they are not in the repository), and which fused streams of the 350 chorales change with the attack count ratio at 1/2. Expected: none in the 333 and none in the 13.
5. **Supporting notes of the draft's cases** (004a1): for each row of the table of section 4.4, the duration of the note, its next note and the clause that applies, and the resulting reading. In particular: does Violin 1 fall from F5 to E5 after BWV 70.11 bar 2 beat 2; where the flute goes after its C at 161.6 bar 2 beat 1; where horn 2 goes after its G at 252 bar 4 beat 1. Also: is the timpani the only source of D at 91.6 bar 8 beat 1, so that the reading becomes A minor.
6. **Pitches of the voiced cases** (004a2): at each place of criteria 11 and 21 to 25, the pitch of every plane note, to confirm that, for example, Soprano 2's B flat is above the other inner candidate at BWV 27.6 bar 2 beat 2 (and which window sounds there at level 1), that the soprano at 136.6 bar 1 beat 4 is at or above B4, and which tenor (or viola) pitch is lowest at the three places of criterion 25.
7. **Continuity in BWV 29.8** (004a2): the phrase boundaries where the plane count changes, and the streams of the inner voices on each side.
8. **Size of the change** (both slices): the number of changed phrase lines in `expected_reductions.txt`; the windows and unidentified windows in the phrases of more than four planes, before and after; the supporting ornaments and percussion notes counted; the voiced chords of the 13 with only the fifth omitted and the incomplete ones; the time of the full evaluation against today's.

### Measured on December 8, 2026

* **Item 1, names.** `instrument_name` is a generic `Instrument N` in all 17 chorales except BWV 27.6, where it is absent, so it carries no evidence; only `Part.name` does. "Basso" does not appear. Names seen: Soprano, Soprano 1, Soprano 2, Alto, Tenor, Bass; Trumpet 1 to 3, `Trumpet 1,2` (one part, BWV 248.9 1), Horn 1 to 3, Cornet 1 and 2, Timpani, Recorders, Flutes, Oboe, Oboe 1 to 3, `Oboe d'amore`, `Oboe da caccia`, Violin, Violin 1 and 2, Viola, Continuo, Organ. BWV 41.6 combines names in one part: `Soprano Oboe 1 Violin1`, `Alto Oboe 2 Viloin 2`, `Tenor Viola`, `Bass Continuo`. **Decision** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): a name belongs to a set when its first word, normalized, is in the set, so `Soprano Oboe 1 Violin1` is a soprano and `Bass Continuo` a vocal bass; `instrument_name` is not read. *Rejected:* whole name matching, which would leave BWV 41.6 without soprano or bass.
* **Item 2, membership.** With an instrumental stretch of two tactus spans, the 13 chorales of 004a have no phrase with a stretch, and every phrase of more than four planes has a vocal soprano and a vocal bass. BWV 161.6 (one phrase of five planes) has its longest stretch at one tactus span, so it stays in 004a; BWV 190.7 has none. The four of 004b have stretches: BWV 41.6 phrase 3 (4 spans; phrases 5 and 14 are four plane instrumental phrases of trumpets and timpani), BWV 248.9 1 phrases 2 to 4 (6 spans), BWV 248.23 2 (7), BWV 248.42 4 (12). No phrase of the 13 has fewer than four planes. BWV 29.8 phrases 3 to 8 have four planes, with the timpani in phrases 1, 2, 9 and 10 only.
* **Item 4, issue #22.** With the sparser voice required to have at least half the attacks of the denser one, fusion changes in exactly three chorales of the 350, all in 004b: BWV 248.9 1 (Bass and Continuo no longer fuse), BWV 248.23 2 (Oboe da caccia voice 2, Bass and Organ) and BWV 248.42 4 (Oboe 1, Oboe 2, Violin 1 and Soprano). No fused stream of the 333 or of the 13 changes. The figures of November 24 were not recomputed beyond this.
* **Item 5, supporting notes:** the table of section 4.4. The timpani D3 is the only D at BWV 91.6 bar 8 beat 1 (Horn 1 C5, Horn 2 A4, Soprano C5, Alto A4, Tenor E4, Bass A2), so without it the window reads A minor.
* **Item 6, partly.** BWV 27.6 bar 2 beat 2: Soprano 1 F5 (held), Soprano 2 B flat 4, Alto F4, Tenor D4, Bass D3, so B flat is the higher inner candidate. BWV 136.6 bar 1 beat 4: the soprano sings E5, above B4, so the violin's B5 moved to B4 fits below it.

## 8. Decisions taken in this spec

Musical readings go to ADR 0009; each decision below names its alternative.

1. **Melody reference** (decided by the main conversation on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): no external melody database. The melody plane is the plane holding the part named or tagged as soprano (Soprano 1 when there are two), so an instrument above it is not the melody; without a vocal soprano, the highest plane by mean pitch (spec 002 order), which 004a refuses. *Rejected:* a database of reference melodies, a new dependency with no source in the corpus.
2. **Short instrumental notes** (decided by the main conversation on December 8, 2026 as one typed setting; refined by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): a supporting note counts when it lasts at least one tactus, doubles a pitch class of the kept streams, or is a chord seventh that resolves down by step; otherwise it is ornamental for its window. The refinement adds the third clause, which the main conversation's rule lacked: without it the eighth note F5 of BWV 70.11 bar 2 beat 2, which the draft wants kept as the seventh, would be dropped. It remains one setting (the duration); the other two clauses are theory, not thresholds. *Rejected:* duration alone (loses 70.11); also keeping every note (today's behavior, which lets flute figuration make the unidentified sonorities of 161.6).
3. **Plane roles after planes, names as evidence** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): roles live in the textural analysis (architecture section 3, step 3 puts melody, actual bass, harmonic filler and doublings there) and read part and instrument names only to tell voices from instruments, find the percussion and find the soprano; names never form or split planes (ADR 0004). *Rejected:* deciding roles in `voicing/` (it would need the score) or from register alone (a descant above the soprano would become the melody).
4. **Four planes keep spec 003** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): phrases of at most four planes take roles by register, so no reading of the 333 chorales can change. *Rejected:* one uniform rule by names for all phrases, which could change a four part chorale with unusual part names.
5. **Bass plane** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): the vocal bass first, then the continuo, and 004a refuses a phrase with neither. In the 004a chorales the continuo, where encoded, is fused with the bass (spec 002, BWV 190.7), so the order matters only in 004b (BWV 248.9 1 bar 11 beat 2, draft). *Rejected:* the continuo first, the harmonic foundation in Bach; reasonable, but it decides a 004b case in 004a.
6. **Kept streams** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): only vocal streams and the whole bass plane count in full; an instrument fused with a vocal line (the cornett with the soprano of BWV 112.5) is judged as supporting. *Rejected:* keeping whole planes, which would let the cornett's B replace the soprano's A at 112.5 bar 6 beat 2.
7. **Plane note of the melody plane** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): the melody stream's chord tone, else the highest. *Rejected:* the highest, as in spec 003, which takes an ornamenting instrument over the tune.
8. **Percussion never counts** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): timpani notes are recorded per window as reinforcing or accent but never make a chord tone, a window or the bass. *Rejected:* counting them when they double a chord tone, harmless for the pitch classes but able to set the inversion (the A2 of BWV 29.8 bar 2 beat 3 under F#3). Timpani as low support where the choir is silent (41.6) is 004b.
9. **Pedal** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): one pitch class for at least half the phrase; its notes count only where they double a kept pitch class. *Rejected:* no pedal role in 004a; the role is cheap and keeps a held horn from adding a foreign pitch class to every chord.
10. **Doubling per phrase at 9/10** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice), the fusion threshold of ADR 0005 applied inside the phrase, without fusing. A doubling counts like a harmonic filler; the role is for traceability and for 004c. *Rejected:* fusing per phrase, which ADR 0005 already rejected.
11. **Classification and key unchanged** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): non chord tones are classified over all notes, percussion included, and the key of a phrase sums all notes, as in spec 003, so kept notes keep today's classification and keys do not move. *Rejected:* excluding percussion from both, a second change whose effect would mix with the first.
12. **Inner voice priority** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): coverage of root, third, seventh, fifth in that order, then inner lines, then continuity, then fewer transfers, then plane order. The order of members follows the draft's BWV 251 case. *Rejected:* the third before the root (the root is nearly always in the bass, so this changes little and departs from common practice).
13. **Octave transfer only for instruments** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): vocal inner lines keep their pitch and their crossings, as spec 003 keeps them. *Rejected:* moving every inner pitch between the outer voices, which would hide the crossings the draft wants recorded.
14. **Alto is the higher inner pitch** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice). *Rejected:* by plane order, which would put a transferred note above or below by accident of register.
15. **Continuity by stream** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice), across phrase boundaries. *Rejected:* by plane number, which means nothing across phrases with different counts.
16. **The bass difference is recorded, not rendered** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice; draft decision to refine 4): `source_lowest` in the model and the evaluation file only. *Rejected:* a text mark on the score now, before Nico has seen how often it happens (section 7, item 8).
17. **Instrumental stretch of two tactus spans** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): long enough to pass a breath of one beat between lines, shorter than the bar long interludes the draft names. *Rejected:* one tactus, which would send to 004b a chorale whose choir only breathes.
18. **Unidentified sonorities** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): voiced by the rule of section 4.6 with no coverage step, so inner lines and continuity decide. *Rejected:* refusing them, which spec 003 already rejected.
19. **Long supporting notes may make a sonority unidentified** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): a note of a tactus or more counts even when its pitch class is foreign, consistent with spec 003, where unidentified sonorities are readings. Section 7, item 8 counts them. *Rejected:* dropping a supporting note that turns an identified reading unidentified, which hides what Bach wrote.
20. **Two pull requests** (decided by Claude on December 8, 2026, confirmed by Nico on December 24, 2026, to judge in practice): reading first, voicing second, so that the role table and the reading changes are reviewed before the voicing builds on them. *Rejected:* one pull request of about 2700 lines.

## 9. Open questions for Nico

None remain open. Question 1 below was decided on December 8, 2026 by its own recommendation, since the measurement of section 7, item 4 met its condition (decided by Claude, confirmed by Nico on December 24, 2026, to judge in practice, under Nico's instruction of that day to decide small blocking points and iterate). `minimum_attack_count_ratio = 1/2` enters `DoublingSettings` in 004a1, and criterion 16 applies.


1. **Issue #22: adopt the attack count condition for fusion now?** The rule: two notated voices fuse only when the sparser one has at least half the attacks of the denser one, besides the 9/10 coincidence of ADR 0005. It stops a sustained voice from fusing with a figuration and stops fusion from bridging through sparse voices (BWV 248.42 4, 248.23 2, 248.9 1, all in 004b). You deferred it until the reduction shows its effect. *Recommendation:* adopt it in 004a1 as `minimum_attack_count_ratio = 1/2` in `DoublingSettings`, provided section 7, item 4 shows that no fused stream of the 333 or of the 13 changes. It follows Fessel's strict coincidence of attacks for a doubling (2000, pp. 85 to 88), 004a's per phrase doubling role recovers partial doublings without fusing, and its effect on the three 004b chorales then shows in the committed role and reading files, which is the evidence you asked for, before 004b designs on top of it. If the measurement shows a change in a 004a chorale, defer it to 004b.

## 10. Size

| Slice | Source | Tests | Committed files | Total, about |
|---|---|---|---|---|
| 004a1 | core roles and harmony 200, settings 70, `plane_roles.py` 250, `supporting_notes.py` 140, segmentation 120, `chords.py` 20, `texture.py` 20, `eval/plane_roles.py` 80 | 550 | roles file (about one line per phrase of more than four planes), reductions file regenerated | 1450 plus files |
| 004a2 | core reduction and errors 150, `voicing/roles.py` 280, `eval/voicings.py` 100, `eval/reductions.py` 30, `cli.py` 40, architecture section 7 | 650 | voicings file (one line per level 2 chord of the phrases of more than four planes of the 13) | 1250 plus files |

Issue #22 adds about 80 lines to 004a1. If either slice passes 1500 lines in practice, the natural cut of 004a1 is roles and the role file first, then the counting of notes; of 004a2, the voicing with its tests first, then the command and the evaluation file.
