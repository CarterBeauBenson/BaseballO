# K3: select the terminal compound play without merging earlier actions

Status: **accepted**, December 3, 2026. The user explicitly answered
**Approve K3A** and **Approve K3B**. Both decisions below are accepted;
implementation follows this separately published review record.

Both decisions reuse the existing
[K1 Double Play pattern](../../../archive/design-records/mlb-game-strikeout-double-play/README.md),
[K2 review reconciliation](../../../archive/design-records/mlb-game-compound-selection-completion/README.md)
and [EG6C sacrifice-fly pattern](../../../archive/design-records/mlb-game-empty-game-final-boundaries/README.md).
They propose no ontology term, object property, entity identity, metric formula
or new pipeline. The compound result remains the existing PA result with
exactly two existing Out Process parts. No Strikeout constituent, inferred
hit-and-run, responsibility allocation or physical defensive act is added.

## K3A — four corroborated cases, three generic selection corrections

Approve these corrections for future ingestion and targeted additions to the
four retained-input cases below:

1. **Separate earlier independent movement from the final compound play.**
   Select the terminal event's runner rows while preserving their original
   array indexes and existing identities. Do not count an earlier pickoff as
   a third constituent out, or require an earlier steal to carry the final
   sacrifice-fly result code. Earlier rows must join unique, strictly earlier
   events through their explicit event indexes and accepted stable event or
   action anchors. Their explicit independent classifications, out numbers,
   counts and runner transitions must reconcile with the terminal pre-event
   count. Missing, ambiguous, conflicting or later row joins remain failures.
   Merely dropping unmatched rows is not permitted.
2. **Recognize an explicit strikeout-and-pickoff compound narrative.** The
   final description must name the batter's strikeout and the other player's
   pickoff, with the pickoff base matching that runner's explicit `pickoff_*`
   row, starting base and out base. Retain K1's actual terminal pitch, three
   strikes, noncontact flags, exact two distinct counted outs and reconciled
   review requirements. This does not classify the pickoff as caught stealing.
3. **Recognize the explicit strikeout/batter-interference narrative with two
   counted participants.** Require the named batter's strikeout, the named
   other runner's out at the reported base, and the explicit batter-interference
   statement, reconciled with the two distinct terminal out rows. Repeated
   references to the batter in prose must not create another out. Both rows
   already identify the same final `strikeout_double_play`; retain exact
   terminal event, pitch, count and participant checks. The addition asserts
   only the existing Double Play whole and its two counted Out parts, not a
   new interference event, the physical means of the runner's out, or causal
   responsibility for that out.

For a terminal sacrifice-fly double play, preserve EG6C's unique final contact,
explicit sacrifice-fly classification, counted scoring run, exactly two
numbered terminal outs, distinct participants and existing adjudications. A
safe steal from an earlier event remains a separate movement. It is neither
a constituent out nor an additional sacrifice-fly consequence.

These are pattern rules, not exceptions keyed to a game, date or player. The
listed game/PA rows delimit retrospective repair; future matching inputs use
the same generic selectors.

## K3B — decide what establishes the compound whole when prose is incomplete

**Accepted question (K3B):** May an explicit final `strikeout_double_play` classification,
the fully reconciled same-event runner sequence described below, and two
distinct terminal counted outs establish the existing Double Play whole when
the narrative mentions the successful steal but omits the subsequent out?

Accepted answer: **yes, for this complete pattern**. This deliberately replaces
K1's joined strikeout-and-caught-stealing narrative requirement only when all
of the following evidence reconciles:

- The final completed result explicitly classifies a strikeout double play.
  The final real pitch has a stable identity, three strikes, a strike call and
  no fair contact. Its pre-event out count and the PA's final count differ by
  exactly two within the inning's three-out limit.
- Exactly two terminal out rows name distinct players: the batter, starting
  from home, and the other runner. Their numbered outs are precisely the two
  new counted outs. The rows identify the same final pitch event, with no
  later movement or competing operative review.
- The other runner has an explicitly scored safe steal from first to second,
  followed by an explicitly scored caught-stealing out from second toward
  third, at that same terminal event. The narrative names the batter's
  strikeout and that runner's steal of second. It must not contradict the
  subsequent out or identify a separate later play.
- Reuse the existing personal-history reconciliation for this runner and
  half-inning: the runner is established at first before the terminal event;
  exactly one supported segment leads to second, followed by exactly one
  terminal out segment; the shared stable event anchors the termination.
  All relevant segments, counts, endpoints and identities reconcile. Array
  order, a shared index, a matching total or the compound label alone is not
  sufficient. Do not reconstruct an unavailable history from the label.

The safe steal remains its own supported running step and is not one of the
two Out parts. The addition makes no strategy or responsibility assertion,
no new Strikeout constituent, no physical defensive-act assertion, and no
formula change. Ambiguous chains, conflicting narrative, unresolved reviews,
unknown starting occupancy, missing dependencies or nonconforming RDF remain
withheld.

This is a **source-evidence sufficiency decision**, not a claim that the
existing history reconciler already proves a continuous Double Play. That
reconciler proves the segment chain; K3B asks whether the complete chain
together with the explicit final compound classification and counted outs
suffices for the existing whole. If K3B is declined, game 823770 / PA 19 stays
unresolved until independent continuity evidence is supplied. K3A can proceed.

## Retained witnesses and exact selected identities

The December 3 read-only check used each complete retained response. All five
pass the existing source membership reconciliation with no blocking issues;
the current compound selector returns no selected parts for each. No RML,
RDF update, acquisition or materialization ran for this review.

| Decision | Game / PA | Batter | Terminal event and counts | Proposed Out row indexes | Existing selector gap |
| --- | --- | --- | --- | --- | --- |
| K3A | 822981 / 47 | 676356, Jonny DeLuca | Event 3; outs 1 → 3; call `C`, strikes 3 | 0: batter, out 2; 1: Richie Palacios 680700, out 3 | Narrative explicitly reports strikeout and pickoff at third. K1 admits caught-stealing wording only. Completed pitch review is already reconciled by K2. |
| K3A | 823289 / 34 | 694362, Blake Dunn | Event 12; outs 0 → 2; call `S`, strikes 3 | 0: batter, out 1; 1: Edwin Arroyo 695490, out 2 | Narrative explicitly reports the strikeout, Arroyo out at second and batter interference. Both structured rows identify the compound result; no third out is supported. |
| K3A | 823398 / 5 | 696285, Jacob Young | Event 9; outs 1 → 3; call `S`, strikes 3 | 1: batter, out 2; 2: CJ Abrams 682928, out 3 | Row 0 is Daylen Lile 695734's earlier pickoff/out 1 at event 5. The final strikeout/caught-stealing narrative fully corroborates only rows 1 and 2. |
| K3A | 823542 / 29 | 665862, Jazz Chisholm Jr. | Event 5; outs 0 → 2; unique contact | 2: batter, out 1; 3: Cody Bellinger 641355, out 2 | Rows 0 and 1 are earlier steals at event 1. Terminal row 4 is Paul Goldschmidt 502671's counted run; terminal rows 2/3/4 carry `sac_fly_double_play`. |
| K3B | 823770 / 19 | 668930, Brice Turang | Event 7; outs 1 → 3; call `S`, strikes 3 | 0: batter, out 2; 2: Jackson Chourio 694192, out 3 | Row 1 is Chourio's successful steal of second; row 2 is his caught-stealing out toward third. Prose mentions only the steal. This needs the separate sufficiency decision above. |

The 823770 witness's bottom third inning is `reconciled` with no history or
boundary issues. Chourio's existing history selection contains PA 18 row 1
(reach), PA 19 row 1 (advance) and PA 19 row 2 (out), terminating at terminal
event `ae994412-c187-3578-bc99-247da405535e`. This establishes the ordered
runner chain. It does not silently accept K3B's further compound inference.

| Game | Response SHA-256 | Retained path relative to runtime state root |
| --- | --- | --- |
| 822981 | `339e1239410451fedcc01f00482f2b5b79a003f07130bb7537d5421d24c77208` | `pipeline/quarantine/mlb-game/822981/targeted-history-725688000f56a437/input.json` |
| 823289 | `9c074d93ef4329bac49842d36c66b8f29c4d931562ce3c66469a854873911dd2` | `pipeline/quarantine/mlb-game/823289/targeted-history-d279845613632e8d/input.json` |
| 823398 | `f2fa618a7489518e2c396ad51f2fee29f7d3d9af4e621367d0cadbf508cec12c` | `pipeline/quarantine/mlb-game/823398/d07f318d89d84cfd987ff6c66eb344b1/input.json` |
| 823542 | `2a67a65156b4e9aa1f3a708dc54d81786153b1603438950338179650b629461e` | `pipeline/quarantine/mlb-game/823542/targeted-history-b1efa5b6f519df2a/input.json` |
| 823770 | `26eaac5deb7dcee939709cf1b8eb5b14319d689865064f8a4fc042194096487d` | `pipeline/quarantine/mlb-game/823770/targeted-k1-84155aea5c03d95d/input.json` |

Runtime state normally means `%LOCALAPPDATA%/BaseballO/state`. Preserve the
response bytes and distinct original-promotion provenance. The 823770 response
has an existing `acquisition.json` beside it, SHA-256
`56fb0c3782f34e0a8f419243884ecba788b03b606405df137147e630a6f2d1ec`,
recording its October 13 targeted acquisition; this review performs no new one.

## Selection inventory and unchanged graph pattern

| Evidence | Classification | Use |
| --- | --- | --- |
| Game, PA, runner, event and original row identities | Identity/join-only | Preserve existing result/out IRIs and original runner indexes after filtering. |
| Final result type, named description, pitch/count flags and operative review | Already supplied; selector coverage debt | Corroborate the exact terminal compound event. K3B explicitly reviews its different sufficiency threshold. |
| Earlier pickoff/steal rows and their explicit event associations | Already supplied; deterministic separation | Reconcile them before the terminal event; never merge them into its constituent out set. |
| Counted out numbers, participants, endpoints and scoring flags | Already supplied | Select exactly the two terminal outs; retain the sacrifice-fly scoring run as separate evidence. |
| Existing reconciled personal history and termination anchor | Already supplied; existing history pattern | K3B's additional chain corroboration only; no new history identity or relaxed reconciliation. |
| Existing result/out judgments, decisions and records | Already supplied; graph dependencies | Existing source SHACL must check them before promotion. Missing dependencies do not authorize fabrication. |
| Strategy, interference causation, physical defensive sequence, unknown continuity | Unresolved/outside scope | No assertion or metric credit inferred. |

```mermaid
graph LR
  Whole[Existing Double Play Process] -->|"has process part: cco:ont00001777"| BatterOut[Existing batter Out Process]
  Whole -->|"has process part: cco:ont00001777"| RunnerOut[Existing runner Out Process]
  BatterOut -->|"has participant: obo:BFO_0000057"| Batter[Existing Person]
  RunnerOut -->|"has participant: obo:BFO_0000057"| Runner[Other existing Person]
```

Earlier independent outs or safe advances are not additional parts of this
Double Play result. `CompoundDoublePlayMap` continues to use the same
`plate-appearance/<PA>/result` and `runner-resolution/out/<PA>/<row>` identities.
For 823542 alone, also reuse the existing `ResultType_sac_fly` mapping where its
supported classification is absent. No novel relation or class is proposed.

## Execution boundary after named acceptance

Publish the accepted decision before changing the generic context selectors.
The user approved **K3A and K3B** by name. Both branches may enter
executable source selection after this decision is published. Reuse the existing selected compound SHACL
and additive transaction, adding only absent class/part triples. Require both
existing Out identities, their distinct participants and full judgments,
decisions and records; a missing or conflicting dependency stops that case.
Keep unrelated RDF, earlier movements and existing source-proof outcomes.

The approved branch may update the context builder and only its matching
semantic-freeze and owning admission/compound-worker context pins, adding the
named review reference while preserving `frozen-unratified` and unrelated pins.
Do not trigger game or corpus RML regeneration from a changed fingerprint.
NiFi owns bounded targeted execution, admission refresh, affected query-index
and serving refresh. Its source expectation must use the original selected
row identities, including indexes 1/2 and 2/3 above; renumbering a filtered
runner array would corrupt those identities.

This review authorizes no acquisition, whole-game remapping, replacement,
database rebuild or aggregate validation project. Focused implementation
regressions should cover the supported families and altered event joins,
duplicate/missing/out-of-range out numbers, wrong participants/bases, conflicting
reviews, ambiguous chains and the unchanged K3B withholding if it is declined.
The delivery outcome is the affected players' populated results, not merely
a passing selector or queued repair.

## Separate missing-source cases

Sacrifice-fly candidates **824311 / 38**, **824533 / 15** and **825039 / 56**
remain separate from K3. The December 3 bounded check found no `input.json` or
`game.json` in their game-owned quarantine/evidence directories and no matching
checked-in raw sample. Their official-PA evidence identifies a candidate,
not an RML input. None is in the current compound repair inventory.

The existing [September 30 decision, answer 1](../../../archive/design-records/metric-repair-scope-2026-09-30/answers.md)
already permits NiFi to fetch the existing game endpoint for specifically
identified repair-manifest games when retained bytes are unavailable. The
owning stage can evaluate and record that authority separately, preserve the
new response hash, then run the unchanged accepted selector and existing
dependencies. K3 neither performs nor broadens acquisition, and makes no claim
that those uninspected responses satisfy the sacrifice-fly selector.
