# A3 contact membership and A2R/A3R source recovery

Status: **accepted December 3, 2026**. The user explicitly approved A3, A2R and A3R. This record preserves the reviewed scope; implementation and NiFi execution follow in separate changes.

Approve one discoverable execution scope for existing contact-play membership
that is missing from already promoted **2026 MLB regular-season games**.
NiFi would use the unchanged accepted source selector and add only supported,
absent `BFO_0000117` membership from an existing Batted Ball Play Process to
existing runner resolutions. This is retrospective mapping coverage, not a
new attribution rule, metric formula, object property or identity policy.

**A3** uses verified retained inputs only. **A3R** and **A2R** are separate
recovery choices below: A3R for this contact family, A2R for the already
accepted A2 attribution families. Each would let the existing owner recover
a specifically identified missing input. None permits a season reacquisition,
full-game remapping, RDF replacement or database rebuild.

## Why this needs a separate execution scope

The accepted [B2 contact-continuation decision](../contact-play-continuation-membership/README.md)
already supplies the meaning and generic source selector. Its examples include
a runner who safely reaches a base and is subsequently put out during the
same contact play. The terminal out remains part of the play; an intermediate
safe result does not become positive credit after that terminal out.

Earlier R1 and EG1 jobs had fixed repair inventories. The three witnesses here
are outside EG1's inventory. [A2](../mlb-game-offensive-attribution-completion/README.md)
authorizes secondary-error and Walk/HBP award repairs, not this membership
family. Completed receipts for those jobs must remain unchanged. A3 gives the
existing additive owner the missing execution scope instead of silently
expanding their old inventories.

## Current coverage and verified witnesses

[candidate-inventory.json](candidate-inventory.json) records **70 candidate
PAs in 70 games** from the prepared working database, with the owning SQL
state and movement-binding hashes. These are current Offensive Reach
exclusions, not published dashboard results or 70 proven executable repairs.
Each candidate has an explicitly represented personal trajectory, a repeated
runner with a terminal out, and no contact membership in its prepared movement
bindings. Its retained progress state reports
`COMPLETE_CONSEQUENCE_COALESCENCE` and `UNRESOLVED_PROGRESS_ATTRIBUTION`.

The review inspected source bytes and promoted RDF for two witnesses. Both
unchanged selectors reconcile with no blocking source issues; the existing
contact and resolution individuals are present, and all selected memberships
are absent. No RML, SHACL execution, promotion or network acquisition was run
to create this review.

| Game / PA | Existing, supported selection | Missing triples |
| --- | --- | --- |
| **823159 / 26** | A single, then the batter's out attempting further progress. Existing contact `c1642595-8aa6-383b-884e-9812df119c46` contains existing resolutions `reach/26/0` and `out/26/1`. | 2 membership assertions |
| **824360 / 17** | A double, the existing runner's advance, then that runner's out attempting to score. Existing contact `fc2dac2f-429e-35ee-b978-4a0b089abe3a` contains existing resolutions `reach/17/0`, `advance/17/1`, and `out/17/2`. | 3 membership assertions |
| **822768 / 54** | Prepared evidence has the same missing-membership class, but the existing retained-witness search found no response whose bytes match recorded provenance. | Source selection remains unresolved; A3 alone cannot execute it |

The other 67 candidates have not received source-selection inspection in this
review. NiFi would evaluate them through the same accepted selector and
existing checks. An unsupported candidate stays unresolved; it is not scored
as zero, removed from eligibility, or counted as repaired.

Retained paths below are relative to `%LOCALAPPDATA%/BaseballO/state`.
The inventory also pins the source-owning receipts and exact promoted RDF.

| Game | Retained response | SHA-256 |
| --- | --- | --- |
| 823159 | `pipeline/quarantine/mlb-game/823159/targeted-history-550ba445e02d554e/input.json` | `531402513f1178cb1ca64e29f0676c830fffe668cb7583fd890e0b3ba97397a2` |
| 824360 | `pipeline/quarantine/mlb-game/824360/targeted-history-30f1b16e153f8306/input.json` | `1df800f41db253d52379e94fe291ddd2c206c09527edb045f839b7e0b8425bc0` |

## A3 execution limits

1. Discover exact game/PA candidates from current prepared offensive
   exclusions in the defined promoted population. Start with this inventory;
   additional matches to this same membership family may use the same scope.
   A stale implementation hash or an unrelated defensive failure is not a
   candidate. The serving request path never discovers or executes repairs.
2. Bind an immutable request to the current promotion/RDF, exact PA and
   resolution identities, retained response hash and source-owning provenance.
   Compare those identities to existing graph facts. Changed source facts,
   ambiguous witnesses or an unsupported selector remain unresolved.
3. Reuse `batted_runner_resolution_links` and its accepted complete-source,
   operative-review and personal-history reconciliation. Its original row
   indexes and stable contact identity must be preserved. Do not infer a link
   from a hit label, matching PA, source array position or missing edge.
4. The specific map is **`BattedBallRunnerResolutionContainmentMap`** in the
   existing `mlb-game.rml.ttl`, using `BattedRunnerResolutionSource` from a
   context sliced to only the selected links. The two verified examples need
   no new entities or dependency triples. When necessary for another selected
   row, existing episode/record dependencies may use `RunnerEpisodeMap`,
   `RunnerEpisodeAgentMap` and `RunnerEpisodeRecordMap` at those exact existing
   resolution/participant identities. Do not run all of R1's maps, mint a new
   contact or resolution, replace a history, or treat a dependency failure as
   authorization to broaden the selection.
5. Reuse `contact-continuation-admission.py` and its source-owned SHACL at the
   selected PA grain, plus the existing retained-admission checks and additive
   transaction. Preserve unrelated RDF and the current identities and child
   links. Persist the exact selected source-census projection and original
   proof provenance so later admission checks retain these obligations.
6. Run through the existing NiFi owner, locking, bounded retry and quarantine
   machinery. Refresh affected derived partitions only. Completion means the
   affected prepared metric rows can be calculated and served; a submitted
   request or a successful mapping alone is intermediate progress.

The accepted selector, RML, source SHACL, ontology and metric semantics remain
unchanged. Their hashes at review time are recorded in the inventory. Ordinary
engineering needed to slice these existing maps and retain their evidence is
part of A3, without a new service, queue or validation framework.

## A3R: separate, bounded missing-input recovery choice

If approved with A3, NiFi may recover the existing MLB game response **only
for an exact A3 candidate whose required verified retained bytes are absent**.
The first concrete case is **822768 / PA 54**. The request must first identify
the current promoted game, affected PA/resolution identities, missing pattern
and failed retained-input lookup. Discovery alone does not license a fetch for
every game, or fetches for other source families.

Reuse the existing source recovery mechanism: retain the actual response and
SHA-256, acquisition manifest, exact request and attempt receipts; preserve
the original source rather than rewriting it. Use bounded retries (at most
two recorded network attempts per exact request and promotion), and never
refetch after a valid response/receipt exists. Reconcile the new observation
with existing entities and source totals before the unchanged A3 selector.
Conflicting or unsupported evidence remains quarantined. Recovery does not
authorize full-game RML or a broader retrospective semantic case.

The [September 30 decision](../metric-repair-scope-2026-09-30/answers.md)
establishes the accepted mechanism for specifically identified repair-manifest
games. It does not populate this new A3 inventory or alter A2's no-acquisition
boundary. **A3R was explicitly accepted December 3, 2026.** A3 still uses
retained inputs first; only the bounded missing-input cases enter A3R.

## A2R: separate recovery for existing A2 attribution gaps

**A2R was explicitly accepted December 3, 2026 as this bounded exception to
A2's retained-input execution scope.**
If explicitly approved, it would authorize the same bounded recovery mechanics
for an exact, currently prepared A2 candidate whose required verified retained
response is absent. Its population remains already promoted **2026 MLB
regular-season games** with current offensive attribution exclusions. Record
the game, PA, existing resolutions, current promotion, prepared evidence and
failed retained-input lookup in the existing owner's request before any fetch.

The concrete witness is **822681 / PA 18**. Its existing A2 receipt records
`no-supported-addition` with **no retained source witnesses**; it does not
record a rejected source selector. The prepared graph evidence contains the
batter's walk award for resolution `reach/18/1`, plus runner **695734**'s
second-to-third `advance/18/0` without attribution. Offensive Reach cannot
decide whether that second runner supplies another supported contribution.
The inventory pins the receipt, current promotion, prepared state and movement
bindings for this exact gap.

**The outcome does not establish what caused that advance.** Recovery would
allow the unchanged accepted A2 selectors to evaluate the actual response.
A2R authorizes no inference that it was a walk consequence, error, steal,
wild pitch or any other event. If the response does not select an existing A2
secondary-error or Walk/HBP award pattern, preserve the unresolved result and
report its actual cause; do not substitute A3 or another mapping family.

Apply the same retained-first search, at most two recorded network attempts
per exact request and promotion, actual-byte hashes/manifests, no refetch after
a valid response, source reconciliation, conflict refusal and exact identity
preservation described for A3R. After recovery, A2's accepted source selection,
mapping families, additive dependencies and existing SHACL remain unchanged.
The [A2 reviewed pattern](../mlb-game-offensive-attribution-completion/README.md#existing-meaning-and-field-selection)
continues to own all attribution meaning. This option only supplies the missing
observation through the existing NiFi source-recovery mechanism.

A2R is independent of A3/A3R: accepting contact repair does not imply accepting
attribution recovery, and accepting recovery does not broaden either mapping
family. Matching prepared A2 cases may use the same bounded scope after their
exact missing-input requests are recorded; no season-wide fetch is permitted.

## Field selection and existing world-side pattern

| Fields or evidence | Classification and use |
| --- | --- |
| Game, PA, contact play ID and unfiltered runner/event indexes | Identity/join-only; reuse existing referents |
| Completed contact result, reconciled operative sequence, runner outcomes and personal history | Already supplied by the authoritative payload; unchanged accepted selector |
| Contact-to-resolution membership missing from the current RDF | Existing-source mapping coverage debt; no new source field or relation |
| Runner resolution, episode, running act and player identities | Already supplied; preserve identities and restrict any necessary existing dependencies |
| Prepared exclusion and source/promotion hashes | Deterministically derived execution evidence; not attribution evidence |
| Missing retained response | Unresolved under A3; only the separately approved A3R option may recover it |
| A2 candidate with missing retained response | Unresolved under A2; separately named A2R may recover the observation without assigning its meaning |
| Conflicting sequence, unsupported history/review or changed referent | Unresolved; no fallback assertion or selector expansion |

This restates [B2's reviewed shape](../contact-play-continuation-membership/README.md).
Only the first edge is the missing mapping family:

```mermaid
flowchart LR
  Contact[Batted Ball Play Process] -->|BFO_0000117 has occurrent part| Resolution[Existing Runner Resolution Process]
  Resolution -->|BFO_0000062 preceded by| Act[Existing Baserunning Act]
  Episode[Existing Runner Resolution Episode] -->|BFO_0000117 has occurrent part| Resolution
  Episode -->|BFO_0000117 has occurrent part| Act
  Personal[Existing personal running Process] -->|BFO_0000117 has occurrent part| Episode
  Act -->|ont00001833 has agent| Player[Person]
```

No proposed classes, properties, identity rules or source-semantic changes.
The decisions accepted are **A3 targeted membership completion**, **A3R bounded
contact-input recovery**, and **A2R bounded attribution-input recovery**,
each under its separate limits above.
