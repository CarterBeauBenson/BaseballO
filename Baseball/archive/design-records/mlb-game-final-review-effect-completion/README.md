# H8: finish three reconciled runner-review selections

Status: **accepted December 3, 2026**. The user explicitly approved H8A–C. This record preserves the reviewed scope; implementation and NiFi execution follow in separate changes.

Approve three bounded source-selection corrections and targeted additions of
the **eight missing personal histories** inventoried here. They concern exactly
games **823071, 823331 and 824507**, using their verified retained inputs.
Future games would use the same generic corrections. No new classes, object
properties, identity rules, timestamp policy, source acquisition, whole-game
replacement or database rebuild is proposed.

## Three decisions in this named scope

| Category | Verified source witness and current exclusion | Proposed correction |
| --- | --- | --- |
| **H8A: final swinging strike after an HBP review** | 823071, PA 6, event 3. Completed overturned `MI` review; final call `S`, count 2–1 to 2–2, unchanged one out, no movement at that event. The final PA is a walk. The HBP-review whitelist includes foul-tip `O` but omits `S`. | Add `S` to the existing `MI`/`NI` final count selection. Retain all current completion, unique pitch identity, explicit ball/strike flags, no-contact/no-movement and count checks. |
| **H8B: upheld first-base pickoff with no movement** | 823331, PA 18, event 3. Catcher pickoff attempt at first, completed upheld `MF` review, count remains 1–2 with one out, no corresponding runner row. Its `actionPlayId` uniquely identifies the prior pitch. The helper currently allows only tag-review codes `MA`/`NA`. | Also admit upheld `MF`/`NF` first-base reviews only with base code `1`, no movement, unchanged counts and the existing unique play-ID or catcher action/pitch association. Do not create a Safe Judgment or a review-subject assertion. |
| **H8C: an upheld additional “other” disposition** | 824507, PA 29. Completed upheld `MS` stadium-boundary review has one additional completed upheld `MX` review. The final description explicitly says both were upheld. Final single/error movement and scoring rows reconcile; the category table lacks `other`. | Recognize an additional `MX`/`NX` “other” disposition only when upheld and attached to an otherwise recognized completed review. Require the exact completed disposition/narrative agreement and full final-effect reconciliation. Standalone or overturned “other” reviews remain unsupported. |

These failures do **not** concern a missing original call. The existing helpers
already select final operative effects without inventing one. They are narrow
category omissions. [The accepted metric policy](../../../serving/METRIC-SUITE.md)
permits a supported final operative outcome for ordinary trajectory scoring;
it does not infer source admission or populate review-dependent calculations.
[H4](../mlb-game-runner-review-completion/README.md)
accepted the specific `O` completion and catcher-out identity correction, not
these three additional selections. H8 names them explicitly.

## Exact retained evidence and addition inventory

[source-evidence.json](source-evidence.json) includes the exact source/owner
hashes, the relevant original review/event fields, complete added histories
and every episode membership. Source paths are relative to the runtime state
root, normally `%LOCALAPPDATA%/BaseballO/state`.

| Game | Verified retained source SHA-256 | Histories before → after |
| --- | --- | --- |
| 823071 | `3ff3e002a8ad0d3d8ed3b35720564e32b10ad46fb8ad5f38adb237821a6f5eab` | 27 → 29 |
| 823331 | `502b865cd1a7a6299727402710a82447dbb5350ca7044cde1a928ad055ecf6f1` | 30 → 34 |
| 824507 | `179a906d1d8ee38c11f7975b34dd34f413c58b6beac81f710f0dcb6db962335f` | 30 → 32 |

| Game | Runner | Existing selected episode coordinates (PA/row) |
| --- | --- | --- |
| 823071 | 671056 | 6/0, 7/1, 7/2 |
| 823071 | 676475 | 7/0, 8/1 |
| 823331 | 664728 | 17/0, 19/1, 20/1, 20/2 |
| 823331 | 672580 | 21/0, 21/3 |
| 823331 | 686469 | 20/0, 21/1, 21/2 |
| 823331 | 677951 | 19/0, 20/3, 21/4 |
| 824507 | 668715 | 28/0, 29/2, 29/3 |
| 824507 | 553993 | 29/0, 29/1 |

The [review-only selection patch](selection.patch) was evaluated in memory on
only these three retained responses. All original source totals reconcile.
Every prior selected history key is preserved; only the eight inventoried
histories become selectable, adding 22 existing episode memberships. Their
original entry/termination anchors, timestamps and lifetime serialization stay
unchanged. No RML, SHACL, promotion or runtime repair job was run for this
review; these selection counts are not yet populated metric results.

## Preserved requirements and execution limits

- Full source totals, operative runner effects, event identity/collisions,
  replacement chains, outs, scoring, half boundaries and observed clock checks
  remain mandatory. Accepting a review category alone cannot select a history.
- H8C only accounts for an explicitly upheld additional disposition. It does
  not guess the subject of “other”, assign a review mechanism or original call,
  assert review eligibility, or calculate review dependence. The terminal
  runner rows must independently support the ordinary final outcomes.
- Preserve all original bytes and proof outcomes. Retain prior valid producer
  provenance through the existing exact compatibility mechanism; update only
  the context/freeze/history-owner pins required for this named correction.
- Use the existing NiFi history repair owner, accepted personal-history RML
  and unchanged source SHACL. Add only the eight selected histories and their
  necessary existing dependencies. Preserve unrelated RDF and all existing
  node identities; no direct manual triple insertion or full-game rerun.
- Uninspected historical games are outside this targeted execution inventory.
  No new fetch, broader retrospective selector case, missing-clock relaxation
  or unrelated source repair is implied. Current admitted source processing
  may use the same generic correction for future games.

## Field selection and existing pattern

| Source fields or evidence | Classification and use |
| --- | --- |
| Review completion/overturn flags, type codes and explicit final narrative | Already supplied; reconcile only the final effect described above |
| Final pitch code, ball/strike flags, count and absence of matching movement rows | Already supplied; prove a supported no-movement count or pickoff effect |
| Stable pitch/play IDs and catcher `actionPlayId` association | Identity/join-only; retain accepted C3 collision and association checks |
| Final runner rows, scoring/outs, substitutions, original clocks and full totals | Already supplied; existing complete-history reconciliation remains required |
| Personal lifetime keys and episode allocation | Deterministically derived by unchanged accepted C1/C3 identity rules |
| Original call, “other” review subject and review-eligible opportunity | Unresolved; not inferred or mapped by H8 |

The diagram repeats [H4's existing C1/C3 pattern](../mlb-game-runner-review-completion/source-independent-mermaid.md):

```mermaid
flowchart LR
  History[Personal Process] -->|BFO_0000057 has participant| Person[Person]
  History -->|BFO_0000132 occurrent part of| Half[Half Inning]
  History -->|BFO_0000199 occupies temporal region| Interval[Supported Temporal Interval]
  History -->|BFO_0000117 has occurrent part| Episode[Runner Resolution Episode]
  Episode -->|BFO_0000117 has occurrent part| Running[Baserunning Act]
  Episode -->|BFO_0000117 has occurrent part| Resolution[Runner Resolution Process]
```

A review or associated pitch does not become a part of the runner's personal
history merely because it supplies reconciliation evidence. No new review
individuals, temporal relations, vocabulary or world-side pattern are proposed.
