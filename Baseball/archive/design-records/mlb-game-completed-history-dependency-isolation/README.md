# H11: preserve scoring histories completed before a later unresolved play

Status: **accepted December 6, 2026**. See [user-decision.md](user-decision.md). The decision is published before implementation. No executable selector, mapping, source proof or RDF is changed by this decision record.

## Decision requested

Allow the existing C1/C3 selector to retain an independently complete scoring
history when a later, different PA causes the enclosing half to be withheld.
Limit this branch to the missing-anchor and review cases below. Preserve the
half's failures, its unresolved histories and all existing identities. Apply
the generic rule to future inputs and make retained-input, additive repairs
for **exactly three history keys in games 823144, 822842 and 823814**.

This is a new source-selection decision. [H6B](../mlb-game-history-selection-completion/README.md)
allows independence from an inverted internal clock; it expressly excludes
missing stable anchors and unresolved reviews. H11 does not reinterpret that
approval as permission for all completed candidates.

No new class, object property, source field, identity policy or metric weight
is proposed. No API acquisition, removals, whole-game replacement or rebuild
is included. The existing raw responses, mapping identities and timestamp
measurements remain unchanged.

## Competency questions and proposed answers

1. **Does a later runner's unsupported third-out anchor invalidate an earlier
   runner's already completed scoring history?** No, when the earlier entry,
   every intervening episode and the scoring endpoint reconcile independently
   under the accepted rules, and the later defect cannot alter them.
2. **Can a later unresolved review be ignored for that earlier history?** Only
   when its explicit record concerns a different later event outside the
   selected lifetime, with no review or revision of that history's episodes or
   counted score. The later review's own interpretation remains unresolved.
3. **Does `completedCandidates` establish those facts by itself?** No. It is
   diagnostic evidence. Each candidate must satisfy the dependency conditions
   below against the full retained source and the existing graph contract.
4. **Does this complete the half or admit all metric inputs?** No. It supplies
   only the selected personal Process, its interval and existing episode
   membership. Every metric retains its own remaining dependencies.

## Generic selection and refusal conditions

The proposed branch runs after the existing full-source reconciliation; it
does not repair its input or replace it with a truncated synthetic game.

- The source's existing reconciliation must support its counted results and
  runner inventory. Preserve every source and half diagnostic. A globally
  inconsistent source is outside H11.
- Select only a candidate already ending in an explicitly counted **score**,
  with at least one existing supported episode. Its entry, participant, whole
  key, interval bounds, terminal outcome and episode allocation must be
  unambiguous under C1/C3. No active, stranded, replaced or zero-episode history
  qualifies through this branch.
- The existing reconciliation must establish the candidate's complete path
  from HOME to its counted score, including other runners' state needed to
  reconcile that path. No unsupported event, duplicate/ambiguous movement,
  unresolved review, placement or replacement may occur in that dependency
  span. Every candidate episode must be accounted for exactly once.
- All remaining half issues must be `MISSING_STABLE_MOVEMENT_ANCHOR`,
  `UNSUPPORTED_THIRD_OUT_ANCHOR` or `UNRESOLVED_REVIEW_EFFECT`, confined to
  demonstrably later PAs. A half-level third-out issue must be traceable to
  the same later unsupported terminal event; an unlocated failure is refused.
  Other issue kinds remain outside this branch, even when reported later.
- The selected score must precede the later affected PA through its existing
  source membership, complete earlier outcome and independent original clock
  bounds. PA numbers or adjacent array positions alone are insufficient. An
  overlap with the unresolved event, missing usable bound, contradictory
  clock, or uncertain association keeps the history withheld. H11 adds no
  strict BFO precedence assertion between episodes or observation intervals.
- A later review must have an explicit event target outside the
  selected lifetime. No later row, revision, review or alternative episode
  may contradict the selected score or its participant/identity. Merely being
  listed in a later PA is insufficient when the reviewed subject is unknown.
- Preserve any supported existing C3 action endpoint exactly. For 823144 this
  is the already evidenced wild-pitch action token; no new anchor form is
  invented to resolve PA41's unrelated catcher-pickoff problem.
- Check current source selection and existing graph dependencies before an
  additive repair. Changed retained bytes, changed allocation, missing
  episodes, an already present conflicting whole, or an unverified new source
  revision prevents the affected addition. Neither an old census nor the new
  source hash alone supplies an admission.

The original half stays withheld. Selection does not provide its missing third
out, close any other runner's history, reinterpret the later review, or assign
batting credit to a wild pitch.

## Three bounded scoring lifetimes

All coordinates below are original zero-based PA/runner-row indexes. Full
source hashes, witness paths, prior census hashes, anchor observations and
literal source excerpts are in [source-evidence.json](source-evidence.json).
These are proposed selections, not execution receipts or a claimed RDF delta.

| Game | Runner | Complete supported path | Later unresolved dependency outside the path |
| --- | --- | --- | --- |
| 823144 | Leo Rivas, 660844 | PA36/0 HOME–1B; PA37/1 1B–2B; PA38/1 2B–3B; PA39/0 counted score on wild pitch | PA41 catcher pickoff/caught stealing of Randy Arozarena lacks a supported third-out anchor |
| 822842 | Corey Seager, 608369 | PA41/0 HOME–score, official home run | PA46 catcher pickoff/caught stealing of Jake Burger lacks a supported third-out anchor |
| 823814 | Heriberto Hernández, 681715 | PA25/0 HOME–score, official home run | PA29's review is attached to a later catcher-pickoff event; its effect remains unresolved |

| Game | Existing candidate key | Original interval bounds, UTC |
| --- | --- | --- |
| 823144 | `b2785b09cb54323d773fca6c3c6fe4e5ae90d4d7ec301f5f04bf8347cfbd5da5` | 2026-05-03 03:12:43.261–03:19:45.674 |
| 822842 | `3e326b6c61451c6196e352f9d61f38cd1fe88ebccdbb454523cd7cf39f2651e6` | 2026-09-24 20:11:29.227–20:11:52.835 |
| 823814 | `e72337e7b8b477053e5239be8054a9c694b2766b8dc0c9ce3f32842961088365` | 2026-09-27 19:58:29.837–19:58:54.959 |

The latter two retained responses have different full-file hashes from their
promoted history censuses. Their explicit candidate runner rows, boundary IDs
and original bounds agree with those candidates. Both identities are retained
in the evidence file; this does not declare either entire response equivalent
or reuse an old proof as current. NiFi must use the named retained bytes and
the accepted current selector, preserve prior admitted histories and verify the
selected dependencies against the current promoted graph before mapping.

In 823814, PA29/event3 itself carries the review record and is explicitly a
catcher pickoff at first. Its `actionPlayId` is
`bdbdca2b-d46f-38b0-a6ab-2c21b11d16b6`, matching PA29/event2's pickoff
`playId`. Hernández's home-run event is the different PA25 ID shown in the
evidence. PA28 places Esteury Ruiz at first after that score; PA29's later
runner row records Ruiz's steal. The review has **no named runner field**;
H11 relies on the explicit later event association and reconciled occupancy,
not an invented review participant or an interpretation of its outcome.
Any appeal, revision or uncertain target affecting the earlier score refuses
selection.

## Existing source-independent pattern

```mermaid
flowchart LR
  Whole[Personal BFO Process] -->|has participant: BFO_0000057| Runner[Person]
  Whole -->|has occurrent part: BFO_0000117| Episode[Existing Runner Resolution Episode]
  Whole -->|occurrent part of: BFO_0000132| Half[Half Inning]
  Whole -->|occupies temporal region: BFO_0000199| Interval[Temporal Interval]
```

The later problematic process is another part of the same half, not part of
this personal whole. The pattern reuses C1/C3's Process, existing episodes and
supported interval. Source diagnostics are evidence about selection; they are
not new world-side relations or an invented process boundary.

| Source evidence | Selection inventory |
| --- | --- |
| Runner IDs, game/half/PA membership, original episode coordinates and boundary associations | Already supplied / identity-join only; retain accepted C1/C3 keys |
| Explicit runner movements, counted score, event counts and final totals | Already supplied; reconcile the complete personal path |
| Original event clocks and accepted action endpoint witness | Already supplied; preserve usable bounds, never synthesize a time |
| Later issue location and review subject | Already supplied where explicit; prove separation without resolving the later defect |
| Personal whole and episode membership | Deterministically selected under the proposed dependency rule, using existing maps |
| Unknown endpoint, unsupported in-path transition, ambiguous review effect | Unresolved; not selected |
| Genuinely additional provider field, class or object property | None |

## Other eight games remain separately classified

| Game | Evidence that prevents inclusion in H11 |
| --- | --- |
| 823483 | PA12's scoring candidate has an empty termination anchor; the catcher action is inside its own endpoint. H11 cannot invent that anchor. |
| 823156 | Reviewed PA17 pitch bounds end after later pitch bounds, inside the three scoring histories. This is not H6B's inverted pair and is not a later unrelated failure. |
| 822749 | PA66 includes same-runner 1B–1B and 1B–3B observations, followed by contradictory base-state reconciliation inside the proposed lifetime. No episode may be silently discarded. |
| 824031 | PA69 placement overlaps the intentional-walk award suffix; unsupported placement causes downstream occupancy/out failures inside the scoring lifetime. C4's metric anchor does not itself repair this source-history selection. |
| 824961 | A reviewed pickoff-error advance at PA14 is inside the runner's path to the PA15 score. A completed-candidate label does not resolve its review. |
| 823172 | PA20's interference-error action affects the path of one of PA21's scorers. Even the separate home-run batter is outside this narrow earlier-completion decision; no blanket half acceptance follows. |
| 822762 | The PA61 error action is the actual terminal event for both scoring candidates. Its unsupported effect cannot be ignored as an unrelated later issue. |
| 823087 | PA34 contains an all-null strikeout placeholder followed by error-only HOME–1B and 1B–2B rows. EG2 expressly does not admit error-only continuations merely by shared event index; this affects reconciliation inside the scoring history. |

These are diagnostic classifications, not proposed approvals for those eight
patterns. The evidence file preserves their candidate keys and hashes so the
next decision can address each actual cause without repeating the inventory.

## Execution after named acceptance

Publish the named decision before changing the protected context. Add the
generic selector and the exact three-key retained execution inventory to the
existing history owner, with only the required scoped context/owner pins.
Reuse `PersonalRunnerProcessMap`, `PersonalRunnerIntervalMap` and
`PersonalRunnerMembershipMap`. Add only missing facts for the three named
histories; require their existing episode dependencies rather than remapping
unrelated plays. Preserve existing RDF and raw bytes.

Use the existing source-owned history SHACL and targeted NiFi worker for
validation and promotion. Keep unchanged proofs under their original producer;
do not relabel a whole incomplete half as admitted. Refresh only affected
derived products. An added history is intermediate progress: the observable
delivery is the supported scoring-run/player result in Run Construction,
with any other applicable exclusions still disclosed.
