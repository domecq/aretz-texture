# ADR 0011: a hosted web application as the interface for musicians

Date: December 8, 2026 (written in the Project), added to the repository on December 30, 2026
Status: Proposed

## Context

The intended users are students of analysis and harmony, teachers, arrangers and conductors (architecture, section 1). Apart from a few exceptions, they are not technical users. Today the only interface is the command line, which assumes a working Python environment, uv and familiarity with a terminal. For most of the intended users that is a barrier large enough to stop them before they see a single reduction.

The architecture already lists a web interface as out of scope for the first version, planned with Verovio to render MusicXML in the browser (architecture, section 12). This ADR records the decision about which kind of interface the project aims for, so the core keeps the boundaries that interface will need. It does not schedule the work.

Three kinds of interface were considered. Installing Python is ruled out from the start as a requirement for the user (decided by Nico on December 8, 2026), which rules out the local web application.

## Decision

1. **The interface for musicians is a hosted web application.** The user opens a page, uploads a MusicXML file, chooses the options the analysis exposes (rhythmic mode, granularity level) and gets the reduction. Nothing is installed on the user's computer.
2. **The command line remains** as the interface for development, evaluation and technical users. It is not replaced.
3. **The web application is one more thin layer over the package**, like the command line. It calls the public functions of `aretz_texture`; no analysis, voicing or rendering logic lives in it. An import-linter contract will enforce that no subpackage imports the web layer, as the existing contract does for `cli`.
4. **The result is shown in the browser and offered for download.** A musician without notation software must be able to read the reduction on the page; the MusicXML stays available for those who want to open it in Sibelius, MuseScore or similar.

Framework, hosting provider, rendering library and the moment of implementation are not decided here. Each will be a later ADR or a spec.

## Rationale

* **No installation is the requirement that matters most.** A polished interface that still requires Python loses the same users as the command line.
* **A thin layer keeps the core independent of the interface.** The existing rule that nothing imports the command line already separates presentation from analysis (architecture, section 4: renderers consume cuts of the trees and never recompute analysis). The web layer follows the same rule, so adding it later is a local change.
* **Showing the result in the browser** closes the gap between producing a MusicXML file and a musician actually reading the reduction.
* **Keeping the command line** preserves the evaluation workflow and the reproducibility of the corpus runs, which do not depend on any interface.

## Consequences

* The project will have running costs (hosting, and LLM calls for the textual description) that a free tool must keep low. This is new: until now the project had none.
* Analysis may take long enough for large scores that it should run outside the web request, as a background job that the page waits for.
* Users will upload scores to a server. The default policy will be to process, return the result and delete the file, without keeping uploads.
* The public API of `aretz_texture` becomes a contract for two consumers (the command line and the web layer), which raises the cost of changing it.
* Input remains a barrier independent of the interface: students rarely have MusicXML files (journal, November 5, 2026). The interface does not solve this; OMR remains the planned answer (architecture, section 2).
* The MusicXML the tool writes must open correctly in the notation programs musicians use, not only read back in music21: the December 30, 2026 fixes (#52, #54) came from a file that read back correctly but opened wrongly in Sibelius.

## Open questions

* Framework for the web layer, and whether the page is rendered on the server or is a separate frontend that calls an API.
* Hosting provider and how the running costs are covered.
* Limits on use, especially for the LLM written description.
* Rendering library for the score in the browser (Verovio is the current candidate, per architecture section 12; its license and integration are to be checked when this is specified).
* Maximum score size and processing time per request.
* Whether the interface is in Spanish, English or both. The project language rule (architecture, section 2) covers code and documentation, not the text shown to users.
* Whether results can be shared by link, which conflicts with not keeping uploads.

## Alternatives considered

* **Command line as the only interface**: requires Python, uv and a terminal. Excludes most intended users.
* **Local web application** (a small server run on the user's computer, as with Streamlit or Gradio): quick to build, but still requires installing Python. Ruled out by the requirement in the context.
* **Packaged desktop application** (an installer with Python and music21 bundled): no server and no running costs, and the scores never leave the user's computer. Discarded for now because it needs builds and signing for each operating system and every update must be installed by the user; it remains possible later if hosting costs or privacy make it necessary.
