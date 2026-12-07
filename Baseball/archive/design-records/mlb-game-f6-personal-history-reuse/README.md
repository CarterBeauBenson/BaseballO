# F6H: reuse the accepted error-advance recognizer in personal histories

Status: **accepted December 6, 2026**. See [user-decision.md](user-decision.md). The decision is published before implementation. No executable changes are included in this decision record.

## New decision requested

Use the **unchanged F6 event recognizer** in the personal-history selector's
supported-effect check. When it recognizes its exact one-runner, safe-base
error advance, that event should not by itself withhold an otherwise fully
reconciled C1 history. Apply this generic reuse to future inputs and authorize
retained-input additions of only the three scoring histories below.

[F6](../mlb-game-error-count-prefix/README.md)
already accepted this event interpretation for counted fouls, including the
same game and PA. F6H requests its **new use in personal-history selection and
targeted execution**, not reconsideration of the error's meaning. It does not
add `error` unconditionally to a whitelist or extend F6's recognizer.

## Existing witness and exact scope

Game **823172**, top third, PA20/event2 explicitly advances Iván Herrera
(671056) from first to second on an interference error. The batting count
remains one ball, no strikes and one out. Its `actionPlayId`
`7e00db1d-1fbc-414c-b8e3-757df7c384d5` identifies the preceding no-pitch
event. F6's existing `counted_foul_running_prefix` returns
`reconciled-running-count` for these retained bytes. The old history census
already contains all three completed scoring candidates and reports just
`UNSUPPORTED_EVENT_EFFECT:error` for this half.

The retained response and diagnostic census have the **same source SHA-256**:
`015a1ae3822340da1796a9fe41f4b4434e4e9d621b764574456cde71e431ac84`.
Exact paths, census hash, source excerpts, episode membership and bounds are
in [source-evidence.json](source-evidence.json). No new source response or
whole-source equivalence is proposed.

All three score at PA21's existing home-run event
`f7fca141-1130-3645-8652-c999908cce4c`.

| Runner | Existing path (PA/runner row) | Exact history key |
| --- | --- | --- |
| Iván Herrera, 671056 | 19/0 reach; 20/0 error advance; 21/1 score | `6e70893eb05bd5e1e7d7031e4d9b7b4c629a35d14caf61a275d24a569883d1d4` |
| Alec Burleson, 676475 | 20/1 walk reach; 21/2 score | `b65936f401c362a0965eb42a6361cc4674ff0e1061282b154c521748eb83c8bb` |
| Leo Bernal, 699024 | 21/0 HOME-to-score | `18f78befc09eb92b192829dfee89a93a3a7c9dcc364860857b410e0b370aa947` |

## Conditions and refusals

- Reuse F6's existing checks unchanged: one identified runner and matching
  error row, safe forward movement between ordinary bases, unchanged balls
  and strikes, reconciled outs, exact preceding association, supported runner
  episode, and no unresolved review or substitution.
- Keep every C1/C3 obligation for the complete personal path and half:
  identities, all runner positions, outs, scoring, episode allocation,
  substitutions/reviews, usable original clocks and termination must still
  reconcile. F6 recognition alone does not admit a history or half.
- Do not resolve unknown error adjudication or positive credit. In this
  witness, EG5 does not classify the interference credit as its scored-error
  pattern. F6H supplies no missing Error Judgment, error weight, batting
  credit or running credit; it preserves the existing physical episodes.
- Preserve the existing entry/termination anchors, six episode identities and
  three lifetime keys. Any conflict with prior admitted histories refuses the
  affected addition. Do not adjust clocks or infer strict BFO precedence.
- Restrict retrospective execution to these three keys and exact retained
  bytes. Require their existing graph dependencies; do not remap other facts.
  The existing NiFi owner must freshly select and validate them, rather than
  treating diagnostic completed candidates as already admitted.

In particular, **822762/PA61 is excluded**: its two runners score on an error,
whereas F6 recognizes one safe advance ending at an ordinary base. Its EG5
classification does not establish F6H selection. Unknown or mixed effects,
ambiguous associations and contradictory counts also remain excluded.

## Competency questions and existing pattern

1. May F6's already reconciled event be reused to establish history continuity?
   Proposed answer: yes, with the unchanged recognizer and full C1/C3 checks.
2. Does this approve every error event or grant positive metric credit? No.
3. Does it replace an episode, change a lifetime's identity or rebuild a game?
   No; only missing facts for the three existing candidate identities.

```mermaid
flowchart LR
  Whole[Personal BFO Process] -->|has participant: BFO_0000057| Runner[Person]
  Whole -->|has occurrent part: BFO_0000117| Episode[Existing Runner Resolution Episode]
  Whole -->|occurrent part of: BFO_0000132| Half[Half Inning]
  Whole -->|occupies temporal region: BFO_0000199| Interval[Temporal Interval]
```

| Evidence | Field-selection inventory |
| --- | --- |
| Runner, row endpoints, event kind, action association and counters | Already supplied; reuse F6's exact selection |
| Complete runner chain, entry/score IDs, clocks and half reconciliation | Already supplied; retain C1/C3 obligations and identity |
| Selected personal whole and episode membership | Deterministically selected from existing supported episodes |
| Additional provider field, class, object property or identity rule | None |
| Unsupported error classification or contribution credit | Remains unresolved; not supplied by this decision |

## Implementation after acceptance

Record and push this decision first. Reuse the existing recognizer in the
history supported-effect check, with a focused positive/refusal regression;
record only the required scoped context/owner pins. Use the existing bounded
history inventory and three maps: `PersonalRunnerProcessMap`,
`PersonalRunnerIntervalMap`, `PersonalRunnerMembershipMap`.

NiFi owns retained-input selection, existing history SHACL, additive promotion
and affected serving refresh. Preserve all raw bytes and unrelated RDF. No
acquisition, new vocabulary, removals, whole-game replacement or rebuild is
authorized. The intended observable result is supported Run Construction
output for these scoring runs; other metric dependencies remain separate.
