# C4: use adjudicated placement as a metric base anchor

Status: draft for ontologist review. This proposes one analytical rule over
existing RDF, with no new terms, object properties, RML, source acquisition,
physical-location assertion, or graph rebuild.

## Decision needed

May an explicitly adjudicated extra-inning placement at second supply that
runner's **metric base of second** at a supported pre-consequence boundary,
with zero positive credit for placement, when the complete personal history
establishes that no intervening movement, correction, replacement, out, run,
or half-inning termination changed the state?

This is an additional metric assumption. [C2](../../archive/design-records/runner-continuity-boundary-projection/reviewed-design.md#c2-derive-a-metric-boundary-state-from-a-verified-history)
currently permits projection from a supported **Safe destination**.
[C3, question 4](../../archive/design-records/mlb-game-runner-boundary-anchors/README.md#competency-questions)
explicitly leaves metric boundary admission separate. The accepted
[placement decision](../../archive/design-records/extra-inning-placement-adjudication/README.md)
establishes the distinct adjudication and permits a zero-movement history;
its [review record](../../archive/design-records/extra-inning-placement-adjudication/review.json)
supersedes only C3's minimum-one-episode limitation. It does not already extend
C2's metric projection to a placement decision.

## Proposed rule and limits

1. Read the existing placement judgment, its placement-rule input, its
   output decision, and that decision's explicit aboutness to the same Person,
   personal history and second-base artifact. Require the history's same-game
   half-inning membership and the base's existing `2B` identifier. A generic
   decision about a Person and Base is insufficient.
2. Require the existing source-owned history and boundary checks to establish
   a complete history and the placement's order relative to the evaluation
   boundary and every intervening event. Membership or an IRI spelling alone
   cannot establish order. Overlapping observation bounds remain permissible
   only under the accepted reconciliation rules; uncertain order stays withheld.
3. Initialize the analytical base to second after the supported placement.
   Carry it only through a verified unchanged interval. Apply subsequent actual
   movements and terminal outcomes under existing C2 rules. Use the supported
   immediate pre-consequence state and actual end state, including independently
   identified stranded runners at the third out.
4. Placement itself contributes zero advancement, destruction, batting credit,
   independent-running credit or positive Empty Games contribution. Existing
   formulas may then use this base for opportunity denominators and erosion
   caused by subsequent supported consequences. Weights, attribution, official
   PA counts and rate eligibility remain unchanged.
5. Keep this analytical anchor separate from physical PA-start location
   admission. Do not create a Safe Process, location stasis, touch, movement,
   temporal endpoint or replacement time. An unmeasured interval is not proof
   of temporal order. Missing timing or completeness needed by the particular
   calculation still withholds that calculation.

Scope: existing promoted 2026 regular-season games containing the same accepted
placement pattern and satisfying these conditions. This is a generic query and
calculation rule, not permission to repair absent source facts. It does not
promise that every C3 exclusion becomes calculable.

## Existing pattern, not new RDF

```mermaid
flowchart LR
  H[Personal BFO Process] -->|BFO_0000117| J[Baseball Adjudication Act]
  H -->|BFO_0000057| P[Person]
  H -->|BFO_0000132| I[Half Inning]
  J -->|"ont00001921: has input"| R[Accepted extra-inning placement rule]
  J -->|ont00001986| D[Baseball Decision ICE]
  D -->|ont00001808| H
  D -->|ont00001808| P
  D -->|ont00001808| B[Second-base artifact]
```

This shows the existing RDF pattern. The accepted
[placement diagram](../../archive/design-records/extra-inning-placement-adjudication/mermaid.md)
mislabels `ont00001921` as prescription; it is **has input**. That edge does not
assert the distinct `ont00001920` prescription relation. C4 consumes the existing
placement-rule input without repairing or reinterpreting that edge. The proposed
metric base is a calculated value, not another edge in this diagram.
Queries supply Person/base/history from RDF; admission evidence
establishes conformance and completeness without supplying metric values from
raw JSON.

## Concrete retained witness

Game **823585**, top of the tenth, player **666152 (David Hamilton)**:

- The checked-in [source](../../data/raw/samples/2026-08-25/823585.json)
  has SHA-256 `9bc6c0423abeea6adee187b4299ce70573aff6b8e71e158c7a42118d84139699`.
  PA 74, event 1 explicitly places Hamilton at second with zero outs.
  PAs 74-77 contain two strikeouts, a walk and a field out, reaching three outs.
  Hamilton has no movement episode in this half.
- Current retained promotion `bd61584cfd524f5eae1054327575ee1b` has marker SHA-256
  `09f61e136cd7c5495855ab8db88b7ee6eca17a63264ff7fe8b9b75ad73a7975d`.
  Its authoritative RDF SHA-256 is
  `1415f8702e31de0435c3c1dd7d016a726ba652325163ae6e163604ac95370d60`;
  the retained file was hash-checked for this review on December 5, 2026.
  The promotion's original raw hash is
  `2775407806e16d0d6f7d0b29c610bbaa40c48776446362a571780f4c6a6407f7`;
  the checked-in response above is a distinct supporting witness, not relabeled
  as that original input.
- Under `https://baseballontology.org/data/game/823585/`, the existing judgment
  `placement/10/top/666152/judgment` outputs the corresponding `/decision`.
  That decision is about player 666152, venue 3289's `artifact/base/2B`, and
  `runner-trajectory/2d334455be495a34a7336214856babefcb4f3358b8f840208961d1b3e210642f`.
  The personal process contains the judgment, has Hamilton as participant and
  belongs to `inning/10/top`. Its interval exists without asserted endpoint
  instants. The placement rule is `data/rule/2026/extra-inning-placement`.

The proposed difference is that Hamilton can enter a supported metric state
at second without a fictitious Safe outcome. Approval alone does not certify
all four PA boundaries: the owning admission must still establish each one's
order and complete intervening history, including the zero-episode case.

| Existing evidence or field | Treatment |
| --- | --- |
| Placement judgment, decision, Person, history, rule and second-base artifact | Already supplied by authoritative RDF; reuse unchanged |
| Game, half, PA, base identifier and history identity | Existing identity/join evidence; no IRI-derived timing |
| Full history, placement order, review effects and termination | Existing admission obligations; missing evidence remains a gap |
| `runner_placed`, `base=2`, counts and observation bounds in the retained response | Already-ingested supporting evidence; no new mapping or SQL shortcut |
| Base value at the metric evaluation boundary | New deterministic analytical projection requested here |
| Physical location, touching, Safe judgment or credited advance from placement | Not asserted or inferred |
| Pinch-runner base transfer | Outside this decision |

## Pinch runners remain separate

C3 already ends the outgoing person's history and starts the incoming person's
history. The accepted placement judgment does not express a pinch-runner
replacement, and the current graph pattern supplies no separate replacement
decision connecting both persons and an assigned base. Do not infer transfer
from two history IRIs, temporal proximity, a later movement origin, or a raw
administrative base field. The existing outgoing-runner retirement and unknown
incoming-state bookkeeping remain valid. A supported ordinary movement may
resolve the incoming runner's state; otherwise that boundary stays withheld.

If accepted, implement this rule only in the existing source-owned admission,
SPARQL, derived calculation and serving components. NiFi performs affected
derived refreshes. No new pipeline lane or source-proof recovery is requested.
