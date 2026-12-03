# H10: two source observations of one aggregate runner episode

Status: **under review; no approval recorded**. This package proposes an explicit
identity correction for game 824327, PA 13 (**H10A**), and a separately answerable
analytical use of its already adjudicated single (**H10B**). It does not execute
a repair or authorize a database rebuild. Either decision may be accepted
independently; H10B cannot operate on the ambiguous duplicate graph.

## H10A — physical-episode identity to decide

Treat these two records as observations of **one aggregate physical HOME-to-second
episode**, with distinct fielding-credit evidence, rather than two independent
HOME-to-second episodes. Preserve both source-record ICEs and their credit
evidence. Reuse the existing `/13/0` world-side bundle and repoint the second
record to it; remove only the redundant `/13/1` world assertions listed below.

This interpretation is supported by the same runner, same stable event, same
origin/destination and final base occupant, with no intervening return, second
entry or distinct motion described. It is nevertheless a new identity decision:
the current mapping mints one physical episode per source row. Approval must
explicitly accept the interpretation and the bounded correction. If the user
instead regards the rows as evidence of distinct physical episodes, their
actual separation remains unspecified and this case must stay unresolved.

The decision is limited retrospectively to this exact witness. A generic future
rule may group only the same complete observation pattern: identical participant,
stable event association, origin, destination, outcome and counts; distinct
credit annotations; a single corroborated final occupant; no contradictory
review, substitution, second entry or intervening movement. Equal row positions
or a matching label alone do not establish physical identity.

## Exact source facts

The retained response's `result.eventType` is **`single`**, not `field_error`.
Its result description is:

> Kyle Karros singles on a line drive to left fielder Daylen Lile. Kyle Karros to 2nd. Kyle Karros advances to 2nd, on a fielding error by left fielder Daylen Lile.

Both records have these exact movement and attribution fields:

```json
{
  "movement": {
    "originBase": null, "start": null, "end": "2B", "outBase": null,
    "isOut": false, "outNumber": null
  },
  "details": {
    "event": "Single", "eventType": "single", "movementReason": null,
    "runner": {"id": 691720, "fullName": "Kyle Karros"},
    "isScoringEvent": false, "rbi": false, "earned": false,
    "teamUnearned": false, "playIndex": 3
  }
}
```

The source credit structures differ:

| Original runner row | Credited person / position | Exact credit code |
| --- | --- | --- |
| 0 | Daylen Lile, 695734, LF | `f_fielding_error` |
| 1 | Daylen Lile, 695734, LF | `f_fielded_ball` |

The complete original rows, including provider links and nullable fields, are in
[source-evidence.json](source-evidence.json). Both join the delivered contact
event `7e45f0a0-d237-3e46-bf68-739b2863add0`; the PA ends with one out and
Kyle Karros explicitly on second. The following PA explicitly puts him out
while advancing from second toward third. The source's game-level totals
reconcile. Current C1 rejects the ambiguous double entry, after which later
base/out/half failures cascade from the missing active runner.

## Existing graph and exact proposed correction

All paths below have prefix
`https://baseballontology.org/data/game/824327/`.

| Retain existing entity | Retire redundant entity |
| --- | --- |
| `runner-act/movement/13/0` | `runner-act/movement/13/1` |
| `runner-episode/13/0` | `runner-episode/13/1` |
| `runner-resolution/reach/13/0` | `runner-resolution/reach/13/1` |
| `judgment/safe/13/0` | `judgment/safe/13/1` |
| `decision/safe/13/0` | `decision/safe/13/1` |

Both current Acts have the same Person 691720, persistent Baserunner Role,
PA and field. Each episode contains its respective Act and Safe resolution;
each Safe decision identifies the same second base at venue 19. The same
Batted Ball Play contains both resolutions. No admitted personal history
currently claims either episode.

The review-only files enumerate **30 exact removals and 5 exact additions**:

- [proposed-remove.nt](proposed-remove.nt): remove the duplicate bundle's 24
  outgoing statements, the contact whole's membership of its duplicate
  resolution, and the second record's five about-links to duplicate entities.
- [proposed-add.nt](proposed-add.nt): point that second record's five about-links
  at the existing retained bundle. Its type and `Single` text remain untouched.

Keep both `runner-record/13/0` and `runner-record/13/1` as distinct
`BaseballEventRecord` ICEs. The first record's existing links remain unchanged.
All predicates and classes already exist; there is no `owl:sameAs`, new object
property, invented intermediate base, new timestamp or duplicate replacement
Act. The identity-only correction changes the exact retained graph from 33,920
to 33,895 triples. Those numbers exclude any separately justified targeted
credit/history additions and are not an execution receipt.

The exact graph SHA-256 is
`2818719116ccd1b42314b7066263a0960d18b6690f686285266bd014f4826513`.
Raw source SHA-256 is
`975b4caeb152d21a3efcfa9739a28c55cac6c02d3046c22965ca291962ad3e3d`.
Paths, manifest hash, candidate identities and literal source rows are pinned
in the evidence file. A changed graph requires a newly reviewed inventory;
this is not permission to delete all similarly named nodes.

## Credit and H10A's metric limits

Preserve both original credit annotations and both source-record ICEs. This
correction removes **no currently asserted credit triple**. The current graph
has neither a separate Error Process nor a defensive fielding Act for this
contact; retaining raw credit evidence must not be described as having already
mapped those facts. Any completion must use the existing accepted secondary-error
and defensive-Act patterns, with their original record ownership and selectors,
rather than translating credit codes into new literals or predicates. Failure
of an existing selector remains a disclosed gap.

**Deduplication does not settle numeric positive attribution.** The aggregate
HOME-to-second observation combines a scored single with a fielding error.
The source does not provide a separate HOME-to-first observation followed by
first-to-second error movement. Do not invent those segments, assign the whole
advance to batting, or erase the hit because one annotation mentions an error.
The accepted Error/FC result exclusion does not apply simply by renaming this
official `single` result. Exact hit-versus-error progress remains unresolved
unless separately supported under an accepted attribution decision.

One physical episode would remove the duplicate-entry obstruction for C1 and
prevent double counting of physical episodes. It does not by itself establish
complete TFS, Offensive Reach, or all other metric inputs. The question is
therefore a concrete identity decision, not a promise that all metrics become
complete after this correction.

## H10B — independently adjudicated hit as a positive-existence witness

**Separately proposed analytical decision:** after H10A's identity correction
and the existing complete-history admission, an independently adjudicated
`SingleProcess` plus its exact batter's safely completed contact consequence
establishes **one positively helped batter history for Offensive Reach**, even
when the internal hit-versus-error distances are not separately represented.
This supplies positive existence, not a distance, step count or TFS weight.

This is a new analytical clarification for explicit ontologist review. M1's
[accepted error-step policy](../../archive/design-records/metric-error-step-credit/README.md)
requires separately credited positive support, not contact membership alone.
H10B proposes that the independent hit adjudication is sufficient support for
that existence claim in this bounded complete pattern. It does not silently
reinterpret M1 as already having approved this broader evidence route.

The required independent hit already exists in the exact retained RDF:

- `plate-appearance/13/result` is explicitly typed `SingleProcess`.
- `plate-appearance/13/judgment/result` is a `HitJudgmentAct`, realizes the
  source-owned official scorer's Role, follows the existing hit rule, and has
  output `plate-appearance/13/decision/result`.
- That output is a `HitDecisionICE` about the result. The result's existing
  `BaseballEventRecord` is about all three. Thus this is an adjudicated hit,
  not an inference from the narrative or a source label.
- The existing contact whole contains this result and the Safe resolutions.
  Its contact is preceded by the existing Swing Act realizing player 691720's
  Batter Role. The original decision identifies second base as the safe end.

The exact adjudication triples are retained in
`source-evidence.json.independentHitAdjudication`. H10B needs no new RDF term,
object property, source field or hit assertion.

All of the following conditions remain required:

1. Exactly one independently adjudicated official single, complete official PA
   credit, and an unambiguous actual contact batter matching that adjudication.
2. Exactly one admitted personal history for the counted batter episode,
   complete episode/resolution inventory and an unambiguous, safely completed
   contact consequence. Duplicate or conflicting physical identity remains
   excluded until corrected; safe endpoints alone do not qualify.
3. No terminal out in that same consequence, no conflicting result, and no
   unknown attribution of the claimed positive. A later out in a separately
   supported consequence retains its separate scope under M1.
4. No positive credit for an error-only/FC result, an error-only runner advance,
   independent running, or another runner merely sharing the contact play.
   Unknown other-runner credit still blocks the full PA Reach total.

For this witness the complete corrected PA inventory contains only Karros's
single safely completed contact episode. Its proposed Reach is therefore
**1**, counted once for the actual admitted history, regardless of the two
source records. Any separately added error annotation remains preserved and
adds no second positive history. For a broader PA, establishing this batter
history supplies only that one component until all other histories reconcile.

Numeric credited distance, the subdivision between hit and error, and TFS
remain withheld. This decision does not authorize a fabricated HOME-to-first
segment, allocation of all HOME-to-second progress to the hit, or new numeric
weights. Existing source and history requirements remain in their owning
layers; the analytical reader consumes the completed graph after H10A.

## Existing shape and owning execution

Reuse the accepted [runner episode pattern](../../archive/design-records/runner-continuity-boundary-projection/README.md)
and [error-step credit policy](../../archive/design-records/metric-error-step-credit/README.md).

```mermaid
flowchart LR
  R0[Source record 0] -->|is about — ont00001808| E[One Runner Resolution Episode]
  R1[Source record 1] -->|is about — ont00001808| E
  E -->|has occurrent part — BFO_0000117| A[One Baserunning Act]
  E -->|has occurrent part — BFO_0000117| S[One Safe resolution]
```

The source fields are already supplied. Runner/event/outcome fields establish
the proposed identity grouping; credit fields retain their distinct provenance.
The canonical `/13/0` choice retains an existing identity, not a newly minted
universal or source-derived relation. There is no additional acquisition scope.

After a named decision is recorded and pushed, implement the explicit identity
grouping in the owning context/RML/IRI policy and corresponding source SHACL.
NiFi must perform the exact reviewed correction against the bound game graph,
preserve both source records, and regenerate only that game's affected derived
index/admissions/results. Retained prior evidence remains available as
provenance; the superseded duplicate bundle cannot remain an authoritative
second physical episode. This lifecycle action includes bounded removal and
repointing and therefore requires this explicit authorization; additive-only
history repair cannot perform it truthfully.

If H10B is independently accepted, implement its bounded analytical reader and
focused regression after that accepted graph correction and history admission.
Reuse ordinary official-credit, contact and history bindings; keep distance-
dependent reducers and unknown other-runner contributions unchanged.
