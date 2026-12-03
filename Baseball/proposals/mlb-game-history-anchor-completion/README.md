# H9: complete three explicitly supported runner-history boundaries

Status: **under review; no approval recorded**. This package proposes three
bounded selection changes to existing C1/C3 histories. It changes no executable
source, ontology, RML, SHACL or runtime data.

## Decision requested

Approve H9A–C below for future inputs and retained-input targeted additions to
2026 regular-season games matching the same complete patterns. Preserve every
existing episode and supported history identity. NiFi may add only missing C1
histories and their existing dependencies, using hash-matched retained sources
and the current source-owned SHACL. No acquisition, whole-game remapping,
replacement, new class or object property is proposed.

These are source-selection/identity-boundary clarifications, not permission to
infer progress from result labels. Each branch still requires the complete
intervening runner inventory, reconciled counts/outcomes/reviews/replacements,
unique boundary witness and supported half termination. Unrelated chronology
or attribution failures remain unresolved.

### H9A — walk entry attached to an associated catcher observation

MLB can attach the walk's runner rows to a final catcher-pickoff observation
instead of the delivered fourth ball. That observation has `actionPlayId`,
not `playId`; its association uniquely names the preceding fourth-ball pitch.
The current history selector requires `event.playId` at a new batter entry,
so it discards an otherwise reconciled half.

Select an entry only when all of these facts reconcile:

- The completed official result is a walk and the existing accepted counted-ball
  selection independently supports the delivered fourth ball.
- The final observation is a non-pitch catcher pickoff attempt, with no out,
  score, review or substitution. Its unique `actionPlayId` equals that delivered
  fourth ball's `playId`; balls, strikes and outs remain unchanged afterward.
- Every row attached to that observation is an explicitly scored walk award:
  exactly one named batter HOME-to-first entry and only the reconciled forced
  advances, with matching final base occupants. An independent movement or
  conflicting award keeps the case withheld.
- The event association and runner are unique in the complete game census;
  usable original bounds and subsequent personal continuity still reconcile.

Use the composite serialization token
`action/{actionPlayId}/walk/{entryRunnerId}` for the new lifetime's entry.
This extends the existing C3 action-token form to this expressly evidenced
award entry. It does **not** identify the catcher attempt with the pitch or
claim that the catcher caused the walk. The token is not an RDF individual.
Keep the original runner row indexes, episode IRIs, event bounds and award
facts; do not move a source row or manufacture a new time.

Worked candidates:

| Missing Reach history | Blocking entry | Exact association and proposed entry token |
| --- | --- | --- |
| 822732/28 | PA 29 event 6, runner 696285 | Prior fourth ball at event 5; `action/be346cb7-24d5-3edb-b15a-a5936a827eb2/walk/696285` |
| 823144/14 | PA 15 event 8, runner 660844 | Prior fourth ball at event 7; `action/8f207127-26df-388d-88bb-51470cb0306e/walk/660844` |

The respective half-ending third-out pitch IDs are
`1fec2b14-02b7-3042-b01f-0ad270d2d127` (PA 30/event 6) and
`824908cd-4376-340f-a8b5-f77d1be187f7` (PA 16/event 5).
The other active runners retain their original entry anchors and are stranded
at those independently evidenced third outs.

### H9B — catcher pickoff followed by a counted out at home

Extend the existing exact catcher-pickoff boundary selector to
`pickoff_caught_stealing_home`, preserving the distinction between the attempted
pickoff base and the eventual out base. Require the complete final result,
matching row classification, unique associated preceding pitch, explicit runner
on third, `outBase = 4B`, no safe/scoring endpoint, one counted out, unchanged
balls/strikes, and final outs exactly one greater than the prior count. Require
the explicit final narrative and participant to agree. This establishes the
existing terminal boundary, not a strategy, batting attribution or defensive
Act structure.

Game 824071 PA 21/event 4 names Bobby Witt Jr. (677951), starting on third and
picked off/caught stealing home. The row records the third out at `4B`.
Its association uniquely identifies pitch
`2f9f5a53-630a-30cf-bdbe-7bf61b98cfa3`. The current selector accepts only
`pickoff_1b`, `pickoff_2b` and `pickoff_3b`, and therefore produces neither the
personal terminal anchor nor the half's third-out anchor for this case.

Reuse the existing C3 composite terminal token:
`action/2f9f5a53-630a-30cf-bdbe-7bf61b98cfa3/pickoff_caught_stealing_home/677951`.
The same supported third-out boundary can strand the remaining active runner,
without asserting another Out. A single label or an unmatched `4B` does not
qualify.

### H9C — explicit replacement within overlapping observation bounds

Permit a C3 pinch-runner replacement after an explicitly reconciled PB/WP
movement even when the movement's observation end overlaps the replacement's
observation start. Require the exact outgoing runner's supported safe
destination to equal the named replacement base; an incoming known runner who
is not active; an explicit unique PR replacement; unchanged counts and outs;
no unresolved review; no additional movement by the outgoing runner after the
replacement; and a reconciled subsequent event/half ending. Require valid
individual clock pairs and the explicit state-change chain. Do not infer order
from adjacent array positions or convert overlapping intervals to disjoint ones.

Game 823569 PA 80/event 1 explicitly advances Giancarlo Stanton (519317) from
first to second on a passed ball. Event 2 explicitly replaces him with Randal
Grichuk (545341) at second, before the next pitch's third out:

| Observation | Original UTC bounds |
| --- | --- |
| Passed ball | 2026-04-05 02:39:24.068–02:39:54.337 |
| PR replacement | 2026-04-05 02:39:50.764–02:39:50.765 |
| Following pitch | 2026-04-05 02:39:50.766–02:39:59.810 |

The current C3 check rejects `last_event_end > replacement.start` despite the
explicit runner/base/replacement chain. Reuse the unchanged anchor
`replacement/8/bottom/519317/545341`, ending Stanton's history and beginning
Grichuk's distinct lifetime. Preserve the original bounds and existing episode
ownership; do not assert strict BFO temporal precedence. Grichuk has no movement
episode before the third out, so his zero-episode history remains withheld under
the existing [Q7 isolation decision](../../archive/design-records/mlb-game-zero-episode-history-isolation/README.md).
It must not inherit Stanton's episodes or acquire an invented one. This branch
permits the other independently complete histories; it does not declare the
whole half's history population complete.

## Existing meanings, identity and field inventory

Reuse [C1 personal histories](../../archive/design-records/runner-continuity-boundary-projection/README.md)
and [C3 boundary identity](../../archive/design-records/mlb-game-runner-boundary-anchors/mapping-contract.md).
The unchanged whole key is SHA-256 of compact JSON
`[gamePk, runnerId, entryAnchor, terminationAnchor]`. Existing selected histories
cannot disappear or change owner/membership during an additive repair.

```mermaid
flowchart LR
  Whole[Personal BFO Process] -->|has participant — BFO_0000057| Person[Person]
  Whole -->|has occurrent part — BFO_0000117| Episode[Existing Runner Resolution Episode]
  Whole -->|occurrent part of — BFO_0000132| Half[Half Inning]
  Whole -->|occupies temporal region — BFO_0000199| Interval[Temporal Interval]
```

This is the accepted C1 shape, with no new relation or endpoint entity. Source
association tokens select identity; they are not replacements for that graph.

| Source fields | Classification / use |
| --- | --- |
| Actual runner, original row index, movement/start/end/out, result classification and counts | Already supplied; reconcile accepted episodes and operative outcomes |
| `playId`, `actionPlayId`, event kind, explicit PR people and base | Identity/join-only; select the bounded C3 anchor, never a new fact from a label alone |
| Event bounds and PA/half membership | Already supplied; preserve values and qualified overlap, never rewrite raw source |
| Composite anchor and lifetime digest | Deterministically derived serialization under the reviewed decision |
| New provider field, ontology term or object property | None |
| Ambiguous association, conflicting row identity, unsupported history | Unresolved; not selected |

## Exact retained evidence and unresolved case

[source-evidence.json](source-evidence.json) records the four supported witness
paths/hashes, original candidate row/event indexes, proposed boundary keys,
count/boundary observations and the separately unresolved fifth case. These
are review candidates, not assertions or execution receipts. Evidence hashes
are SHA-256 over unchanged raw bytes. Review artifact hashes use canonical
UTF-8 LF bytes.

Game **824327 PA 13** remains outside H9. Two distinct source records both say
runner 691720 goes HOME-to-second at event 3; one carries a fielding-error credit
and the other a fielded-ball credit. Both already have separate mapped runner
episodes. C1 cannot select a unique home entry. The later PA 14/15 base/out/half
failures follow from that rejected entry. Do not silently drop either record,
equate its episode identity, or rewrite these as HOME-to-first then first-to-second.
That duplicate-observation/physical-episode interpretation needs its own
identity/mapping decision; this package does not claim it resolved.

## Owning execution after acceptance

Record and push the named decision before changing the protected context.
Implement only these generic boundary selections in the existing context and
IRI policy, with focused retained-witness regressions. Reuse the current C1
maps, source history SHACL, exact prior-identity comparison and NiFi history
addition owner. Emit targeted additions and affected admission/materialization
notifications; no parallel validator, new queue or full RDF rebuild.
