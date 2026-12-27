"""Properties of roles, percussion and supporting notes: section 6 and criterion 30 of spec 004."""

import random
from fractions import Fraction

from hypothesis import example, given, settings
from hypothesis import strategies as st
from hypothesis.strategies import DrawFn
from tests.analysis.ensemble_scores import ensemble
from tests.analysis.harmony_scores import line

from aretz_texture.analysis.harmonic_segmentation import segment_harmony
from aretz_texture.analysis.metric_grid import tactus_spans
from aretz_texture.analysis.settings import NonChordToneSettings, TexturalAnalysisSettings
from aretz_texture.analysis.sounding_notes import sounding_notes
from aretz_texture.analysis.texture import analyze_texture
from aretz_texture.core.harmony import HarmonicWindow
from aretz_texture.core.score import Score
from aretz_texture.core.texture import TimeSpan

VOICES = (("Soprano", 5), ("Alto", 4), ("Tenor", 3), ("Bass", 3))
TIMPANI_OCTAVE = 1  # no other part reaches it, so its pitches can be told apart
BEATS = 8
EXAMPLES = settings(max_examples=60, deadline=None)

type Notes = list[tuple[str | None, Fraction]]
QUARTER, HALF_BEAT = Fraction(1), Fraction(1, 2)
# Found by hypothesis on main: two planes of one register, in a phrase of three planes, traded
# the inner line and the bass with the order of the parts.
TIED_REGISTERS: list[tuple[str, Notes]] = [
    (
        "Soprano",
        [
            ("A5", HALF_BEAT),
            ("D5", HALF_BEAT),
            (None, QUARTER),
            (None, QUARTER),
            ("E5", HALF_BEAT),
            (None, HALF_BEAT),
            (None, HALF_BEAT),
            ("F5", HALF_BEAT),
            (None, QUARTER),
            ("G5", QUARTER),
            (None, HALF_BEAT),
            ("A5", HALF_BEAT),
        ],
    ),
    (
        "Alto",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            ("C4", HALF_BEAT),
            ("C4", HALF_BEAT),
            ("D4", HALF_BEAT),
            ("B4", HALF_BEAT),
            ("B4", QUARTER),
        ],
    ),
    (
        "Tenor",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
        ],
    ),
    (
        "Bass",
        [
            ("A3", HALF_BEAT),
            ("D3", HALF_BEAT),
            (None, QUARTER),
            (None, QUARTER),
            ("E3", HALF_BEAT),
            (None, HALF_BEAT),
            (None, HALF_BEAT),
            ("F3", HALF_BEAT),
            (None, QUARTER),
            ("G3", QUARTER),
            (None, HALF_BEAT),
            ("A3", HALF_BEAT),
        ],
    ),
    (
        "Violin",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
        ],
    ),
]
# Found by hypothesis on main: a flute doubling the tenor's A, the root of the chord there, was
# read as a suspension and added the pitch class of its resolution.
DOUBLED_CHORD_MEMBER: list[tuple[str, Notes]] = [
    (
        "Soprano",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
        ],
    ),
    (
        "Alto",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
        ],
    ),
    (
        "Tenor",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            ("A3", QUARTER),
            ("A3", HALF_BEAT),
            ("G3", HALF_BEAT),
            (None, QUARTER),
        ],
    ),
    (
        "Bass",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            ("C3", QUARTER),
            ("C3", QUARTER),
        ],
    ),
    (
        "Violin",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            ("E2", QUARTER),
            ("C2", QUARTER),
        ],
    ),
    (
        "Horn",
        [
            ("C5", QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            (None, QUARTER),
            ("C2", QUARTER),
            (None, QUARTER),
            ("C2", QUARTER),
        ],
    ),
]


@st.composite
def _melody(draw: DrawFn, octave: int) -> Notes:
    """Return two bars of 4/4 in quarters and pairs of eighths, with rests."""
    pitches = st.sampled_from(["C", "D", "E", "F", "G", "A", "B"]).map(lambda s: f"{s}{octave}")
    notes: Notes = []
    for _ in range(BEATS):
        values = draw(st.sampled_from([(Fraction(1),), (Fraction(1, 2), Fraction(1, 2))]))
        notes += [(draw(st.none() | pitches), value) for value in values]
    return notes


@st.composite
def named_ensembles(draw: DrawFn) -> list[tuple[str, Notes]]:
    """Return the parts of a choir with one to three instruments, as (name, notes)."""
    parts = [(name, draw(_melody(octave))) for name, octave in VOICES]
    names = draw(
        st.lists(st.sampled_from(["Violin", "Horn", "Oboe"]), min_size=1, max_size=3, unique=True)
    )
    parts += [(name, draw(_melody(draw(st.integers(2, 6))))) for name in names]
    # Every part attacks on the first beat, so each one gives a plane.
    return [
        (
            name,
            [
                (pitch or f"C{VOICES[0][1]}", value) if i == 0 else (pitch, value)
                for i, (pitch, value) in enumerate(notes)
            ],
        )
        for name, notes in parts
    ]


def score_from(parts: list[tuple[str, Notes]]) -> Score:
    return ensemble(*((name, line(*notes)) for name, notes in parts))


def windows_of(score: Score, settings_: NonChordToneSettings | None = None) -> list[HarmonicWindow]:
    texture = analyze_texture(score, TexturalAnalysisSettings())
    return list(segment_harmony(score, texture, settings_ or NonChordToneSettings()))


@EXAMPLES
@given(named_ensembles(), _melody(TIMPANI_OCTAVE))
def test_a_timpani_note_is_never_a_chord_tone_a_plane_note_or_a_window_of_its_own(
    parts: list[tuple[str, Notes]], drums: Notes
) -> None:
    score = score_from([*parts, ("Timpani", drums)])
    texture = analyze_texture(score, TexturalAnalysisSettings())
    if len(texture.phrases[0].roles.planes) <= len(VOICES):
        return

    windows = windows_of(score)

    heard = [pitch for window in windows for pitch in window.chord_tones]
    heard += [note.pitch for window in windows for note in window.plane_notes]
    assert TIMPANI_OCTAVE not in {pitch.octave for pitch in heard}
    whole = TimeSpan(onset=Fraction(0), end=score.end())
    others = [
        note
        for leaf in texture.phrases[0].configuration.leaves()
        for stream in leaf.streams
        if stream.part_name != "Timpani"
        for note in sounding_notes(score, stream, whole)
    ]
    instants = {note.onset for note in others} | {note.end for note in others}
    instants |= {span.onset for span in tactus_spans(score, whole)}
    assert {window.span.onset for window in windows} <= instants


@EXAMPLES
@given(named_ensembles())
def test_raising_the_shortest_duration_never_makes_a_note_count(
    parts: list[tuple[str, Notes]],
) -> None:
    score = score_from(parts)

    def removed(minimum: Fraction) -> set[tuple[str, Fraction]]:
        chosen = NonChordToneSettings(minimum_supporting_chord_tone_duration=minimum)
        return {
            (tone.note.stream.label() + str(tone.note.onset), tone.from_onset)
            for window in windows_of(score, chosen)
            for tone in window.non_chord_tones
        }

    assert len(removed(Fraction(1, 2))) <= len(removed(Fraction(1)))


@example(DOUBLED_CHORD_MEMBER, 2)
@EXAMPLES
@given(named_ensembles(), st.integers(0, 3))
def test_an_octave_doubling_of_a_voice_adds_no_pitch_class(
    parts: list[tuple[str, Notes]], voice: int
) -> None:
    doubled = [
        (pitch and f"{pitch[:-1]}{int(pitch[-1]) + 1}", value) for pitch, value in parts[voice][1]
    ]
    plain, thicker = score_from(parts), score_from([*parts, ("Flute", doubled)])

    def classes(score: Score) -> list[set[int]]:
        windows = windows_of(score)
        return [
            {
                pitch.pitch_class()
                for window in windows
                if window.span.onset <= beat < window.span.end
                for pitch in window.chord_tones
            }
            for beat in range(BEATS)
        ]

    def kept(score: Score) -> set[str | None]:
        roles = analyze_texture(score, TexturalAnalysisSettings()).phrases[0].roles
        return {stream.part_name for plane in roles.planes for stream in plane.kept_streams}

    # A new part may move the bass to another instrument, whose notes then count in full; the
    # property is about the counting of notes, so it holds where the same streams are kept.
    planes = analyze_texture(plain, TexturalAnalysisSettings()).phrases[0].roles.planes
    if len(planes) > 4 and kept(plain) == kept(thicker):
        assert all(
            after <= before for before, after in zip(classes(plain), classes(thicker), strict=True)
        )


@example(TIED_REGISTERS, random.Random(0))
@EXAMPLES
@given(named_ensembles(), st.randoms(use_true_random=False))
def test_the_order_of_parts_with_distinct_names_changes_no_role_and_no_chord_tone(
    parts: list[tuple[str, Notes]], random: object
) -> None:
    shuffled = list(parts)
    random.shuffle(shuffled)  # pyright: ignore[reportAttributeAccessIssue]

    def summary(score: Score) -> object:
        texture = analyze_texture(score, TexturalAnalysisSettings())
        roles = [
            sorted(
                (stream.part_name or "", plane.role)
                for plane, leaf in zip(
                    phrase.roles.planes, phrase.configuration.leaves(), strict=True
                )
                for stream in leaf.streams
            )
            for phrase in texture.phrases
        ]
        return roles, [(window.span, window.chord_tones) for window in windows_of(score)]

    assert summary(score_from(shuffled)) == summary(score_from(parts))
