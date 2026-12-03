# K2: complete existing compound-result selection

**Accepted December 3, 2026.** Carter Beau Benson answered **"Approve K2"** to the named scope in this package. The text below preserves the reviewed request; its former review status and future-tense language are historical. Implementation follows this decision in a separate commit.

Status: **under review**, December 3, 2026. No execution or acceptance is implied.

## Requested decision

Approve two generic source-selector corrections to the existing
[K1 compound Double Play pattern](../../../archive/design-records/mlb-game-strikeout-double-play/README.md):

1. Reuse `accounted_runner_history_reviews` to reconcile completed operative
   field/tag reviews as well as pitch reviews before selecting the existing
   compound result. Remove every corroborated review prefix before matching the
   unchanged joined strikeout/caught-stealing narrative. Preserve unresolved,
   conflicting and in-progress review exclusions.
2. Recognize the explicit phrase `strikes out on a foul tip` alongside the
   already supported strikeout wording, requiring a terminal foul-tip call
   (`T`), three strikes, and the same two distinct numbered outs at that event.

Apply those selectors to future ordinary ingestion and add only the missing
K1 result classification and existing out-part relations in the ten selected
turns below. Also complete the seven separately listed repair-inventory
omissions that already pass the unchanged selectors: two strikeout double plays
and five sacrifice-fly double plays. The latter reuse the accepted
[EG6C pattern](../../../archive/design-records/mlb-game-empty-game-final-boundaries/README.md).
This makes **17 exact targeted turns** in this request. Reuse the retained
inputs; no API acquisition is requested. Reuse `CompoundDoublePlayMap` and, for
the five sacrifice-fly cases only, `ResultType_sac_fly`; their executable RML
and existing selected-pattern SHACL remain unchanged. The owning worker may
prepare the existing selected context and invoke those existing mappings.
Do not add a Strikeout constituent or infer a failed hit-and-run strategy.

Approval also covers updating only the existing context-builder fingerprints
and this decision's review reference in `governance/semantic-freeze.json`, plus
the exact matching context pins needed by the owning compound repair and
admission adapters. Preserve the baseline's `frozen-unratified` disposition and
all unrelated pins. A changed fingerprint does not request source regeneration.
No ontology terms, object properties, identities, metric formulas, lifecycle
changes, whole-game replacement or corpus rebuild are proposed.

## Recorded failure and exact repair scope

### Ten source-selector corrections

The existing terminal records are
`pipeline/control/mlb-game/compound-addition/<game>.json` under the runtime
state root. All ten report `K1 selected compound play is unsupported: <PA>`.
This review inspected their retained responses on December 3. The table records
the actual retained bytes, not the hashes of the original promoted responses.

| Game | PA | Batter ID | Selector defect | Retained input SHA-256 |
| --- | --- | --- | --- | --- |
| 822717 | 67 | 607208 | Completed tag and pitch reviews | `f5c50b8dc990b10bc092cfebc68f9990a105a35786abc97ddde95888c220f1d8` |
| 823109 | 70 | 605170 | Completed tag review | `20d9f423009c2c7238d5709e8779d071490638da69a00eeadea823e31907904d` |
| 823156 | 38 | 543877 | Completed tag review | `8f880d9985b956d642226fcfa1b4a70fc98f97811164e96334d2866f178d9fed` |
| 823513 | 64 | 642086 | Completed tag review | `253c854f4d8ae1824a87463c0e14751a4575da989ad095a0dfd06435a57ec362` |
| 823533 | 31 | 678577 | Completed tag review | `1bfdd0308d284d71b1124e5bcdc1e026937d470baa4b85102b1ef16b3a112393` |
| 823817 | 29 | 690976 | Completed tag review | `1733f47c4ee186369f940124ea0c7171fd961aa1aa8847530d43b81da68cb9d1` |
| 823837 | 50 | 669065 | Completed tag review | `58dae5a166be9518a4de119248a01f3eaae21b45b09bf87068fbcf2ed5dc148f` |
| 823313 | 22 | 593428 | Foul-tip strikeout wording | `1772c43ea29a9ddbee90c6d8fdd491f06ffc2f05050e768b35a6f0357cf08591` |
| 823534 | 1 | 668709 | Foul-tip strikeout wording | `a73827541de722d782411b692c407af4d6b5c9dd5a93ac23ecc83c2076d9fcc7` |
| 823600 | 63 | 663656 | Foul-tip strikeout wording | `6b82eb566891ee9b976ec2e4fe9405be1df4c32ff711a1771d461a19058dd9b0` |

The retained inputs are beneath
`pipeline/quarantine/mlb-game/<game>/targeted-k1-*/input.json` and have their
existing acquisition manifests. The owning repair inventory already identifies
these exact game/PA/batter selections. Preserve the source bytes and existing
result, out, participant, judgment, decision and record identities.

In `scripts/pipeline/prepare-rml-context.py`, `compound_double_play_parts`
currently calls the pitch-only `accounted_runner_count_reviews` at line 319.
That helper reports `UNRESOLVED_PA_REVIEW` for the seven field-reviewed plays.
The existing `accounted_runner_history_reviews` independently returns no issues
and identifies each completed terminal review. The three foul-tip cases pass
the structural checks but fail the narrative match at lines 353-359. Their
terminal events already report call `T`, three strikes and the reconciled
two-out increment. This is source-selection coverage debt, not a requirement
for more defensive acts or a new Double Play meaning.

### Seven supported repair-inventory omissions

The December 3 official-PA diagnosis identifies the following additional
missing result classifications. The current, unmodified
`compound_double_play_parts` returns the exact two existing out-row identities
for every turn in this table. Its existing review reconciliation reports no
issues. These cases require adding the exact turns to the owning bounded
repair inventory, not another source-selector change.

| Game | PA | Batter ID | Existing selector | Retained input SHA-256 |
| --- | --- | --- | --- | --- |
| 823028 | 10 | 624431 | Strikeout double play | `6b6c3d642de7572373f1792c83efdafa84e7fcb5ab6ab999986477346c975dda` |
| 823082 | 72 | 641584 | Strikeout double play | `761a4f01f1cad9097680f8a42d062139abb70f945a84d261a9855c910ced6ba0` |
| 822780 | 54 | 678882 | Sacrifice-fly double play | `a1311f7ac7e61c9d439a8ae7742d16b52add265f00736b8594f80316e21eaa4e` |
| 823291 | 37 | 805999 | Sacrifice-fly double play | `b23225132aa8ec8477ee9355bd55df0064bbbf26ccd24fd1c3ef83e6e0ed5643` |
| 823721 | 70 | 677956 | Sacrifice-fly double play | `dbb6ac4259a5de1f3658969648c5c5df4cbb62fcff20795c1d6c12cc0149fee5` |
| 824769 | 45 | 694728 | Sacrifice-fly double play | `9eaf540d50dc3760e67d4db5bbd62643dab572fabe12f32038208c4f9796e54e` |
| 824970 | 19 | 802415 | Sacrifice-fly double play | `1f48a3e9ae1f98c921cdffa74de6ea9092e9cac8c42411fb0a130c45fb852f15` |

The checked-in source paths are `data/raw/samples/2026-08-10/822780.json`
and `data/raw/samples/2026-08-11/824970.json`. The other retained inputs are
under the runtime state root:

- `pipeline/quarantine/mlb-game/823028/11cc4f4a62e841ccbb389798ef108c23/input.json`
- `pipeline/quarantine/mlb-game/823082/30189643a0e345d1b686ad9b661893ee/input.json`
- `pipeline/quarantine/mlb-game/823291/targeted-history-afd023033456b6fc/input.json`
- `pipeline/quarantine/mlb-game/823721/targeted-history-4dee4ee85e3ed80f/input.json`
- `pipeline/quarantine/mlb-game/824769/targeted-history-ca8802764a82693c/input.json`

For the sacrifice-fly cases, preserve the existing result identity and add only
its supported `SacrificeFlyProcess` / `DoublePlayProcess` classifications and
two existing out-part relations where absent. Require the already accepted
unique contact, counted scoring run, two numbered outs and full existing
adjudication patterns. No physical catch or intentional sacrifice is inferred.
Refresh the retained official-PA expectation through the owning admission stage
after promotion; an old unresolved-result census is not a new semantic rule.

### Remaining compound cases outside this decision

| Game / PA | Why K2 does not change its result |
| --- | --- |
| 822981 / 47 | Explicit strikeout and pickoff at third; K1's selected narrative and runner-event family currently admit caught stealing only. |
| 823289 / 34 | Strikeout and batter-interference narrative with two counted outs; it is not the selected strikeout/caught-stealing narrative. |
| 823770 / 19 | Narrative reports a successful steal of second while the source rows also contain a subsequent caught-stealing out at third; the continuous-play account needs separate reconciliation. |
| 823398 / 5 | An earlier independent pickoff at event 5 precedes the strikeout/caught-stealing double play at event 9. The current selector counts all three PA out rows and rejects the turn. Isolating the two terminal outs is an additional selection correction outside this request. |
| 823542 / 29 | Two earlier steal rows at event 1 precede the sacrifice-fly double play at event 5. The current selector requires every PA runner row to belong to the final compound event and rejects it. Separating the earlier movement is an additional selection correction outside this request. |
| 824311 / 38; 824533 / 15; 825039 / 56 | Sacrifice-fly double-play gaps occur in retained official-PA evidence, but no matching raw input was found in the owning quarantine input directories or checked-in sample corpus. They are not included in this no-acquisition request. |

This package leaves those cases unresolved. It does not establish that the 17
selected graph additions have passed their existing dependency checks or that
any player's full-season metric is complete.

## Field selection inventory

| Existing evidence | Classification | Use |
| --- | --- | --- |
| Game, PA, batter and runner IDs | Identity/join-only | Reuse K1's existing identities. |
| Final `strikeout_double_play` result and joined narrative | Already supplied; coverage debt | Corroborate the same continuous strikeout/caught-stealing play. The result code alone remains insufficient. |
| Completed review dispositions and narrative prefixes | Already supplied; deterministic reconciliation already implemented | Reuse the current runner-history review helper; do not create review RDF or infer the original call. |
| Terminal call `T`, strike count and event identity | Already supplied; coverage debt | Admit explicit foul-tip strikeout wording with the existing terminal-event checks. |
| Sacrifice-fly result, unique contact and counted run | Already supplied; accepted EG6C selection | Reuse the existing selector and Sacrifice Fly classification for the five specifically inventoried omissions. |
| Two out rows, out numbers, participants and event association | Already supplied; existing K1 selection | Preserve exactly two counted outs and the inning-compatible increment. |
| Existing out/result adjudications and records | Already supplied; graph dependencies | The unchanged compound-result SHACL checks the full selected pattern before promotion. |
| Defense sequences, strategy or additional source endpoints | Outside scope | Not needed or added by this correction. |

## Unchanged source-independent pattern

The accepted K1 pattern is reproduced here for review; no new class or relation
is introduced. Each existing Out Process retains its existing participant,
judgment, decision and record pattern.

```mermaid
graph LR
  Result[Existing Double Play Process] -->|"has process part: cco:ont00001777"| BatterOut[Existing batter Out Process]
  Result -->|"has process part: cco:ont00001777"| RunnerOut[Existing runner Out Process]
  BatterOut -->|"has participant: obo:BFO_0000057"| Batter[Existing Person]
  RunnerOut -->|"has participant: obo:BFO_0000057"| Runner[Other existing Person]
```

## Competency questions and implementation boundary

1. Can an already reconciled completed field/tag review precede the same K1
   selection? Proposed answer: **yes**, retaining all other identity, count,
   continuity and operative-review checks.
2. Does explicit terminal foul-tip wording change the existing compound whole
   or add a constituent identity? Proposed answer: **no**. It selects the same
   existing result and two Out Process parts.
3. May an unresolved review, a provider label alone, or a missing out dependency
   be accepted? Proposed answer: **no**.
4. May the repair change a metric formula, rebuild a game or relabel an older
   proof as current? Proposed answer: **no**.
5. May the seven inventoried omissions reuse the existing accepted selectors
   and mappings, including the five EG6C sacrifice-fly results? Proposed answer:
   **yes**, only for the listed turns and their existing dependencies.

After named acceptance, record and publish the decision before implementation.
Extend the existing focused compound-selection regression with the review and
foul-tip cases and their negative counterparts. NiFi then performs the existing
bounded targeted additions, unchanged SHACL, promotion and affected admission /
query-index / serving refresh. Keep unrelated RDF and previously published
metrics available. No additional validation layer is requested.

The production outcome to report is the affected players' populated metric
results and remaining exclusions; a passing selector or queued repair is only
intermediate progress.
