# PQA1: compare PAQ-A within the admitted PA-start state

Status: accepted by Carter Beau Benson on December 5, 2026, before implementation.
See [the decision](user-decision.md). The reviewed alternatives remain below;
the accepted choice is the uniform PA-start comparison boundary.

## Decision

Should PAQ-A group **every applicable plate appearance by its admitted opening
base/out state**, replacing its current immediate pre-consequence comparison
boundary? The contribution score, exact percentile formula, complete season
reference population, and selected-period player averaging would stay unchanged.

| Choice | Question answered | Independent movement during a PA |
| --- | --- | --- |
| Keep the accepted immediate boundary | How did this contribution compare with contributions facing the same situation immediately before their consequence? | Requires independently supported ordering and the state at that boundary; unresolved ordering still withholds the reference. |
| Accept PQA1 for all PAQ-A observations | How did this contribution compare with contributions from PAs that opened with the same base/out state? | Later movement does not change the comparison group. It still affects the unchanged contribution calculation under its existing evidence requirements. |

PQA1 changes the contextual question. It is not a claim that PA-start and
immediate pre-consequence states are equivalent. Do not switch boundaries only
for difficult PAs, select only the passing PAs, or substitute a final base for
an unknown earlier state.

## Concrete retained witness

Game **823244**, **PA 41**, top of the fifth:

- The existing PA-start out-count value is **2**, not the final out count.
  The complete resolution census has one batter Out (player **641857**) and a
  Safe advance by runner **665862**, from first to second. Thus final outs are
  **3 = 2 + 1**. The complete personal history terminates as **stranded** at the
  same half-inning endpoint. This final count is derived from those admitted
  facts; it was not read from a newly acquired response.
- The opening base state has that runner on **1B**. The independent stolen-base
  act is `runner-act/movement/41/0`; the batter out is
  `runner-resolution/out/41/1`, under the game's existing data IRI.
- PA bounds are `2026-03-26T01:42:41.18Z`–`01:44:55.507Z`.
  The retained count census contains five pitches. Its final two are
  `57cb4b49-1d60-3848-8e9b-615c20ff7f73` (second strike,
  `01:44:23.013Z`–`01:44:27.200Z`) and
  `201e3525-d865-3a89-bc39-66a49e66918b` (third strike,
  `01:44:48.854Z`–`01:44:55.507Z`). The personal-history termination anchor is
  that final pitch ID. The retained steal episode has **no pitch-event ID or
  measured interval establishing its order relative to the batter consequence**.
- The existing `RunnerResolutionEpisode` mapping supplies its act/resolution
  parts and PA membership. Membership and a containing history's ending bound
  do not independently locate the steal's completion before the batter
  consequence begins. No event order is inferred from the runner-row index,
  strategy, or the fact that a steal was credited.

On December 5, a bounded calculation over the **1,405 retained bindings** and
the published admissions reproduced **74 complete PA contribution scores**,
with **73 supported comparison states**. PA 41 was the sole unresolved state.
Simple no-runner PAs already receive their supported state. Under PQA1 this
PA's comparison group would be **runner on first, two outs**; no score is
invented for its still unresolved immediate state.

The published and working evidence checkpoints had identical RDF SHA-256
`eb259ed0b331b2057ed7175983c313ab6ea5577d799c7e06481150a261eae340`
and query SHA-256
`736df289c32d02507864934ec94fb2e81de233e425581a03ba8fe5ba600d21ad`.
The original raw input was retired; no API acquisition was performed.

Retained proof directory, relative to the runtime state root:
`pipeline/evidence/mlb-game/823244/698003daec17457abfb2dedd4586d1b4/`.

| Existing census | SHA-256 |
| --- | --- |
| `runner-boundary-admission.source.json` | `ae3f46a99a8d2f3a716df0ded16e6180fc42bdea60362c5d5863ebc9b6c4d10e` |
| `pitch-count-admission.source.json` | `3a08d86a388282fd3f1e341397e99ce4598f5d68049b5a812f7d984be791233a` |
| `runner-resolution-admission.source.json` | `c2f2c9ffceb24acb8f2a565be1c32be4adb32b8f2e361b4307ab21386474a636` |

These source censuses support diagnosis and conformance provenance. Metric
state values must continue to come from admitted RDF and its prepared SQL.

## Official-rule check

MLB's [2026 Official Baseball Rules](https://mktg.mlbstatic.com/mlb/official-information/2026-official-baseball-rules.pdf)
9.07 governs stolen-base credit; 9.07(b) includes a catcher throw after receiving
a pitch. Rule 5.09(a)(2) governs a caught third strike, and 5.09(e) retires the
side after three outs. These rules do not state that every credited steal
finished before the start of the batter's consequence process. Nor do they
identify which pitch carried this steal. A valid completed advance before the
half ends is insufficient to establish the distinct immediate comparison
boundary. No strategy-based timing inference is proposed.

## Scope and existing evidence

1. Use the admitted opening outs and occupied-base state for every PAQ-A cohort
   in the existing reference scope. An already admitted C4 placement anchor at
   that boundary remains an analytical base, not an assertion of physical
   location. Missing or conflicting opening state remains unavailable.
2. Preserve all existing scoring, source-conformance, official-PA inventory,
   schedule, and full-reference requirements. No participation minimum is
   reintroduced. Undefined percentile denominators remain undefined.
3. Preserve the accepted immediate-boundary evidence for calculations that
   require it. PQA1 changes only PAQ-A's comparison context; it does not settle
   unknown consequence attribution, source histories, or other metrics.
4. If accepted, version the PAQ-A policy and its explanation, and let the
   existing NiFi Dashboard SQL owner regenerate the affected derived inputs
   and references from existing graph answers. No new term, predicate, source,
   lane, RML assertion, source validation relaxation, or RDF rebuild is needed.

The accepted [C2 boundary rule](../runner-continuity-boundary-projection/reviewed-design.md)
currently requires independently supported immediate pre-consequence state.
PQA1 would supersede that comparison-boundary choice **only for PAQ-A**.

| Evidence item | Treatment |
| --- | --- |
| PA opening out count and admitted occupancy/metric anchor | Already supplied by existing graph; reuse |
| Contribution score and complete season PA population | Existing derived products; preserve |
| Which pitch carried the independent steal | Not retained as an admitted relation here; unresolved, not inferred |
| New source fields or RDF vocabulary | None proposed |

```mermaid
flowchart LR
  S[Admitted PA opening base and out state] --> C[PAQ-A comparison group]
  P[Complete season PA population] --> C
  V[Existing contribution scores] --> R[Existing exact percentile calculation]
  C --> R
  R --> A[Existing selected-period player average]
```

This diagram describes a calculation over existing evidence, not new RDF.

Other observed reference blockers belong to the current admission/handoff
repairs or existing reviews. PAQ-2.1 still requires its accepted strict
defensive evidence; D4's recorded-act cards do not supply that component.
No additional reference formula change is proposed from this bounded case.
