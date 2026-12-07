# Historical design records

Accepted and rejected proposal packages move here with their disposition and
review history. They are not executable source modules and must not be imported
by RML, SHACL, SPARQL, serving, or UI code.

This directory is historical evidence, not a current implementation index or
continuation plan. A record's acceptance status describes the decision at the
time it was captured; later records or explicit repository rules may supersede
it. Use [`../../ROADMAP.md`](../../ROADMAP.md), the active subsystem READMEs,
and machine-readable contracts for current behavior. The list below highlights
important records but is not intended to enumerate every archived package.

- [SR1B](mlb-game-revised-scoring-process/README.md), accepted December 6, 2026: preserve the original scoring account and add the separate corrected process and decision-input chain for 824785/47.
- [RV2](mlb-abs-review-evidence/README.md), accepted December 6, 2026: independently promoted explicit ABS observations and exact canonical-review correspondence, with bounded 2026 execution.
- [H11](mlb-game-completed-history-dependency-isolation/README.md), accepted December 6, 2026: three independently completed scoring histories before later unrelated defects.
- [F6H](mlb-game-f6-personal-history-reuse/README.md), accepted December 6, 2026: accepted F6 recognition reused in history selection; three exact 823172 histories.
- [PQA1](paq-a-start-state-comparison/README.md), accepted December 5, 2026: uniform PA-opening comparison cohorts for PAQ-A; existing contribution scoring and complete reference population preserved.
- [RV1](mlb-game-reviewed-pitch-completion/README.md), accepted December 5, 2026: explicitly overturned called-pitch reviews through the existing M2 policy, with scoped agency transfers and retained-input targeted completion.
- [C4](metric-placement-boundary-anchor/README.md), accepted December 5, 2026: zero-credit metric projection from supported adjudicated placement, preserving physical-location and order requirements.
- [D4](recorded-defensive-observation-products/README.md), accepted December 5, 2026: separately identified recorded-act/agent means for the public defensive cards; preserve strict products and PAQ-2.1.
- [H8R](mlb-game-h8-retrospective-history-inventory/README.md), accepted December 4, 2026: four exact retained histories in games 823555 and 823897 through three unchanged maps; bounded inventory extension only, no acquisition or rebuild.
- [D3](mlb-game-defensive-indifference-completion/README.md), accepted December 3, 2026: retained-input completion of existing defensive-indifference classifications outside EG1's old fixed inventory; no acquisition or selector change.
- [A3, A2R and A3R](mlb-game-contact-membership-completion/README.md), accepted December 3, 2026: scoped offensive-source completion under the exact retained review.
- [H6A–D](mlb-game-history-selection-completion/README.md), accepted December 3, 2026: scoped offensive-source completion under the exact retained review.
- [H7](mlb-game-history-without-clock-measurement/README.md), accepted December 3, 2026: scoped offensive-source completion under the exact retained review.
- [H8A–C](mlb-game-final-review-effect-completion/README.md), accepted December 3, 2026: scoped offensive-source completion under the exact retained review.
- [H9A–C](mlb-game-history-anchor-completion/README.md), accepted December 3, 2026: scoped offensive-source completion under the exact retained review.
- [H10A and H10B](mlb-game-duplicate-runner-observation/README.md), accepted December 3, 2026: scoped offensive-source completion under the exact retained review.

- [Q4L](mlb-game-legacy-batter-act-identity-reuse/README.md), accepted
  December 3, 2026: preserve corroborated Batter Act identities and complete
  matching retained-input count-award/official-credit dependencies.
- [EG4N](mlb-game-initial-batter-credit-normalization/README.md), accepted
  December 3, 2026: initial lineup-prefix normalization before one actual-batter
  replacement, with one targeted official-PA-credit addition.
- [K3A and K3B](mlb-game-terminal-compound-selection/README.md), accepted
  December 3, 2026: terminal compound selection and corroborated runner-chain
  evidence, with five retained-input targeted additions.
- [K2](mlb-game-compound-selection-completion/README.md) and
  [A2](mlb-game-offensive-attribution-completion/README.md), accepted December 3, 2026:
  reviewed/foul-tip compound selection and 17 targeted result additions; retained-input
  discovery and completion of existing offensive error/award patterns.

- [EG6A/B/C](mlb-game-empty-game-final-boundaries/README.md), accepted October 12, 2026:
  remaining Empty Games attribution, generic source selections and called-game census.

- [EG2](mlb-game-empty-game-remaining-selections/README.md),
  [EG3](empty-game-uncaught-strike-entry/README.md),
  [EG4](mlb-game-official-pa-credit/README.md), and
  [EG5](mlb-game-secondary-error-attribution/README.md), accepted October 9, 2026:
  targeted Empty Games selection, running-entry and scoring-credit repairs.

- [W4](mlb-game-automatic-ball-walk-award/README.md), accepted October 6, 2026:
  automatic fourth-ball walk completion through the existing adjudication pattern.

- [EG1](mlb-game-empty-game-completion/README.md) and
  [BK1](mlb-game-balk-runner-attribution/README.md), accepted October 5, 2026:
  targeted Empty Game completion and separately recorded balk attribution,
  preserving existing RDF and introducing no ontology terms or properties.

- [`replay-review/`](replay-review/) â€” accepted on 2026-08-05 and implemented
  in the authoritative ontology and MLB game source module.
- [`game-season-process-and-team-context/`](game-season-process-and-team-context/)
  â€” accepted on 2026-08-28; classifies games and seasons as processes and
  reuses occupation-role organizational context for team membership.
- [`plate-appearance-batter-role-realization/`](plate-appearance-batter-role-realization/)
  â€” accepted on 2026-08-28; restores the generic Batter Act as the realization
  grain for the career-persistent Batter Role.
- [`ice-direct-values-and-units/`](ice-direct-values-and-units/) â€” accepted on
  2026-08-29; authorizes direct ICE values and direct unit/reference-system use.
- [`mlb-organizations/`](mlb-organizations/) â€” accepted on 2026-08-29; admits
  the reviewed season classes while preserving the organization blockers.
- [`mlb-people/`](mlb-people/) â€” accepted on 2026-08-29 as a de-duplication and
  gap record; it authorizes no standalone mapping.
- [`mlb-transactions/`](mlb-transactions/) â€” accepted on 2026-08-29; admits the
  reviewed Trade and Uniform Number Assignment classes and record pattern.
- [`mlb-venues/`](mlb-venues/) â€” accepted on 2026-08-29 as a de-duplication and
  gap record; it authorizes no standalone mapping.
- [`ontology-curation-debt-repair/`](ontology-curation-debt-repair/) â€” accepted
  on 2026-08-29; authorizes the reviewed repairs and hosting function.
- [`realist-geometry-foundations/`](realist-geometry-foundations/) â€” accepted on
  2026-08-29; admits Angle Quality and Distance Quality.
- [`statcast-nonduplicate/`](statcast-nonduplicate/) â€” accepted on 2026-08-29;
  authorizes the reviewed ontology term but no Statcast executable artifacts.
- [`mlb-reference-source-ownership/`](mlb-reference-source-ownership/) â€”
  accepted on 2026-08-29; assigns independently promoted MLB reference facts
  to detachable organization, people, venue, and transaction modules.
- [`mlb-venue-field-dimension-foot-unit/`](mlb-venue-field-dimension-foot-unit/)
  â€” accepted on 2026-08-29; fixes feet as the unit for the five venue field
  dimensions while retaining the source-specific geometry gate.
- [`mlb-organizations-source-contract/`](mlb-organizations-source-contract/)
  â€” accepted on 2026-08-29; authorizes the solid organizations source-specific
  RML/SHACL shape while retaining its affiliation blockers.
- [`mlb-people-source-contract/`](mlb-people-source-contract/) â€” accepted on
  2026-08-29; authorizes the solid people identity, name, height, and birth
  source shape while retaining the reviewed blocked fields.
- [`mlb-venues-source-contract/`](mlb-venues-source-contract/) â€” accepted on
  2026-08-29; authorizes the solid venue and field-distance source shape using
  CCO Foot while retaining the reviewed blocked fields.
- [`mlb-transactions-source-contract/`](mlb-transactions-source-contract/)
  â€” accepted on 2026-08-29; authorizes the information-layer transaction shape
  and conditional Death gate while retaining Trade and number blockers.
- [`FINAL-MLB-RML-REVIEW.md`](FINAL-MLB-RML-REVIEW.md) - accepted on
  2026-08-30; consolidates nineteen accepted source-independent design records
  for canonical Days, temporal Role histories, grounded transaction events,
  people SDCs, and venue parts, Functions, and Qualities. The decision admits
  nineteen class IRIs and no new object properties; executable source mappings
  remain gated by source-specific Mermaid review.
  The machine-readable aggregate decision is preserved in
  [`final-mlb-rml-review/`](final-mlb-rml-review/).
- [`mlb-game-measurement-classification-lifecycle-2026-08-31/`](mlb-game-measurement-classification-lifecycle-2026-08-31/)
  â€” accepted on 2026-08-31; fixes the evidence-equivalence gate,
  evaluation-local Process Profile pattern, classification-dependent pitch and
  batted-ball kinds, offseason temporal parts, and the bounded semantic-freeze
  generator repair.
- [`nifi-control-plane-hardening/`](nifi-control-plane-hardening/) â€” accepted
  on 2026-09-01 and subsequently superseded when the old NiFi flow was deleted.
  It is retained only as failure history. Do not restore its global control
  plane or use its handoff as an implementation plan; current NiFi contracts
  live under source modules, [`../../infra/nifi/`](../../infra/nifi/), and
  [`../../serving/`](../../serving/).

- [December 6 repair implementation ownership](metric-repair-implementation-batch-2026-12-06/README.md) consolidates the already accepted SR1B/RV2/H11/F6H scopes for the existing Git gate.
