# EG4N: distinguish an initial lineup change from an actual-batter replacement

Status: **accepted**, December 3, 2026. The user explicitly answered
**Approve EG4N**. This decision is published separately before implementation. It proposes no ontology term, object property,
identity, new attribution rule or pipeline. It clarifies one selection boundary
in the already accepted official-PA scoring pattern.

## Accepted named clarification

**Accepted EG4N:** when a fully reconciled initial PH prefix occurs at an
untouched 0-0 count, may official-credit selection ignore only its outgoing
players who never actually participate in that PA, then require exactly one
replacement between two actual batters? An accepted automatic count award may
establish participation and the inherited count without a delivered pitch.
Apply this generic selection and the targeted repair of **822918 / PA 48**
through the existing official-PA pattern and dependencies. Genuine repeated
actual-batter chains remain withheld.

The [EG4 decision](../../../archive/design-records/mlb-game-official-pa-credit/README.md)
says repeated or ambiguous replacement chains remain withheld. Its current
implementation counts every PH roster-change record before distinguishing
actual participants. The clarification specifies whether an untouched initial
lineup change belongs to that exclusion. It does not change who receives an
ordinary completed result or the two-strike strikeout exception.

## Exact witness and current refusal

Retained full response, relative to the runtime state root:
`pipeline/quarantine/mlb-game/822918/ebb2346d63f34dc1bd590b52a352bded/input.json`.
SHA-256: `c139ec36753fb8d41974ef3106f3d629e7abf2ed14d79cfa74252a4d35971756`.
The selected source excerpts and diagnostic results are in [evidence.json](evidence.json).
Those excerpts are review evidence, never reconstructed ingestion inputs.

| Event | Explicit observation | Accepted distinction |
| --- | --- | --- |
| 0 | Dominic Canzone (686527) is replaced by Victor Robles (645302), PH, count 0-0, two outs; no earlier event | Initial lineup change; Canzone has no actual batting participation in this PA |
| 1 | `AC`, `type=no_pitch`, `isPitch=false`; batter timer violation identifies Robles; count becomes 0-1 | An awarded Strike Process, not a Pitch Act; Robles's participation remains separate |
| 2-3 | On-field delay and pitching change preserve 0-1 and two outs | Administrative records do not transfer batting or supply another actual batter |
| 4 | Robles is replaced by J.P. Crawford (641487), PH, count 0-1 | The one replacement between the two actual batters |
| 5-7 | Crawford receives three real pitches and flies out; final count 1-2, three outs | Crawford performs the terminal batting; the unchanged ordinary-result rule supplies his official PA |

The automatic-strike play ID is
`ba29a802-6edc-41ba-95cd-99ff5c48a55d`. The actual-participation reconciler
already returns Robles's existing person-specific Batter Act with no delivered
pitch IDs, and Crawford's existing Batter Act with these three pitch IDs:
`916aad19-41cc-32a6-a521-2b387af740ce`,
`336a9690-5345-310e-ba4d-5252902c8d09`, and
`d4d0838f-35d9-378d-aa9e-b4389a950485`. It returns no Canzone Batter Act for
this turn. Source membership is consistent and the existing review reconciler
reports no unresolved review.

The retained response's original official totals are:

| Player | Game PA total | Supported game turns |
| --- | ---: | --- |
| Canzone | 2 | PAs 10 and 31; neither is this substituted turn |
| Robles | 0 | Actual participation in PA 48 does not independently create official credit |
| Crawford | 1 | PA 48, the completed flyout |

Both teams report 31 PAs. These totals remain independent constraints; they
are not copied into serving results as a substitute for the graph's credit
decision. `official_pa_assignment()` currently returns `None` at its initial
`len(changes) != 1` condition, despite exactly two reconciled actual batters.
The B1 census consequently retains `OFFENSIVE_REPLACEMENT_WITHIN_TURN` for
events 0 and 4 and creates no official-credit selection for this turn.

The existing promoted source revision is distinct from this retained witness.
The recorded promotion SHA is
`67a2726496d63a90611ed32db39aec2b3b7dbdde72b0ee9bbb3491981f8d7008`;
its raw-source SHA is
`ba4810231a70934705d1d96ccc02fdc5e28f0a37ade9b6c9bccf0030916150cf`.
Neither hash may be relabeled. The additive owner must reconcile the selected
existing PA/person/act identities against the current promoted graph.

## Accepted generic selection

1. First require the existing complete source, roster, operative-review,
   actual-participation and substitution-chain reconciliation. Preserve all
   actual Batter Acts, pitch assignments and source event indexes.
2. Ignore only an initial PH prefix before every delivered pitch, automatic
   count award or runner movement. Every removed change has explicit linked
   incoming/outgoing identities, an unchanged 0-0 count and out count, and no
   score, out or unresolved review. Any intervening administrative record must
   already be supported as neutral by the existing source owner. Each removed
   outgoing person must be absent from the PA's actual-participation set; the
   prefix must end at the first actual batter. Do not infer nonparticipation
   merely from zero official PAs.
3. After that normalization, require exactly two actual batters and exactly
   one explicit PH transition between them, ending at the final matchup batter.
   Preserve the existing count-at-replacement checks, completed-result rule,
   independent official totals and same-team roster requirements. An already
   accepted no-pitch Ball/Strike award can supply the operative inherited count;
   it never becomes a delivered pitch.
4. Apply EG4's unchanged assignment rule. Preserve the outgoing batter's credit
   for a completed strikeout only under its accepted two-strike condition;
   otherwise assign the completed result to the supported substitute. For this
   0-1 flyout, the credited person is Crawford.
5. Withhold true repeated actual-batter transitions, re-entry, a changed count
   inside the allegedly untouched prefix, an earlier outgoing participant,
   missing or conflicting identities, unsupported awards/reviews or mismatched
   official totals. Normalization must not erase the evidence of a refusal.

These conditions are generic; game/player IDs delimit retrospective execution,
not the prospective selector. The proposal does not authorize credit for a
genuinely ambiguous chain or a missing observation.

## Existing meanings and field inventory

- [Q4 actual batting participation](../../../archive/design-records/substituted-batter-participation/README.md):
  an initial lineup replacement alone creates no outgoing Batter Act, while
  actual batters retain separate acts and persistent roles.
- [Q5 automatic count awards](../../../archive/design-records/automatic-count-awards/README.md):
  an evidenced non-pitch award changes the count without creating a Pitch Act.
- [EG4 official PA credit](../../../archive/design-records/mlb-game-official-pa-credit/README.md):
  actual participation and official credit are separate; credit uses the existing
  scoring-judgment/decision pattern and independent totals.

| Existing field/evidence | Classification | Use |
| --- | --- | --- |
| Game, PA, player IDs and original event indexes | Identity/join-only | Preserve existing referents and source associations |
| PH/PR classification, incoming/outgoing IDs, count and reviewed boundaries | Already supplied; selection coverage debt | Distinguish an untouched lineup prefix from an actual-batter transition |
| Actual-participation rows and assigned pitch IDs | Deterministically derived by accepted Q4 | Identify the two actual batters without inferring an act from a roster change |
| Explicit AC call, no-pitch flags, violation identity and count increment | Already supplied under Q5 | Preserve the awarded strike and zero delivered pitches for that event |
| Final operative result and per-person/team PA totals | Already supplied; independent reconciliation | Existing official-credit selection and count constraints |
| Unobserved acts, scorer identity, exact judgment time or ambiguous replacement | Unresolved/outside scope | No invented entity, credit or timestamp |

The source-independent pattern is unchanged from EG4:

```mermaid
flowchart LR
  Judgment[Scoring Judgment Act] -->|ont00001921 prescribed by| Rule[Existing official PA assignment rule]
  Judgment -->|ont00001986 has output| Decision[Baseball Decision ICE]
  Decision -->|ont00001808 is about| PA[Plate Appearance]
  Decision -->|ont00001808 is about| Person[Credited Person]
  Record[Baseball Event Record] -->|ont00001808 is about| Judgment
  Record -->|ont00001808 is about| Decision
  PA -->|BFO_0000117 has part| Earlier[Earlier actual Batter Act]
  PA -->|BFO_0000117 has part| Later[Later actual Batter Act]
```

## Execution after publishing this named acceptance

Publish the accepted EG4N decision separately before implementation. Apply the
generic normalization in the existing official-credit selector, with the
ordinary B1/individual-reader alignment needed to consume its exact result.
Update only the matching context/semantic-freeze pins and proof compatibility
references, preserving unrelated pins, original proof hashes and outcomes.
No new governance gate or semantic framework is proposed.

NiFi may add only the missing official-PA credit pattern for 822918 / PA 48
through the existing `OfficialPAJudgmentMap`, `OfficialPADecisionMap`,
`OfficialPARecordMap` and `OfficialPARuleMap`, with their existing dependencies
and owning SHACL. Do not recreate actual acts, reassign existing pitches or
change the automatic-strike pattern. Preserve all unrelated RDF and the full
retained response bytes. Conflicting existing identities or absent unsupported
dependencies stop the affected repair.

The existing NiFi owner refreshes the affected admission and derived serving
products after additive promotion. No API acquisition, whole-game remapping,
graph replacement or database rebuild is included. A successful focused check
or repair submission is not a claim that the player's published rate is fixed.
