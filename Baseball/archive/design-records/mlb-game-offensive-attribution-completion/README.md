# A2: complete existing offensive attribution patterns from retained inputs

**Accepted December 3, 2026.** Carter Beau Benson answered **"Approve A2"** to the named scope in this package. The text below preserves the reviewed request; its former review status and future-tense language are historical. Implementation follows this decision in a separate commit.

Status: **under review**. No execution is authorized by this draft.

Approve one pattern-level, targeted execution scope for missing secondary-error
and Walk/HBP award facts that prevent existing offensive rates from being
populated. NiFi may discover affected PA/runner rows from current prepared SQL
for already promoted **2026 MLB regular-season games**, reuse retained,
hash-verified responses and unchanged accepted selectors, and add only missing
triples and their necessary existing dependencies. The three witnesses below
demonstrate the scope; additional matching cases do not require one approval
per game.

This requests expanded execution scope, not a new interpretation. It authorizes
no API acquisition, full-game remapping, source-selector changes, new ontology
terms or properties, formula changes, semantic-freeze changes, RDF replacement
or database rebuild. Ordinary future ingestion already uses these selectors.

## Why the existing jobs do not finish these rows

The graph and retained SQL agree: actual runner outcomes exist, but some
accepted attribution patterns were never added. Their earlier repair jobs had
narrower inventories. R1 includes game 823082 but not secondary-error mappings;
EG1 names a different excluded player in games 823082 and 824216; game 824215
is outside EG1, R1 and W3's fixed repair inventories. Completed jobs accurately
describe those scopes. They are not proof that every offensive metric has its
required facts, and their archived inventories must not be silently expanded.

A2 supplies one discoverable execution scope through the existing MLB Game
additive owner. Keep prior receipts and decisions unchanged.

## Verified witnesses

Read-only inspection compared the current authoritative graph with retained
source bytes. Bounded calls to the current selectors returned the following
rows. No RML, promotion or source acquisition was run for this proposal.

| Game / PA | Existing facts and selected addition |
| --- | --- |
| **823082 / 63** | The single's batter reach and first runner advance already belong to the contact play. Runner rows **2, 3 and 4** are explicitly scored error steps. `secondary_error_rows` selects one throwing Error Process, its judgment/decision, and exact associations to those three resolutions and the existing contact play. Preserve the two existing supported contact steps; do not relabel the error steps as additional positive contact credit. |
| **824216 / 7** | Row **0** already has WildPitch attribution and row **2** has the batter's walk award. Row **1** is the subsequent scoring step explicitly classified as a catcher throwing error. The unchanged secondary-error selector supplies that missing classification. It does not turn the scoring step into a wild pitch or walk consequence. |
| **824215 / 69** | The HitByPitch Process and batter's safe reach exist. `runner_metric_evidence` reconciles the upheld final field review and selects row **0**'s HBP award. Add the existing causes, rule requirement and record pattern, with its supported dependencies. No inference from the HBP label alone is used. |

Retained paths are relative to the runtime state root, normally
`%LOCALAPPDATA%/BaseballO/state`:

| Game | Retained response | SHA-256 |
| --- | --- | --- |
| 823082 | `pipeline/quarantine/mlb-game/823082/30189643a0e345d1b686ad9b661893ee/input.json` | `761a4f01f1cad9097680f8a42d062139abb70f945a84d261a9855c910ced6ba0` |
| 824216 | `pipeline/evidence/mlb-game/824216/71842b87d162466ca1a73fc0d0290e51/game.json` | `dd514e775093e3a47534af5d65d5add76e4dcf7fcad66096da1fbd4272197ed8` |
| 824215 | `pipeline/quarantine/mlb-game/824215/targeted-history-381352664803e336/input.json` | `22d13894683893a41fd17c5aac4257e573b2acea14ff4e1aea64ca13c1ee9ea6` |

The 824216 copy matches its EG1 acquisition receipt even though the receipt's
quarantine path was retired. A retained response with the verified original
bytes is usable; a reconstructed response from a selection context is not.

## Discovery and execution limits

1. Read current prepared offensive exclusions and their retained PA-level
   attribution evidence, initially Offensive Reach and Help Rate. Limit
   candidates to the existing promoted 2026 regular-season population. Missing
   eligibility alone, unrelated defensive failures or a stale implementation
   fingerprint do not authorize an addition.
2. Record each candidate's game, current promotion, PA/runner identities,
   missing pattern family and retained source witness in the existing owner's
   work manifest. Verify the response hash against retained owner provenance.
   Missing bytes or ambiguous provenance remain unresolved; no network fetch
   is permitted by A2.
3. Apply the **unchanged accepted selectors** to that response. Select only
   explicit secondary-error associations or Walk/HBP awards for the affected
   PA/runner identities, plus their necessary existing dependencies. Reconcile
   them with the current graph. A result label, narrative alone, missing edge,
   matching total or source array position cannot replace those selectors.
4. Reuse the existing sliced-mapping and additive transaction machinery.
   Compare the selected pattern with the current graph and add only absent
   triples. Run its existing source SHACL and affected-pattern checks with
   dependencies; retain conflict checks. Unsupported selections, contradictory
   identities, incomplete dependencies or failed conformance remain unresolved
   and do not authorize broader mapping or deletion.
5. Publish through the same NiFi owner and refresh only affected derived
   partitions. Preserve source hashes, prior receipts and original proof
   outcomes. Existing scheduling, bounded retries and quarantine remain the
   execution mechanism; no new service or validation layer is proposed.

Discovery can continue across this population under the same pattern-level
approval. A candidate outside these two accepted families, or one needing a
selector change, is reported separately. Skipping it does not assign zero,
remove it from metric eligibility or declare population completion.

The owning implementations are
[`scoring-admission.py`](../../../sources/mlb-game/pipeline/scoring-admission.py)
for secondary-error selection/conformance and
[`targeted-award-addition.py`](../../../sources/mlb-game/pipeline/targeted-award-addition.py)
for award/dependency mapping and additive transaction mechanics. The existing
[`targeted-empty-game-addition.py`](../../../sources/mlb-game/pipeline/targeted-empty-game-addition.py)
already combines these families; engineering may give its existing machinery
the separate A2 manifest without reopening completed EG1 work indiscriminately.

## Existing meaning and field selection

Accepted anchors are
[EG5 secondary-error attribution](../../../archive/design-records/mlb-game-secondary-error-attribution/README.md),
[EG6 error-step association](../../../archive/design-records/mlb-game-empty-game-final-boundaries/README.md),
[the final award/origin decision](../../../archive/design-records/runner-award-origin-final-decision/user-decision.md)
and [W3 final award selection](../../../archive/design-records/mlb-game-final-award-selection/README.md).
Their metric limits remain unchanged. A2 grants no new numeric error weight,
speed credit, RBI credit or closed-world inference that an unlinked movement
must be nonbatting. Official PA, complete resolution and required history
evidence retain their existing independent requirements.

| Existing fields | Selection and use |
| --- | --- |
| Game, PA, runner and event identities | Identity/join-only; match existing referents exactly |
| Runner error classification, fielding error credit, operative review and resolution | Already supplied; existing secondary-error mapping coverage debt |
| Completed Walk/HBP result, terminal event, batter identity, force evidence and endpoints | Already supplied; unchanged award selector and existing dependencies |
| Retained response hash, promotion and SQL exclusion | Execution/provenance evidence; never a substitute for attribution |
| Unsupported classification, ambiguous error, conflicting review or missing retained bytes | Unresolved; no new assertion or reacquisition |

The following restates the accepted world-side patterns; it proposes no new
class, predicate or identity policy:

```mermaid
flowchart LR
  Error[Error Process] -->|BFO_0000117 has part| Judgment[Error Judgment Act]
  Judgment -->|ont00001986 has output| Decision[Error Decision ICE]
  Decision -->|ont00001808 is about| Error
  Record[Baseball Event Record] -->|ont00001808 is about| Error
  Record -->|ont00001808 is about| Judgment
  Record -->|ont00001808 is about| Decision
  Record -->|ont00001808 is about| Resolution[Existing Runner Resolution]
  Award[Walk or HitByPitch Process] -->|ont00001803 causes| Running[Existing Baserunning Act]
  Rule[Existing Baseball Rule] -->|ont00001974 requires| Running
  Running -->|ont00001807 required by| Rule
```

## Questions answered by A2

- May NiFi discover and repair additional rows matching these two accepted
  patterns in the defined population, beyond the three witnesses? **Proposed:
  yes**, through the same bounded manifest, unchanged selectors and checks.
- May a missing attribution link be filled from its result label alone?
  **No.** The complete accepted pattern and source reconciliation are required.
- May this change metric definitions, reuse an error as positive progress or
  certify unrelated histories? **No.** Existing semantics and proof scopes stay.
- May a missing source, unknown selector case or failure trigger acquisition,
  full-game remapping, RDF replacement or a rebuild? **No.** Report the exact
  unresolved candidate and continue independent supported work.

The deliverable is populated prepared offensive results for the repaired
player-games, reflected consistently in the dashboard and detail view.
Successful selection, tests or submitted jobs alone are not completion, and
A2 does not claim that these two families cover every remaining metric gap.
