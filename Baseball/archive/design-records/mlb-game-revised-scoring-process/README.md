# SR1B: contain the corrected scoring judgment separately

Status: **accepted December 6, 2026**. Decision published before implementation; see [user-decision.md](user-decision.md). This completes the implementation
design for the [accepted SR1 decision](../mlb-game-revised-official-result/README.md)
to preserve separate scoring judgments for game 824785, PA 47.

## Why the existing containment cannot simply be copied

The existing Single Process is an occurrent part of the original plate
appearance. Putting the new error judgment inside that same process would also
assert that the new judgment happened within the original PA. The two retained
responses establish different scoring accounts, but do not establish when or
where the correction occurred. Leaving timestamps absent does not remove the
claim made by occurrent parthood.

The accepted decision preserves the original Hit Judgment and Hit Decision.
SR1B proposes the remaining process-containment and correction-link choices
together. It introduces no classes or object properties.

## Proposed complete pattern

Preserve the original Single Process, its PA membership, Hit Judgment, Hit
Decision and source record without retyping or deleting them. Create a separate
Error Process containing the distinct Error Judgment, which outputs its own
Error Decision. The decision ICE is not an occurrent part of that process.
Do not make this corrected classification process part of the original PA or
game: their connection is through the scoring decisions about the play, not an
asserted occurrence within its original time span.

Treat the changed official scoring as a correction of the prior decision:
the Error Judgment **has input** the original Hit Decision and **has output**
the Error Decision. The original input link is a proposed semantic assertion,
not implied merely by using different IRIs. This is the specific additional
decision requested here. The existing rule input remains distinct from the
prior decision input. In CCO terms, this asserts that the correction uses the
earlier decision as a necessary input; it is stronger than merely calling the
new account later or different.

```mermaid
flowchart LR
  PA[Original plate appearance] -->|has occurrent part| S[Original Single Process]
  S -->|has occurrent part| H[Original Hit Judgment]
  H -->|has output| HD[Original Hit Decision]
  HD -->|is about| S
  E[Separate Error Process] -->|has occurrent part| J[Corrected Error Judgment]
  J -->|has input| HD
  J -->|has output| ED[Error Decision]
  ED -->|is about| E
  R[Revised source record ICE] -->|is about| E
  R -->|is about| J
  R -->|is about| ED
```

Relations above reuse `BFO_0000117` (has occurrent part), `BFO_0000132`
(inverse part relation where needed), `cco:ont00001921` (has input),
`cco:ont00001986` (has output), and `cco:ont00001808` (is about).
Do not copy the original named scorer, role realization, field location,
timestamps, or PA containment onto the correction. The official correction
supports a scoring judgment, but its particular agent and time remain unknown.

## Identity and source preservation

The original entities keep their identities. The correction's process,
judgment and decision are distinct entities keyed by the predecessor decision
and the normalized changed classification (`single` to `field_error` in this
named case), not a source hash or wording-only text difference. Repeated captures of the same
transition do not create additional judgments. A later different correction
would have a different predecessor and must have its own supported evidence.
Identifiers must not be used as evidence of chronological order.

A distinct revised source-record ICE retains the new scoring text and is about
the corrected process, judgment and decision. The old record and text remain
unchanged. NiFi retains both exact source/proof hashes and the selected
transition in its existing repair provenance. No raw source bytes are rewritten.

## Source inventory and bounded execution

Use only the retained old graph/census and recovered response pinned in SR1.
The old census says `single`; the new response says `field_error`, with zero
RBI. The batter and two scoring runners, their endpoints and the physical play
identity are unchanged. There is no mapped RBI-credit judgment to remove.

| Fact | Disposition |
| --- | --- |
| Original single, judgment, decision and record | Preserve as existing historical assertions |
| Revised error classification and text | Existing source field with changed content; use existing Error Process/Judgment/Decision/Record classes |
| Separate corrected process and decision-input chain | New identity/containment decision requested by SR1B |
| Runner movements, run outcomes, physical contact | Reuse existing identities; do not recreate their processes |
| Named correcting agent, correction time and place | Unresolved; do not infer from the game's scorer, field or source acquisition time |
| Other games or future source acquisition | Outside this retrospective execution scope |

After acceptance, generic selection can recognize this exact kind of verified
scoring transition from retained prior and revised evidence. Retrospective
promotion remains limited to 824785/47. Existing source-owned RML and SHACL,
NiFi's targeted transaction, and affected derived products own execution.
No database rebuild or removal of the original scoring history is needed.

## Query and conformance consequences

The PA's operative scoring result follows the supported correction chain from
its original decision to the terminal corrected decision. Traversal is limited
to this admitted correction pattern, not every judgment that consumes another
decision. Unmatched, cyclic, competing or ambiguous chains remain withheld.
Do not choose by IRI sorting or acquisition
time alone. Original and current judgments remain separately queryable.

B1 and metric evidence must match each result to its corresponding judgment
and decision types. A generic join must not use the old Hit Judgment as evidence
for an Error Process or count both classifications as two current PA results.
Update only owning checks to express this accepted pattern; missing named
agents/times must not be replaced with fabricated values to satisfy old shapes.

## Decision requested

Approve SR1B as one complete pattern: a separate corrected classification
process with no asserted PA/game containment, the original decision as an input
to the corrected judgment, distinct preserved source records, and current-result
selection through that explicit correction chain. SR1's already accepted
separate-judgment decision remains valid regardless of this review's outcome.
