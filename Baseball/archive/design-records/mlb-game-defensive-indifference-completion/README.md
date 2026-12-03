# D3: complete existing defensive-indifference attribution

Status: **accepted December 3, 2026**. Carter Beau Benson explicitly answered
**"Approve D3 retained-input completion"**. This record precedes implementation.

The accepted retained-input execution scope covers missing D2 classifications in
already promoted **2026 MLB regular-season games** with current prepared
offensive exclusions. This reuses the accepted
[D2 meaning and selector](../mlb-game-defensive-indifference-running/README.md):
positively reconciled independent running during defensive indifference is a
`StealAttemptAct`. It does not award a statistical stolen base or batting credit.

D2's retrospective authorization was limited to the EG1 inventory. The verified
game below is outside that inventory. D3 authorizes completion of this
existing pattern where current offensive evidence identifies the missing type;
it does not amend D2's selector or silently reopen EG1's completed jobs.

## Verified witness

[source-evidence.json](source-evidence.json) binds the original response,
current promoted RDF and prepared SQL evidence for **822711 / PA 75 / runner
row 0**. Its play excerpt is review evidence, not an ingestion input; execution
must use the hash-matched original response bytes. The unchanged D2 selector returns exactly this row for runner
**695578**, James Wood. He safely advances from first to second on the explicit
defensive-indifference action at event 1. Batter **671277**, Luis García Jr.,
later grounds out at event 3; that out's contact membership already exists.

The runner's act, role, episode, safe result and destination already exist.
The missing assertion is:

```turtle
<https://baseballontology.org/data/game/822711/runner-act/movement/75/0>
    a <https://baseballontology.org/StealAttemptAct> .
```

The current Reach exclusion is `UNRESOLVED_PROGRESS_ATTRIBUTION` for the
batter's player-game. The missing independent classification prevents the
reader from separating Wood's running from the batter's contribution.

| Evidence | SHA-256 |
| --- | --- |
| Verified retained response | `d945d413f0d76d9a6f0f22ebc62212fc7bd7bd2f131f6255c322fe970bbf0219` |
| Current promoted RDF | `0a28e5582c6a392b3432bad46a36d0587d91a06653def96c94d8c74f41a99719` |

One game, one PA and one missing type were source-verified for this review.
This is not a corpus census or a promise of one newly qualified season player:
other unresolved games may still exclude the same player. Additional matches
must independently satisfy the unchanged selector and execution boundary.

## Accepted execution boundary

1. Discover exact game/PA/runner candidates from prepared offensive exclusions
   in the promoted population above. Bind each request to its current
   promotion/RDF, selected existing referents and retained response hash.
2. Use verified retained original responses only. **No acquisition is included
   in D3.** Missing bytes, changed identities or conflicting observations stay
   unresolved; no outcome label substitutes for the source selection.
3. Reuse `defensive_indifference_evidence`, its complete source/history/review
   reconciliation, and `defensive-indifference-running.py`. Preserve original
   source indexes and the existing movement-act identity.
4. Slice only `DefensiveIndifferenceAttemptOverlayMap` from the existing RML.
   Add only its absent type assertion on the selected existing act. Require
   the already modeled person, role, episode, result and destination; missing
   dependencies do not authorize another mapping family under this package.
5. Run the existing D2 SHACL and retained-admission checks through the existing
   NiFi additive owner, game lock, bounded retry and graph-pair transaction.
   Retain exact selection/provenance and refresh affected derived partitions.
   No new lane, full-game replacement, source-proof relabeling or RDF rebuild.
6. Completion is a usable prepared metric result. A selected row or successful
   graph addition is intermediate progress, not proof of season qualification.

## Field inventory and unchanged pattern

| Field or fact | Classification | Use |
| --- | --- | --- |
| Explicit action and runner `defensive_indiff`, movement reason | Already supplied; mapping-coverage debt | Existing D2 independent-running selection |
| Game, PA, event and runner indexes, runner ID | Identity/join-only | Match exact existing act and participant |
| Start/end bases, safe/scoring flags, RBI flag | Already supplied | Existing D2 forward-progress and endpoint checks |
| Complete source/history and review evidence | Already supplied | Existing reconciliation, unchanged |
| Additional `StealAttemptAct` type | Deterministically selected under accepted D2 meaning | Only proposed retrospective graph addition |
| Official stolen-base award, batter cause, new clocks | Not selected | Neither implied nor added |
| Missing or contradictory association | Unresolved | Withhold the affected addition |

The source-independent structure below is the already accepted D2 pattern;
the existing act receives its additional accepted class membership. It creates
no individual, ontology term, object property or identity policy.

```mermaid
flowchart LR
  Act[Existing Baserunning Act / accepted Steal Attempt type] -->|has agent| Runner[Person]
  Act -->|realizes| Role[Existing Baserunner Role]
  Role -->|inheres in| Runner
  Episode[Existing Runner Resolution Episode] -->|has part| Act
  Episode -->|has part| Outcome[Existing Safe or Run Process]
  Outcome -->|preceded by| Act
```

The competency answers remain D2's: independent positive running belongs to
the runner, not the batter; a later terminal out cannot be ignored; defensive
indifference does not establish an official stolen-base award. This decision
authorizes execution of that accepted pattern outside EG1's old fixed inventory
under the bounded retained-input scope above.
