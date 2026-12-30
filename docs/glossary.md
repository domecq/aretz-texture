# Glossary

This glossary defines each musical term as the code of Aretz Texture uses it. Identifiers in the code must use these names; if a term is missing, add it here in the same pull request that introduces it (AGENTS.md, "Names"). Where a term has a code identifier, it is shown in backticks. Terms of Pablo Fessel's textural model (ADR 0004, `docs/theory/fessel_textural_model.md`) that have no code yet are marked "concept, not yet implemented".

**Accent coincidence** ([± accent coincidence], C, `TexturalFeatures.accent_coincidence`): the textural feature that asks whether the phenomenal accents of the planes of a configuration coincide, assuming compatible meters (Fessel, 1996). A `-P` configuration is always `+C` (cooccurrence restriction 3). In spec 002 a `+P` configuration is `+C` by a provisional rule, because every plane shares the score's meter; phenomenal accents are not modeled. Defined by spec 002; the model is in `core/texture.py`, and the rule is in `analysis/features.py` (`decide_root_accent_coincidence`).

**Accented note**: a sounding note that starts at the onset of a tactus span; any other note is unaccented. The only metric weight of spec 003, with no strong and weak beats inside the bar (ADR 0007, reading 3). Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Adjacent notes**: two sounding notes of one notated voice where the first ends exactly where the second begins, so there is no rest between them. Non chord tone rules read only adjacent notes. Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Alter** (`SpelledPitch.alter`): the number of semitones an accidental moves a note away from its natural step: -2 double flat, -1 flat, 0 natural, 1 sharp, 2 double sharp.

**Alto**: the second voice from the top of the four voice harmonic reduction, chosen by analysis and voicing. It is never a part of the source, even one named Alto. In spec 003 it takes the plane note of plane 2 (`VoicedChord.alto`); in phrases of more than four planes, spec 004 gives it the higher of the two inner pitches chosen by voicing by roles.

**Appoggiatura** (`NonChordToneKind.APPOGGIATURA`): a tension attacked on a tactus onset without preparation, dissonant against the harmony there and resolving by melodic step up or down within `maximum_appoggiatura_duration` of the tactus; by its function it includes the accented passing and neighbor tones. The harmony reads suspensions as their resolutions and leaves percussion out, and the root, third or fifth of the chord formed is never one (ADR 0010, reading 2). Defined by spec 005 (005b); the rule is in `analysis/non_chord_tones.py`.

**Anticipation** (`NonChordToneKind.ANTICIPATION`): an unaccented non chord tone, short, approached by melodic step and followed in its voice by the same pitch at the next tactus onset, where it belongs to the next harmony (ADR 0007, reading 5). Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Association factors**: the factors that favor hearing a succession of sounds as one line: intervallic proximity, proximity of attacks, formal variability, directional convergence and timbral similarity (Fessel, 2000). Concept, not yet implemented.

**Attack** (`Attack`): the start of a sound in a notated voice: a note event, keeping only the pitches that do not continue a tie. An event whose pitches all continue a tie is not an attack, and grace notes and rest fermatas are not attacks. Defined by spec 002; implemented in `analysis/attacks.py` (`voice_attacks`).

**Attack divergence** ([± attack divergence], D, `TexturalFeatures.attack_divergence`): the textural feature that asks whether the time points of attack within or between the planes of a configuration differ inside the span of the tactus (Fessel, 1996). In spec 002 a configuration is `+D` when, in at least one tactus span, two or more components attack and their sets of attack points inside the span are not all equal; components that share every attack point do not diverge, and one component attacking alone is not divergence (ADR 0005). A `+L` configuration is always `-D` (cooccurrence restriction 5). Defined by spec 002; the model is in `core/texture.py`, and the rule is in `analysis/features.py` (`measure_divergence` and `decide_leaf_attack_divergence` and `decide_root_attack_divergence`).

**Bar** (`Bar`): a measure of the score, with the number shown in the score, its onset and its actual duration. The code says bar, never measure, except when naming music21 objects.

**Bass**: the lowest voice of the four voice harmonic reduction, the actual bass chosen by analysis. It is never a part of the source, even one named Bass. In spec 003 it takes the plane note of plane 4 (`VoicedChord.bass`), which is not always the lowest sounding pitch where another voice crosses below it; in spec 004 it takes the plane note of the bass plane, and the voiced chord records the source lowest note when it differs.

**Bass plane**: the plane with the role bass in a phrase, whose plane note gives the bass of the reduction: the plane holding the vocal bass, else the continuo; in a phrase of at most four planes, the lowest plane (spec 003). Its plane note is its lowest voice, since a continuo doubling is the actual bass. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Cadential keys** (`cadential_keys`, `KeyCandidate`): the keys a phrase may be in given its final chord: for a major triad, the key on its root (minor when it is a Picardy third, major otherwise) and the major and minor keys a fifth below (half cadence); for a minor triad, the minor key on its root; for any other final reading, all 24 keys (`ALL_KEYS`). The key profile chooses among them (ADR 0008). Defined by spec 003 (003e); implemented in `analysis/cadences.py`, with `KeyCandidate` and `ALL_KEYS` in `core/harmony.py`.

**Chord identity** (`ChordIdentity`): what a harmonic window is as a chord: its root, its chord quality, its bass as a pitch name and its inversion, found by stacking the spelled pitches of its chord tones in thirds (ADR 0007, reading 8). Defined by spec 003 (003b); the model is in `core/harmony.py` and the identification is in `analysis/chords.py` (`identify_chord`).

**Chord member** (`ChordMember`, `ChordIdentity.member`): the place of a pitch name in a chord identity, by the letters above its root: root, third, fifth or seventh. Voicing by roles covers them in the order root, third, seventh, fifth, so the fifth is the first to be omitted. Defined by spec 004 (004a2); the model is in `core/harmony.py`.

**Chord quality** (`ChordQuality`): the kind of a chord by the sizes of its third, fifth and seventh above the root: major, minor, diminished or augmented triad, or dominant, major, minor, half diminished or diminished seventh chord. Its values are the MusicXML `<kind>` names. Defined by spec 003 (003b); the model is in `core/harmony.py`, and the sizes of the intervals that give each quality are the vocabulary of `analysis/chords.py`.

**Chord symbol** (`ChordIdentity.symbol`, `ChordSymbolMark`): the name of a chord by its root, quality and bass, such as `G7/B`, written above the upper staff as a MusicXML `<harmony>` element; one of the two chord names of the reduction. The string is `ChordIdentity.symbol` (003b, ASCII: `G7/B`, `Bdim`, `F#m7b5`, `Bbmaj7`, `Ebaug`, `C#dim7/E`); the mark that writes it on the score is `ChordSymbolMark`, built by `chord_symbol_marks` in `core/reduction.py` and written by `render/chord_names.py` (003c). Defined by spec 003 (003b and 003c).

**Chord tone**: a pitch sounding in a harmonic window that belongs to its harmony, that is, not removed as a non chord tone; a tension's resolution takes its place from the tension's tactus onset, and a color tone is a chord tone. Defined by spec 003 (003a); the removal and the replacement of a suspension are in `analysis/harmonic_segmentation.py`.

**Chord vocabulary** (`CHORD_VOCABULARY`): the ten chord qualities that `identify_chord` names, by the sizes in semitones of the third, the fifth and the seventh above the root: major (4, 7), minor (3, 7), diminished (3, 6) and augmented (4, 8) triads, and dominant (4, 7, 10), major (4, 7, 11), minor (3, 7, 10), half diminished (3, 6, 10), diminished (3, 6, 9) and augmented major (4, 8, 11) seventh chords. A seventh chord without its fifth is read by its third and seventh: the fifth is diminished under a diminished seventh, perfect otherwise. A third alone is unidentified. Anything else is an unidentified sonority (ADR 0007, reading 8). Defined by spec 003 (003b); implemented in `analysis/chords.py`.

**Compact form** (`compact_schema`): a textural configuration written on one line in Fessel's bracket notation, features in the order P, H, L, C, D and children after their parent's features, with identical sibling configurations printed once, as in `[+P, +H, +C, +D [-P, +H, +L, +C, -D]]` (Fessel, 1996, p. 86). Defined by spec 002; implemented in `core/texture.py` and `render/textural_schema.py`.

**Component** (`Component`): what can attack in a configuration when attack divergence is judged: its planes at a `+P` root, its notated voices at a leaf. A plane's attack points are the union of the attack points of its notated voices in the phrase. Defined by spec 002; implemented in `analysis/features.py`.

**Cooccurrence restriction**: one of the five constraints of Fessel (1996, pp. 84 and 85) on which feature values may appear together in a configuration: (1) `-H` implies `+P`; (2) `-P` implies `+H`; (3) `-C` implies `+P`; (4) L is specified exactly when `-P`; (5) `+L` implies `-D`. Validators of `TexturalFeatures`. Defined by spec 002; implemented in `core/texture.py`.

**Decision rule** (`DecisionRule`): the rule or factor that decided the value of one feature at one node, such as `plane_count` or `restriction_5`; one enumeration for all features, whose fit to a feature the core does not check. Fessel (2000, p. 88) values the factors behind a reading more than the binary decision. Defined by spec 002; implemented in `core/texture.py`.

**Density** (`TexturalConfiguration.density`): the number of notated voices fused in one plane by doubling; 1 when the plane is not doubled. Fessel (2000) speaks of a line with thickness or density. Divided events inside one notated voice do not add to it. Defined by spec 002; implemented in `core/texture.py` and `render/textural_schema.py`.

**Dissociation factors**: the factors that favor differentiating a line from the other strata: rhythmic independence, registral separation, directional divergence, timbral dissimilarity and differences of intensity (Fessel, 2000). A strong dissociation can compensate for a weaker association. Concept, not yet implemented.

**Divided event**: a note event with more than one pitch, written as a chord inside one notated voice, such as a bass dividing into octaves on a final chord. All its pitches share onset, duration and fermata; each keeps its own tie.

**Divergent span** (`DivergentSpan`): a tactus span in which at least two components attack and their sets of attack points inside the span are not all equal, with the two components that show it. One divergent span is enough to make a configuration `+D` (`minimum_divergent_tactus_spans`). Defined by spec 002; found by `measure_divergence` in `analysis/features.py`.

**Doubling**: two or more notated voices heard as one line with density because their attacks coincide strictly and they move in parallel (Fessel, 2000). In spec 002, two notated voices are doublings when at least a set share of the attacks of the sparser one coincide in onset with an attack of the other sharing a pitch class (unison or octave), over the whole score (ADR 0005); since spec 004 (issue #22) the sparser voice must also have at least `minimum_attack_count_ratio` of the attacks of the denser one. Defined by spec 002; the proportion and the fusion are in `analysis/doublings.py`.

**Duration** (`NoteEvent.duration`, `Bar.duration`): how long an event or bar lasts, in quarter lengths, as an exact fraction.

**Evaluation of the reduction** (`reduction_lines`, `corpus_reduction_lines`): the committed file `tests/eval/expected_reductions.txt`, with one line per phrase of the 350 distinct chorales (`identifier: phrase N, bars A to B: POSITION SYMBOL | ...`) and, after the phrase lines of a chorale that has a refused phrase, one line `identifier: not voiced: phrase N` and the voicing refusal of the first one. Any change of the segmentation or of the chord naming shows as a change of lines in review. Defined by spec 003 (003b); implemented in `eval/reductions.py`.

**Event pitch** (`EventPitch`): one pitch of a note event or grace note together with its tie.

**Feature decision** (`FeatureDecision`): the value of one textural feature at one node, with the rule that decided it (`DecisionRule`) and an explanation naming bars and tactus spans, so a musician can see the factor behind the reading (Fessel, 2000, p. 88). Defined by spec 002; the model is in `core/texture.py`, and the decisions are produced by `analysis/features.py`.

**Fermata** (`NoteEvent.fermata`, `RestFermata`): a pause sign over or under a note or rest, which in chorales marks the end of a phrase. On a note it is a property of the note event; on a rest it is stored as a rest fermata.

**Final chord**: the reading of the last level 1 event of a phrase, in the chorales the chord under its fermata. It is a readable cadence when it is a major or minor triad, in any inversion; otherwise it does not limit the key (ADR 0008). Defined by spec 003 (003e); read in `analysis/cadences.py`.

**Fermata cluster** (`FermataCluster`): fermata notes and rests of different notated voices whose time spans overlap, heard as one stop and so marking one phrase end, at the latest of their ends (spec 002, ADR 0005). Defined by spec 002; found by `fermata_clusters` in `analysis/phrases.py`, which keeps the clusters with at least `minimum_fermata_voices` notated voices.

**Full score**: the rendering of a score with one staff per part, in score order, with part and instrument names (`render/full_score.py`). Used by the evaluation to round trip scores with any number of parts.

**Fused stream** (`FusedStream`): the notated voices joined by doubling into one stream; most fused streams hold a single notated voice. In spec 002 each fused stream present in a phrase is one plane. Defined by spec 002; computed by `fuse_doublings` in `analysis/doublings.py` over the whole score, where fusion is transitive: a notated voice that doubles two others joins them in one stream even if they do not double each other.

**Grace note** (`GraceNote`, `NotatedVoice.grace_notes`): an ornamental note or chord written small, which takes no time in the bar, so it is not a note event. Stored in its notated voice next to the note events, with the onset of the note or rest it ornaments, its pitches with their ties, its notated value (the quarter lengths of its symbol, 1/2 for an eighth) and whether it has a slash. Grace notes at one onset keep their source order and are written before the note or rest at that onset.

**Grand staff** (`GrandStaffLayout`): the two staff system of piano music, an upper staff in treble clef for the right hand and a lower staff in bass clef for the left hand, joined by a brace. `PIANO_LAYOUT` places parts 1 and 2 in score order on the upper staff and parts 3 and 4 on the lower one.

**Granularity level** (`GranularityLevel`): how coarse the harmonic reduction is: 1 surface (every harmonic window), 2 harmonic rhythm (one chord per change of function), 3 prolongation and 4 phrase (architecture, section 8). Each level is a cut of the tree of harmonic events. Spec 003 computes levels 1 and 2; 3 and 4 are reserved. Defined by spec 003 (003b and 003d); the enumeration is in `core/harmony.py`, level 1 is computed by `analyze_surface_harmony`, level 2 by `merge_harmonic_rhythm`, and `HarmonicAnalysis.cut` gives either.

**Half cadence**: a phrase ending on the dominant of its key, a major triad in both modes (Caplin 2004). In spec 003 a major final chord allows the two keys a perfect fifth below its root, except in the last phrase of a piece when `final_phrase_closes_on_tonic` is on (ADR 0008). Defined by spec 003 (003e); implemented in `analysis/cadences.py`.

**Harmonic event** (`HarmonicEvent`): a node of the tree of harmonic events: a time span, a granularity level, a reading (a chord identity or an unidentified sonority), the harmonic windows it covers and its children at the level below (architecture, section 4). Defined by spec 003 (003b); the model is in `core/harmony.py`. A level 1 event covers exactly one window and has no children (`analyze_surface_harmony` in `analysis/harmony.py`).

**Harmonic filler** (`PlaneRole.HARMONIC_FILLER`): the role of an instrumental plane that adds or reinforces harmony without carrying the melody, the bass or a vocal line, and that is neither a doubling, a pedal nor percussion, such as the brass in harmony of BWV 29.8 or the violin descant of BWV 172.6. Its notes are supporting notes. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Harmonic reduction** (`Reduction`, `reduction_score`): the four voice chorale (soprano, alto, tenor, bass) that shows the harmonic structure supporting the texture, the product of the tool; the textural schema is its annex. In spec 003 it is a sequence of voiced chords, written on a grand staff with chord symbols and Roman numerals; slice 003c writes the level 1 events with chord symbols. Defined by spec 003 (003c); the model is in `core/reduction.py` and the score is written by `reduction_score`.

**Harmonic rhythm**: the rhythm of the changes of harmony; as a rhythmic mode of the reduction (architecture, section 9), each chord is attacked once, in every sounding voice even when a voice keeps its pitch, and lasts as long as its harmonic event; inside a chord a voice with a tension also attacks its dissonance and its resolution (spec 005). Defined by spec 003 (003c); written by `reduction_score` in `core/reduction.py`.

**Color tone** (`ColorTone`, `ColorRule`): a dissonance that is a chord member and not a tension, so it counts as a chord tone and names the chord: one whose pitch class one other voice sounds both at its tactus onset and at its resolution (`SUSTAINED_PITCH_CLASS`), or one that resolves as the harmony is left and makes a chord of the vocabulary with what sounds with it at the beat (`CHORD_MEMBER`) (ADR 0010, reading 3). Recorded in its window. Defined by spec 005 (005b); the model is in `core/harmony.py` and the rules are in `analysis/non_chord_tones.py`.

**Guard** (lost pitch class file, `tests/eval/expected_lost_pitch_classes.txt`): the committed file with one line per strong pitch class that the reading neither takes as a chord tone nor keeps as a tension, so that a rule that loses one shows in review (ADR 0010, reading 8). Defined by spec 005 (005a); written by `eval/lost_pitch_classes.py`.

**Harmonic window** (`HarmonicWindow`): a span of time over which a single harmony is considered to hold, the result of merging reduced verticalities in harmonic segmentation (architecture, section 3). In spec 003 a new window starts where a pitch class appears that the current window does not hold, or where its lowest chord tone changes pitch class; windows never cross a phrase (ADR 0007, reading 7). Each records its chord tones, the plane note of each plane, its non chord tones, its tensions by plane and its color tones. Defined by spec 003 (003a); the model is in `core/harmony.py` and the segmentation is in `analysis/harmonic_segmentation.py` (`segment_harmony`).

**Heading** (`ScoreHeading`): the title, optional subtitle and composer written at the head of a piano score as MusicXML metadata. `ingest/` reads the title and composer of a source into `IngestedScore`; `reduce` adds the subtitle "Harmonic reduction". Requested by Nico on December 6, 2026; the model is in `core/score.py`.

**Homogeneity** ([± homogeneity], H, `TexturalFeatures.homogeneity`): the textural feature that asks whether the planes of a configuration are homogeneous with each other: same harmonic field, simple proportions between their pulses, same spatial origin, similar timbre (Fessel, 1996). A `-P` configuration is always `+H` (cooccurrence restriction 2). In spec 002 a `+P` configuration is `+H` by a provisional rule that holds for a phrase with one time signature and no key signature change; outside those conditions `+H` is recorded as an assumption. Defined by spec 002; the model is in `core/texture.py`, and the rule is in `analysis/features.py` (`decide_root_homogeneity`).

**Indented form**: a textural configuration written one node per line, children indented under their parent and every plane on its own line with the labels of its streams; the readable form of the textural schema (spec 002). Defined by spec 002; implemented in `core/texture.py` and `render/textural_schema.py`.

**Inner line** (`PlaneRole.INNER_LINE`): the role of a plane, other than the melody and bass planes, that holds a vocal stream, such as Soprano 2, Alto or Tenor of BWV 27.6. Its vocal streams are kept streams, and voicing prefers it for the alto and the tenor, never moving it by octaves. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Instrumental stretch** (`PhraseRoles.instrumental_stretches`): a span of a phrase of more than four planes in which the melody plane or the bass plane does not sound while an instrument, not percussion, attacks, lasting at least `minimum_instrumental_stretch` whole tactus spans, as where the choir is silent in BWV 248.9 1. Spec 004a refuses to voice such a phrase; slice 004b reassigns melody and bass there. Defined by spec 004 (004a1); found by `instrumental_stretches` in `analysis/plane_roles.py`.

**Inversion** (`ChordIdentity.inversion`): which member of a chord is its bass: 0 the root (root position), 1 the third, 2 the fifth, 3 the seventh. Defined by spec 003 (003b); computed in `analysis/chords.py`.

**Kept stream** (`PlaneAssignment.kept_streams`): a stream whose notes count for the harmony in full, as in spec 003: in a phrase of more than four planes, the vocal streams of the melody plane and of the inner lines, and every stream of the bass plane; in a phrase of at most four planes, every stream. Notes of other streams are supporting notes or percussion notes. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Key profile** (`KeySettings`): twelve weights saying how well each pitch class, counted from the tonic, fits a major or a minor key; spec 003 uses the probe tone ratings of Krumhansl and Kessler (1982) to find the local key. Defined by spec 003 (003d); the weights are in `analysis/settings.py` and `phrase_key` in `analysis/keys.py` uses them.

**Key signature** (`KeySignatureChange`): the sharps or flats written at the start of a staff, stored per part as a signed count of sharps (negative for flats) with the onset where it takes effect.

**Leaf**: a `-P` textural configuration, which groups one or more streams; `TexturalConfiguration.leaves()` returns the leaves of a tree in order, and each is printed on its own line of the indented form. Defined by spec 002; implemented in `core/texture.py`.

**Line**: a succession of sounds heard as one recognizable voice, identified from association and dissociation factors in the textural context. A line is a result of analysis: it is not given by a part or a notated voice. Concept, not yet implemented.

**Linearity** ([± linearity], L, `TexturalFeatures.linearity`): the textural feature that asks whether a plane is configured as a voice (Fessel, 1996). Specified only on `-P` configurations (cooccurrence restriction 4). In spec 002 a plane is `+L` when, at each of its attacks, every notated voice of the plane that sounds also attacks and the attacked pitches are at the unison, octave, fourth, fifth, third or sixth, and where they are at intervals other than unison and octave they move in parallel at nearly every step (Fessel 1996, p. 81; Fessel 2000, p. 86; ADR 0005, reading 7). Separate notated voices are fused into one plane only at the unison or octave, so two parts in parallel thirds stay two planes. These are Fessel's necessary conditions, and the sufficient ones are left to later work. Defined by spec 002; the model is in `core/texture.py`, and the rule is in `analysis/features.py` (`decide_linearity`).

**Lost pitch class file**, also called the **guard** (`lost_pitch_class_lines`, `corpus_lost_pitch_class_lines`): the committed file `tests/eval/expected_lost_pitch_classes.txt`, with one line for every strong pitch class that no chord tone of its window takes (`identifier: phrase N, POSITION NAME: STREAM PITCH KIND; ...`), so that a rule that loses one shows as new lines in review. It looks only at tactus onsets, so a pitch class that is lost between beats does not show. Defined by spec 005 (005a); implemented in `eval/lost_pitch_classes.py`.

**Lone third**: a harmonic window whose chord tones are a root and its third only, with neither fifth nor seventh, such as C E. It is an unidentified sonority with the reason "a lone third needs harmonic context", because only context tells C E as C major from an incomplete A minor (ADR 0007, reading 8; decided by Nico on December 4, 2026). Defined by spec 003 (003b); implemented in `analysis/chords.py`.

**Local key** (`LocalKey`): the key, tonic and mode, in which the harmonic events of a passage are named as Roman numerals. In spec 003 there is one per phrase, the key whose key profile best correlates with the durations of the pitch classes of the phrase (ADR 0007, reading 9), chosen from 003e among the cadential keys of its final chord (ADR 0008). Defined by spec 003 (003d); the model is in `core/harmony.py`. Its label is `A:` for A major and `f#:` for F sharp minor; in words, `f# minor`.

**Melodic step**: a melodic interval of one or two semitones between adjacent notes of a voice, chromatic steps included and the augmented second excluded (`maximum_melodic_step_semitones`). Not to be confused with step, the letter name of a pitch. Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Melody plane**: the plane with the role melody in a phrase, whose plane note gives the soprano of the reduction: the plane holding the vocal soprano (Soprano 1 when there are two), so that an instrumental descant above it is not the melody; without a vocal soprano, the highest plane that is not percussion; in a phrase of at most four planes, plane 1 (spec 003). Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Melody stream** (`PhraseRoles.melody_stream`): the vocal soprano stream of the melody plane. Where it has a chord tone in a window, that note is the plane note of the melody plane, even when an instrument fused with it sounds higher (the cornett of BWV 112.5, bar 6, beat 2). Defined by spec 004 (004a1).

**Metric weight**: whether an onset is accented. In spec 003 a note is accented when it starts at the onset of a tactus span and unaccented otherwise; beat strength inside the bar is not modeled (ADR 0007, reading 3). Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Neighbor tone** (`NonChordToneKind.NEIGHBOR`): an unaccented, short non chord tone approached by melodic step and left by step in the opposite direction, back to the same pitch (ADR 0007, reading 5). Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Non chord tone** (`NonChordTone`): a sounding note, or the part of it from a tactus onset on, that does not belong to the harmony of its window: a tension, which the harmony reads as its resolution, or a surface ornament, which harmonic segmentation removes. Defined by spec 003 (003a); the model is in `core/harmony.py` and the rules are in `analysis/non_chord_tones.py` (`classify_non_chord_tones`).

**Notated voice** (`NotatedVoice`, `Part.voices`): one of the voices written on the staff of a part, as in MusicXML, holding its note events in order of onset with its own rhythm. Most parts have one; a part with two voices on its staff has two. A fact of the notation, not a line.

**Note event** (`NoteEvent`): one notated note or divided chord of a notated voice, with its onset, duration, pitches with their ties, and fermata. Two notes tied together are two note events, not one.

**Octave transfer** (`VoiceSource.octave_shift`): moving an instrumental note by whole octaves so that it fits between the bass and the soprano of the reduction, as the violin F5 of BWV 70.11, bar 2, beat 2 becomes F4 in an inner voice. Vocal inner lines are never moved. The voiced chord records the source pitch and the shift. Defined by spec 004 (004a2); done in `voicing/roles.py`.

**Omitted chord tone** (`VoicedChord.omitted`): a pitch name of the window's chord tones that no voice of the voiced chord sings. The omission is admissible when only the fifth is missing and the chord is incomplete when the root, the third or the seventh is. Defined by spec 004 (004a2); recorded by `voice_reduction`.

**Onset** (`onset`): the moment an event or bar begins, in quarter lengths from the start of the first bar, as an exact fraction.

**Part** (`Part`): one part of the source score as stored in the file, identified by its position in score order (part 1 is the top one), with its name and instrument name as metadata and one or more notated voices. Ingestion keeps every part; the number and names of the parts never decide the strata (ADR 0004).

**Passing tone** (`NonChordToneKind.PASSING`): an unaccented, short non chord tone approached and left by melodic step in the same direction (ADR 0007, reading 5). Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Pedal plane** (`PlaneRole.PEDAL`): the role of an instrumental plane whose notes in a phrase all have one pitch class and sound for at least `minimum_pedal_coverage` of it. A pedal is held through harmonies it does not belong to, so its notes count only where they double a pitch class of the kept streams, and voicing takes no voice from it. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Percussion note** (`PercussionNote`): a note of a percussion stream, in any plane, attacked in a harmonic window, recorded with whether it reinforces the harmony (its pitch class is a chord tone of the window) or is an **accent** (it is not), as the timpani D of BWV 91.6, bar 8, beat 1 over A, C and E. Percussion notes never count for the harmony. Defined by spec 004 (004a1); the model is in `core/harmony.py`.

**Percussion plane** (`PlaneRole.PERCUSSION`): the role of a plane whose parts have a percussion name, such as Timpani. Its notes are never chord tones, never open a window or set the bass, and give no voice to the reduction; they are recorded as percussion notes. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Phrase** (`Phrase`): the local domain over which spec 002 computes one textural configuration. In the chorales a phrase ends at a fermata cluster; music with attacks after the last fermata is a last phrase, rests alone join the previous one, and a score without fermatas is one phrase (ADR 0005, a project decision, not Fessel's). Numbered from 1. Defined by spec 002; the model is in `core/texture.py`, and the segmentation is `segment_phrases` in `analysis/phrases.py`.

**Phrase doubling** (`PlaneRole.DOUBLING`): the role of an instrumental plane that doubles a melody, bass or inner line plane inside one phrase, with at least `minimum_phrase_doubling_proportion` of coinciding attacks sharing a pitch class, without being fused over the whole score; for example horn 1 of BWV 250 where it follows the soprano. Its notes are supporting notes. Defined by spec 004 (004a1); assigned in `analysis/plane_roles.py`.

**Picardy third**: a major tonic chord ending a phrase or piece in a minor key, as at the end of BWV 66.6. In spec 003 a major final chord is read as a Picardy third when its minor third sounds longer than its major third earlier in the phrase, or, on equal durations, when the key signature spells its third as minor; its key is then the minor key on its root (ADR 0008). In the last phrase of a piece the key signature alone decides, so the last phrase of BWV 66.6, which sounds A sharp and never A natural before its final chord, reads F sharp minor with a Picardy third. Defined by spec 003 (003e); implemented in `analysis/cadences.py`.

**Pickup bar**: an incomplete first bar, shorter than its time signature, that leads into the first full bar (also called anacrusis). Its length is given by `Score.pickup_duration()`.

**Pitch class** (`SpelledPitch.pitch_class()`): a pitch without its octave and spelling, as a number from 0 (C) to 11 (B). F sharp and G flat in any octave share pitch class 6.

**Pitch name** (`PitchName`): the step and alter of a pitch without its octave, such as F sharp; it names roots, chord basses and tonics. Defined by spec 003 (003a); the model is in `core/harmony.py`.

**Pitch spelling** (`SpelledPitch`): a pitch written as step, alter and octave, so that enharmonic equivalents such as F sharp and G flat remain different.

**Plane**: in Fessel (1996), an autonomous plane of musical organization distinguished in the simultaneity. In the code, the planes of a `+P` configuration are its children; a plane that is not divided further is a `-P` configuration. Spec 002 treats Fessel's plane (1996) and stratum (2000) as the same domain and keeps "stratum" for a plane with a characterization (open question 8 of spec 002). Defined by spec 002; implemented in `core/texture.py` and `render/textural_schema.py`. The planes of a phrase are ordered by register, highest first, by the mean sounding pitch of the pitches they attack in the phrase, ties broken by the first notated voice; the order is presentation only, since Fessel's configurations are unordered (1996, p. 79).

**Plane note** (`PlaneNote`): the structural note of one plane in a harmonic window: its first chord tone sounding in the window, the lowest of its notated voices for the lowest plane and the highest for the others, with the notated voice it comes from. Voicing reads it. Defined by spec 003 (003a); the model is in `core/harmony.py` and the choice is in `analysis/harmonic_segmentation.py`. Spec 004 takes the lowest voice for the bass plane instead of the last plane, the melody stream's note for the melody plane, and gives percussion planes no plane note.

**Plane role** (`PlaneRole`, `PlaneAssignment`, `PhraseRoles`): the function of a plane in one phrase, assigned after spec 002 has identified the planes: melody, bass, inner line, doubling, harmonic filler, pedal or percussion, with the rule that assigned it and the streams whose notes count in full. It decides which notes count for the harmony and which plane gives each voice of the reduction; it never forms or splits planes, so it is not the classification of parts that ADR 0004 replaced. Part and instrument names are read only as evidence of timbre and of the soprano (ADR 0009). In a phrase of at most four planes the roles follow register, as in spec 003. Defined by spec 004 (004a1); the model is in `core/texture.py` and the assignment in `analysis/plane_roles.py`.

**Planes** ([± planes], P, `TexturalFeatures.planes`): the textural feature that asks whether autonomous planes are distinguished in the simultaneity. `+P` says nothing about how many there are. In the code a configuration is `+P` exactly when it has two or more children. Defined by spec 002; the model is in `core/texture.py`, and the rule is in `analysis/features.py` (`decide_planes`).

**Quarter length**: the unit of every time value in the code: one quarter note equals 1. An eighth note is 1/2 and a triplet eighth is 1/3.

**Reduced verticality**: the chord tones sounding at one instant of a phrase, after removing non chord tones; verticalities are read at attacks of notes that are not passing tones, neighbor tones or anticipations, at the ends of chord tones before the end of the phrase and at the tactus onsets of suspensions (spec 003, section 3.4); harmonic segmentation merges reduced verticalities into harmonic windows. Defined by spec 003 (003a); the walk is in `analysis/harmonic_segmentation.py`.

**Rest fermata** (`RestFermata`, `NotatedVoice.rest_fermatas`): a fermata written on a notated rest. Rests are otherwise not stored (silence is the time not covered by note events), so a rest that carries a fermata is kept with the onset and duration of the notated rest, always inside a gap between the events of its notated voice. The writers give it exactly that onset and duration and never split it.

**Roman numeral** (`RomanNumeral`, `RomanNumeralMark`): the name of a chord by its degree in the local key, its quality (case and the marks `°`, `ø`, `+`, `M7`, `+M7`) and its inversion figure, such as `V65`; written as a lyric below the bass, because music21 does not export Roman numerals (ADR 0006, ADR 0007 reading 10). One of the two chord names of the reduction. Defined by spec 003 (003d); `roman_numeral` is in `core/roman_numerals.py` and the marks are built by `chord_name_marks`.

**Root** (`ChordIdentity.root`): the pitch name from which the other pitch names of a chord stack in thirds by letter name. Defined by spec 003 (003b); not yet implemented.

**Round trip**: reading a score into the core model, writing it out and reading the result back, then checking that nothing was lost or altered (`eval/round_trip.py`). It runs through the full score for every score and also through the grand staff for scores of four parts (`RoundTripRoute`).

**Score** (`Score`): a complete piece held in the core model: its bars, its time signatures and its parts in score order.

**Settings** (`TexturalAnalysisSettings`): the typed thresholds of the analysis, each with a name, a unit and its musical meaning. Called settings, never configuration, so that "configuration" always means a textural configuration. Defined by spec 002; in `analysis/settings.py`.

**Silent phrase** (`SilentPhraseError`): a phrase in which no notated voice attacks, so it has no plane and no textural configuration; the analysis refuses it with a domain error. It does not occur in the corpus chorales. Defined by spec 002; raised by `analyze_texture`.

**Soprano**: the highest voice of the four voice harmonic reduction, which takes the structural note of the melody chosen by analysis. It is never a part of the source, even one named Soprano. In spec 003 it takes the plane note of plane 1 (`VoicedChord.soprano`); in spec 004, the plane note of the melody plane.

**Sounding note** (`SoundingNote`): one pitch of a notated voice from its attack to the end of its tie chain, clipped to a phrase; the unit harmonic segmentation classifies. Defined by spec 003 (003a); the model is in `core/harmony.py` and the joining is in `analysis/sounding_notes.py` (`sounding_notes`).

**Source lowest** (`VoicedChord.source_lowest`): the lowest chord tone of the source window, which sets the inversion of the reading, recorded on a voiced chord when its pitch class differs from the voiced bass, as where the tenor G3 lies below the bass B3 in BWV 250, bar 7, beat 4. It keeps the bass line of the reduction distinct from the lowest sounding note (Nico's draft of December 8, 2026, rule 2). Defined by spec 004 (004a2).

**Staff** (`Staff`): one of the two staves of the grand staff, `Staff.UPPER` or `Staff.LOWER`.

**Staff voice** (`StaffVoice`): a staff of the grand staff and a voice number on it, 1 for the upper voice with stems up and 2 for the lower voice with stems down.

**Step** (`SpelledPitch.step`): the letter name of a pitch, from C to B, without accidental or octave. For stepwise motion the code says melodic step.

**Stream** (`StreamReference`): the unit of sound the textural analysis groups into planes. In spec 002 a stream is one notated voice of one part, identified by part number and voice number, with the part name for labels; a notated voice is never split into several streams. Defined by spec 002; the reference is in `core/texture.py`, and `analysis/attacks.py` lists the streams of a score (`stream_references`).

**Stratum**: a relatively autonomous domain of the texture, such as a melody, a bass, a pedal or a harmonic accompaniment, characterized by its function and its relations with the other strata. Strata form a hierarchy, and their number does not follow from the number of parts or staves (ADR 0004). Concept, not yet implemented.

**Sustained pitch class**: a pitch class that other voices or streams keep sounding, so that a dissonance on it belongs to the harmony; see color tone (ADR 0010, reading 3). Defined by spec 005 (005b).

**Strong pitch class** (`LostPitchClassSettings`): a pitch class of a phrase that sounds at a tactus onset and from there without a gap for at least `minimum_strong_duration` of the tactus, in one or more streams, percussion excluded. A term of the lost pitch class file, with its own setting so that tuning the analysis does not move it. Defined by spec 005 (005a); implemented in `eval/lost_pitch_classes.py`.

**Substratum**: an internal subdivision of a stratum, itself a stratum one level lower in the hierarchy. Concept, not yet implemented.

**Supporting note**: a note of a stream that is neither a kept stream nor percussion, in a phrase of more than four planes: an instrument that carries neither the melody, nor the bass, nor a vocal line, including an instrument fused with a vocal line. It is judged tactus by tactus: its part inside one tactus counts for the harmony when its pitch class sounds for at least `minimum_supporting_chord_tone_duration` tactus inside it, adding the time its voice sounds that pitch, ties and repetitions included, to the time any kept stream sounds that pitch class as a chord tone (decided by Nico on December 25 and 26, 2026), when it doubles a pitch class of the kept notes sounding where the part starts, or when it is a chord seventh that its voice resolves down by step, with the next note or with the first note at or after the next tactus onset; otherwise that stretch is a supporting ornament (ADR 0009). Defined by spec 004 (004a1); the rule is in `analysis/supporting_notes.py`.

**Supporting ornament** (`NonChordToneKind.SUPPORTING_ORNAMENT`): the stretch of a supporting note, from `from_onset` to `until`, that does not count for the harmony, removed from its window like a passing tone and recorded among its non chord tones, such as a short figure of a descant that fills no beat with the kept streams, doubles none of them and resolves no seventh. Defined by spec 004 (004a1); classified by `classify_supporting_notes`.

**Surface ornament**: a passing tone, neighbor tone, anticipation or supporting ornament: short, on a weak part or without harmonic weight, and removed from the reduction at levels 1 and 2 (ADR 0010, reading 1). Defined by spec 005 (005b).

**Suspension** (`NonChordToneKind.SUSPENSION`): a tension prepared by the same pitch in its voice (repeated, or held), with a preparation that is consonant or a member of a chord of the vocabulary, dissonant at a tactus onset and resolving down by melodic step; a held note is judged at the first tactus onset at which it is dissonant. Its resolution takes its place in the harmony from that onset (ADR 0007, reading 6; ADR 0010, reading 2). Defined by spec 003 (003a); the rule is in `analysis/non_chord_tones.py`.

**Tension** (`TENSION_KINDS`, `PlaneTension`): a dissonance that resolves inside its harmony, a suspension or an appoggiatura. The harmony reads it as its resolution, so the chord names what it resolves into, and its window records it with the plane that sounds it (ADR 0010, reading 1). Defined by spec 005 (005b); the models are in `core/harmony.py`.

**Tactus** (`tactus_duration`): the time span within which attack divergence is judged (Fessel, 1996). In spec 002 it is the beat of the time signature: a quarter in 4/4 and 3/4, a half in 3/2, a dotted quarter in 6/8 and 12/8 (ADR 0005). Defined by spec 002; implemented in `analysis/metric_grid.py`.

**Tactus position** (`tactus_position`): where a moment lies on the metric grid, as the bar number, the tactus number in that bar (counted as in `tactus_label`) and the quarter lengths after the onset of that tactus. The evaluation file writes it as `B.T`, or `B.T+F` when the offset F is not zero (`1.2+1/2`). Defined by spec 003 (003b); implemented in `analysis/metric_grid.py`.

**Tactus span** (`tactus_spans`): one tactus on the bar grid, from a beat to the next. Spans tile each bar from its onset, except a pickup bar, which is tiled from its end so its spans fall on the last beats of a complete bar. Labels count tactus spans from 1 in the virtual complete bar, so the pickup of BWV 66.6 is "bar 0, tactus 4" and the second piece of a bar split in two continues the numbering of the first (`tactus_label`). Defined by spec 002; implemented in `analysis/metric_grid.py`.

**Tenor**: the third voice from the top of the four voice harmonic reduction, chosen by analysis and voicing. It is never a part of the source, even one named Tenor. In spec 003 it takes the plane note of plane 3 (`VoicedChord.tenor`).

**Textural configuration** (`TexturalConfiguration`): the organization of the texture in a passage, characterized by the values of the five textural features (Fessel, 1996). Configurations form a tree: a `+P` configuration has two or more subordinate configurations, its planes, and a `-P` configuration is a leaf that groups one or more streams. Applying the analysis recursively gives global and partial configurations, the basis of the granularity levels. Defined by spec 002; implemented in `core/texture.py` and `render/textural_schema.py`.

**Textural feature** (`TexturalFeature`): one of the five binary features of Fessel (1996) that combine to characterize a textural configuration: planes (P), homogeneity (H), linearity (L), accent coincidence (C) and attack divergence (D). Each takes a positive or negative value; L is left unspecified on `+P` configurations. Defined by spec 002; implemented in `core/texture.py` and `render/textural_schema.py`.

**Textural schema** (`format_textural_schema`): the rendering of the analysis as a hierarchy of strata with their characterization and relations, and how they change over time; one of the two renderings of the analysis, with the harmonic reduction. Spec 002 renders it as text, per phrase, in the indented form and the compact form, through `aretz-texture schema`. Defined by spec 002; the rendering is in `render/textural_schema.py`, and the command is `aretz-texture schema SOURCE [--explain]` in `cli.py`.

**Tie** (`TieType`): a curved line joining two notes of the same pitch so they sound as one. Each event pitch records its place in the tie: `START`, `CONTINUE` or `STOP`, or none.

**Time signature** (`TimeSignatureChange`): the meter written at the start of a staff, stored once for the whole score as numerator and denominator with the onset where it takes effect.

**Time span** (`TimeSpan`): a stretch of the score from an onset to a later end, in quarter lengths from the start of the first bar; the span of a phrase and of every node of its textural configuration. Defined by spec 002; implemented in `core/texture.py`.

**Unidentified sonority** (`UnidentifiedSonority`): the reading of a harmonic window whose chord tones are outside the chord vocabulary, such as an augmented sixth chord or an open fifth, with the reason. A reading, not an error: it has no chord symbol and its Roman numeral is `?`. In the evaluation file it is written `?(C,C#)`, its pitch names separated by commas. Defined by spec 003 (003b); the model is in `core/harmony.py`.

**Unsupported texture** (`UnsupportedTextureError`): a score that is analyzed and named but that voicing cannot reduce. `voice_from_planes` raises it when a phrase does not have exactly four planes (spec 003, 003c); `voice_reduction` raises it with the voicing refusal of the first refused phrase as its reason (spec 004, 004a2), and the `reduce` command explains it with bar numbers.

**Verticality**: everything sounding at one moment of the score across all notated voices; the starting point of harmonic segmentation (architecture, section 3).

**Vocal stream**: a stream of a part whose name, normalized (lower case, no dots) and read by its first word, is a soprano, alto, tenor or bass name of `PlaneRoleSettings`. It tells a sung line from an instrument, Fessel's timbral factor (ADR 0009). Defined by spec 004 (004a1); recognized in `analysis/plane_roles.py`.

**Voice**: one of the four lines of the harmonic reduction (soprano, alto, tenor, bass), produced by voicing. Not to be confused with a notated voice of the source or with a line in Fessel's sense.

**Voicing evaluation** (`voicing_lines`, `corpus_voicing_lines`): the committed file `tests/eval/expected_voicings.txt`, with one line per level 2 chord of the phrases of more than four planes of the chorales that can be voiced: each voice with its pitch and source stream, its tensions, the source lowest note and the omitted chord tones. Any change of the voicing shows as a change of lines in review. Defined by spec 004 (004a2); implemented in `eval/voicings.py`.

**Voice name** (`VoiceName`): which of the four voices of the harmonic reduction: soprano, alto, tenor or bass, in that order from the highest down. Defined by spec 005 (005c), as spec 004 section 4.6 sets it out; the enumeration is in `core/reduction.py`.

**Voice source** (`VoiceSource`): where one voice of a voiced chord comes from: the stream of the source, the pitch as written there and the octave transfer applied, so that every note of the reduction can be traced to the score. Defined by spec 004 (004a2); the model is in `core/reduction.py`.

**Voiced chord** (`VoicedChord`): one chord of the harmonic reduction: a time span, the pitch of each of the four voices or a rest, the tensions they sing inside it and whether it carries a fermata. Defined by spec 003 (003c) and extended by spec 005 (005c); the model is in `core/reduction.py`.

**Voiced tension** (`VoicedTension`): a tension as one voice of a voiced chord sings it: the dissonance from the tension's tactus onset, then its resolution from where the dissonance ends, cut at the chord's end, and whether the source ties the dissonance over. A tied one is written tied to the same pitch before it, except where no voice would then attack at the chord onset (ADR 0010, reading 7). Defined by spec 005 (005c); the model is in `core/reduction.py`, taken from the planes in `voicing/planes.py` and written by `reduction_score`.

**Voicing**: the choice of which pitch each of the four voices of the harmonic reduction takes in a chord (architecture, section 7; package `voicing/`). In spec 003, for textures of four planes, each voice takes the plane note of one plane (`voice_from_planes`). In spec 004, for more planes, soprano and bass take the melody and bass planes and alto and tenor the pair of other plane notes that best covers root, third, seventh and fifth, preferring vocal lines (`voice_reduction`).

**Voicing refusal** (`VoicingRefusal`, `PhraseRefusal`): why a phrase is not voiced: fewer than four planes, an instrumental stretch, no vocal soprano, or neither vocal bass nor continuo. `refused_phrases` lists them; the evaluation file prints the first per chorale. Defined by spec 004 (004a2); in `core/errors.py` and `voicing/roles.py`.
