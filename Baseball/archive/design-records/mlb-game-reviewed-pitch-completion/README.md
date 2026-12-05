# RV1: complete explicitly overturned pitch reviews

Status: accepted by Carter Beau Benson on December 5, 2026, before implementation.
See [the decision](user-decision.md). The accepted scope extends the [accepted M2 pitch-review pattern](../mlb-game-metric-mapping-completion/mapping-contract.md#m2-affirmed-pitch-reviews)
to explicit completed overturns. It does not change either review metric's
denominator or treat a mapped subset as a complete player record.

## Concrete evidence and requested decision

The retained game 822773 response contains the following distinct observations.
Its original bytes remain at
[`data/raw/samples/2026-08-25/822773.json`](../../../data/raw/samples/2026-08-25/822773.json),
SHA-256 `fa98482cc0ddb8760e77864cd7225ecac498ba8ee86b5a7bfcb8a1753483353d`.
The checked-in [review inventory](../../../benchmarks/metrics/defensive-paq21-adapters-2026-09-16/review-inventory.json)
records their exact source pointers.

| Observation | Existing evidence | Current defect / boundary |
| --- | --- | --- |
| PA 40, event 0, pitch `97ecd7ea-ec47-31af-a5fd-fcb3c0d8ac9d` | Completed explicit overturn; operative Ball; actual batter Myles Straw (`664702`) | M2's affirmation-only selection omits the review. The later flyout does not erase this earlier review. |
| PA 71, event 0, pitch `89aa22eb-c486-3ed7-b43c-2dd82469d059` | Completed explicit overturn; operative Ball; actual batter Jesus Sanchez (`660821`) | Same generic omission. The later HBP is a separate outcome. |
| PA 15, terminal pitch `bd0c549f-a5ca-3da7-a2e5-cd181bd3e484` | Legacy review and reversal already in RDF; its event record identifies this pitch; actual batter Carter Jensen (`695600`) | The existing query unnecessarily requires M2's shared-motion links before reading that exact pitch. The named catcher is the challenger, not the affected batter. This is an independent query repair. |
| PA 11, event 2, pitch `c1415c68-c1f4-30b5-b950-81acdc526025` | Completed review attached to a foul; provider token `MO` | Neither `isPitch=true` nor the final Foul call identifies the reviewed proposition. Preserve this unresolved observation in the census; RV1 does not guess its subject or mechanism. |

The current promotion additionally retains a later source inventory, SHA-256
`df5147f3e0d025a958f8ad838af20fc8d46af0a1f9115092c28242351bf9fb0d`,
bound to source `5fdf1eb45417c234dee4c6e141695dcd495b344968113003a239ebc2b07b1f39`.
It has seven observations, adding an explicit upheld umpire tag review in
PA 83. The December 5 prepared graph evidence contains four review acts:
the PA 15/83 reviews and affirmed pitch reviews in PA 28/61. This is a
demonstrated selection gap; the older six-observation capture is not relabeled
as the current complete census.

**RV1 decision:** extend M2's reviewed-pitch identity policy to an explicit,
completed overturned called-pitch review. Reuse the existing operative
Ball/Strike judgment, decision and counted process. Represent a separate
original judgment and generic original decision, and an explicit overturning
disposition. Do not infer the original Ball/Strike content by negating the
final call. Reconcile a PA narrative and event observation of the same review
to one identity; do not combine a distinct runner review with the pitch review.

For future games, the generic selector requires the stable unique pitch ID,
an explicit completed review with boolean overturn status, a reconciled
operative called Ball/Strike, and supported pitch/PA identity. Conflicting or
ambiguous review correspondence remains unresolved. Provider tokens alone do
not establish the review mechanism.

## Source-independent pattern and identity

```mermaid
flowchart LR
  O[Original Baseball Institutional Process] -->|has occurrent part| J[Reviewed On-Field Umpire Judgment Act]
  J -->|has output| D[Reviewed On-Field Baseball Decision ICE: content unspecified]
  J -->|precedes| A[Baseball Replay Review Act: existing operative Ball or Strike Judgment]
  A -->|has input| D
  A -->|has output| V[Existing operative Ball or Strike Decision ICE]
  A -->|has output| S[Overturning Baseball Replay Review Disposition ICE]
  C[Existing counted Ball or Strike Process] -->|has occurrent part| A
  D -->|is about| O
  D -->|is about| M[Existing Pitch Ball Motion Process]
  V -->|is about| C
  V -->|is about| M
  S -->|is about| D
  S -->|is about| V
  E[Baseball Replay Review Event Record] -->|is about| A
  E -->|is about| D
  E -->|is about| V
  E -->|is about| S
  E -->|is about| P[Existing Pitch Act]
  P -->|precedes| M
```

The original judgment is not given a Ball/Strike subclass or corresponding
specific rule input without its original content. The operative judgment keeps
its supported final content. Use the existing generic review class and
overturning disposition; do not introduce a class for a source token or invent
a Ball-to-Strike subtype when the original content is unknown.

The M2 identity rule remains explicit: the existing operative judgment denotes
the review judgment in a selected case, not both the initial and review acts.
The original judgment precedes that completed reconsideration. Do not assign
the review the pitch's exact timestamps or make it part of the Pitch Act.
Do not copy the original umpire's agency or role realization to the review.

Retrospective repair must therefore inspect the selected judgment's existing
agency assertions. The proposed scope permits only the same on-field-umpire
agency/role transfer required by M2: preserve that evidence on the separate
original judgment and remove it from the reidentified operative review where
no independent review-agent evidence supports it. Retain exact additions and
removals in the owning targeted transaction. Preserve all other RDF, counted
processes, player identities and raw source bytes. This is not an additive-only
claim and does not authorize replacement of a game graph.

For the two retained 822773 witnesses, the exact removal inventory is four
triples. In this table `J` is
`data/game/822773/judgment/ball/{pitchId}` under
`https://baseballontology.org/`:

| Pitch ID | Predicate removed from J | Existing object preserved on its distinct original judgment |
| --- | --- | --- |
| `97ecd7ea-ec47-31af-a5fd-fcb3c0d8ac9d` | `obo:BFO_0000057` (has participant) | `data/person/547380` |
| `97ecd7ea-ec47-31af-a5fd-fcb3c0d8ac9d` | `obo:BFO_0000055` (realizes) | `data/person/547380/role/umpire` |
| `89aa22eb-c486-3ed7-b43c-2dd82469d059` | `obo:BFO_0000057` (has participant) | `data/person/547380` |
| `89aa22eb-c486-3ed7-b43c-2dd82469d059` | `obo:BFO_0000055` (realizes) | `data/person/547380/role/umpire` |

No `cco:ont00001833` (has agent) triple exists on either witnessed operative
judgment. For another otherwise matching retained case, the same scoped
transfer may include that predicate only when it identifies the independently
supported original on-field umpire. Do not transfer an arbitrary participant,
remove independently supported review agency, reidentify the final Ball Call
Act, or remove any counted-process, decision-output or pitch link. The original
judgment uses M2's `review/pitch/{pitchId}/judgment/on-field` identity unless a
reconciled existing PA review already provides its canonical identity.

## Field selection and execution scope

| Source field or fact | Classification | Use |
| --- | --- | --- |
| PA and event `reviewDetails` / `hasReview` | Already supplied; mapping coverage debt | Complete observation census, explicit disposition and duplicate reconciliation |
| `playId`, `actionPlayId`, event/PA indexes | Identity/join only | Match the particular reviewed pitch and distinguish a separate runner review |
| Final call and ball/strike flags | Already supplied | Operative content only; no invented original content |
| `reviewDetails.player`, team, `reviewType` | Already supplied, interpretation bounded | Preserve source evidence; not a replacement for affected-player attribution or mechanism proof |
| Actual Batter Acts and Roles, pitch/PA links | Already represented | Read the actual affected batter; multiple unresolved batting stints stay unassigned |
| Final challenge totals | Already supplied | Corroboration only; not a decision-time eligibility population |
| Technical ABS availability at each decision | Unresolved in the inspected source | Do not silently assume continuous operation |

Acceptance would cover this generic future selection and bounded retrospective
completion for matching 2026 regular-season records using retained verified
inputs only. It authorizes no acquisition, new terms, object properties or
database rebuild. NiFi owns the existing source SHACL and repair transaction,
followed by the independent review-family query and prepared SQL refresh.
Only that family's derived evidence needs to change; offense and defense do
not depend on review-population completion.

## What this closes, and what it cannot establish

RV1 removes the demonstrated affirmation-only selection bias. The complete
source observation census must still account for unresolved records such as
PA 11, distinguish traditional replay from ball/strike challenges, and retain
unknown affected-player scope. Complete individual records may be served under
the accepted range policy; an omitted review must not silently disappear from
an affected player's denominator. No minimum appearance threshold is proposed.

Review Dependence requires **all legally review-eligible decisions**, including
never-reviewed decisions. MLB's official definition requires an adverse called
pitch, remaining challenge capacity, and applicable operation; it excludes
position-player pitching and technical outages. The inspected final counters
cannot alone establish those conditions for every prior pitch.
[MLB ABS metric documentation](https://baseballsavant.mlb.com/abs-metrics-documentation).

MLB documents two starting challenges, retention after success, and a challenge
award in an extra inning when none remain. Those rules support reconstruction
only after a complete ordered challenge history and the operational exceptions
are established.
[MLB's adoption announcement](https://img.mlbstatic.com/opprops-images/image/upload/opprops/jgdgj1bak2bgiskwpdnm.pdf).

RV1 does not approve replacing legal eligibility with all called pitches,
reviewed pitches only, or an assumption that unreported outages never occur.
That denominator needs authoritative decision-time evidence, or an explicitly
different public product reviewed separately. It cannot be repaired by a SQL
join or by changing missing values to zero.
