# SR1: changed official result in game 824785, PA 47

The user accepted **separate scoring judgments** on December 5, 2026. Preserve
the original hit judgment and its decision; represent the corrected error
judgment separately, retaining the earlier source evidence. See the exact
[user decision](user-decision.md). Record and publish this acceptance before
implementing its consequences. Existing pattern constraints still govern the
result, judgment, decision and provenance links; the choice does not authorize
invented agents, times, relations or a corpus rebuild.

The existing additive repair has already completed the independent
defensive-indifference fact at PA 70 without changing PA 47. The analysis below
retains the alternatives originally presented; the in-place judgment-retyping
alternative was not selected.

## Recorded difference

The retained promoted graph classifies Brandon Valenzuela's result as a single.
The separately authorized recovered MLB response reports a fielding error and
zero RBI. The batter reaches first and the same two runners score in both
accounts. This is a changed source assertion, not an absent RML selection.
Adding the new error classification to the existing hit classification causes
the existing batting conformance check to reject the attempted addition.

| Evidence | SHA-256 |
| --- | --- |
| Promoted `2ea5b81403924fd28936d3c8323a5873/authoritative-with-addition.nt` | `992bbdfc3d0cb5ee754e16f2581d7edd2d3675e922dc4a082d9a828c43c17ecd` |
| Its retained `batting-admission.source.json` | `9a75f3ddf16ed9f21eb20f9a7ca7d10a2f88dbbcaa79cb731548abd270352cb3` |
| Recovered `targeted-offensive-witness-0dff4ae982d466b5d0b0/input.json` | `96807725c84fb108099e4da34d1b5026aa93caa11c61c18435d4325ba3b4e0cc` |
| Recovered input's `acquisition.json` | `6e78f4624aefa733bd37449bca3a2e834c4192398edece0f2095d79bacc0c2b3` |

The graph and admission files are under the runtime state's
`pipeline/evidence/mlb-game/824785/`; the response and acquisition receipt are
under `pipeline/quarantine/mlb-game/824785/`. They remain unchanged.
The current retained source result is:

> Brandon Valenzuela reaches on a throwing error by second baseman Jeremiah Jackson. Kazuma Okamoto scores. George Springer scores.

## Exact classification conflict

In this table, `pa` means
`https://baseballontology.org/data/game/824785/plate-appearance/47/`,
`base` means `https://baseballontology.org/`, and `data` means its `data/` namespace.
These are the four existing assertions that conflict with an in-place
current-result correction. The replacement column is a conditional preview,
not an accepted identity decision or executable update.

| Subject | Predicate | Existing object | Corresponding existing error pattern |
| --- | --- | --- | --- |
| `pa:result` | `rdf:type` | `base:SingleProcess` | `base:ErrorProcess` |
| `pa:judgment/result` | `rdf:type` | `base:HitJudgmentAct` | `base:ErrorJudgmentAct` |
| `pa:judgment/result` | `cco:ont00001921` (has input) | `data:rule/hit` | `data:rule/error` |
| `pa:decision/result` | `rdf:type` | `base:HitDecisionICE` | `base:ErrorDecisionICE` |

There are no mapped RBI-assignment judgments in this retained game to remove.
The existing contact play already contains the result and the batter's safe
reach. Its memberships for the two scoring resolutions are absent; the accepted
contact selector supports them, but they must not be used to conceal the
classification conflict. Exact additional dependency facts must be enumerated
by the existing scoped mapper after the identity decision below.

## Field inventory and preservation

| Source field / graph fact | Disposition |
| --- | --- |
| `result.eventType`, existing result type | Changed assertion in the same source lane; not a new source or new class |
| Hit/error judgment, decision and prescribing rule | Existing terms; whether this is correction of one represented judgment or a distinct later judgment remains unresolved |
| `result.description`, runner event text | Existing source-record evidence. Preserve the old strings and bytes; do not overwrite them or silently mix response versions on one ICE |
| Runner identities, endpoints and two runs | Existing facts; preserve their identities and supported outcomes |
| `result.rbi = 0` | No positive RBI assertion; do not invent a zero-RBI process or remove nonexistent credit |
| Contact memberships | Existing accepted pattern; bounded completion can follow resolution of the changed result |
| Date, identity and agent of a later rescoring act | Not established by the difference between API responses; do not invent them |

## Identity decision and implementation boundary

The accepted IRI policy supplies one result identity per PA and separates the
result process, scoring judgment, decision ICE and source record. It does not
settle identity across revised official responses. Two possible situations must
remain distinct: a correction to our inaccurate representation of one judgment,
and a genuine later scoring judgment with a different decision. The response
difference alone does not decide between them.

The ontologist chose distinct judgments while retaining the earlier evidence.
Do not apply the table's three judgment/decision replacements: the original
Hit Judgment, its Hit Decision and hit-rule input must remain. The error
judgment and its decision must be distinct. The result classification and
its links must be checked against the accepted pattern before implementation;
the choice does not authorize a new process identity policy by implication.
No invented time, named agent or supersession relation is licensed. No new
object property is proposed.

The existing source-independent pattern is shown for reference; each distinct
judgment has its own decision. It does not settle unrepresented chronology:

```mermaid
flowchart LR
  record[Source record ICE] -->|is about| result[Institutionally counted result process]
  record -->|is about| judgment[Scoring judgment act]
  judgment -->|occurrent part of| result
  judgment -->|has output| decision[Scoring decision ICE]
  decision -->|is about| result
  judgment -->|has input| rule[Scoring rule]
```

Any eventual SR1 execution must use the retained inputs and this PA only,
preserve unrelated RDF, retain the prior evidence and original source bytes,
and refresh only affected source proofs, indexes and metric products through
NiFi. It does not authorize acquisition, whole-game replacement, a database
rebuild, new terms, or a general rescoring identity policy by implication.

## Original review questions

1. Should a source revision be represented as a correction of the existing
   judgment/decision, or should the earlier judgment remain and the changed
   decision receive a distinct supported adjudication pattern?
2. What accepted source-record identity/provenance treatment should distinguish
   the old and revised accounts without rewriting or conflating their text?

The response settles the first question in favor of separate judgments and
requires preservation of earlier source evidence. Engineering must reuse
accepted provenance patterns or record an exact remaining modeling gap; it may
not silently overwrite the old source record. This package does not claim
PA 47 is repaired.
