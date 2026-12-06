# Proposal catalog

This is the only active proposal directory in BaseballO. Each unresolved source
or ontology extension receives one self-contained subdirectory containing its
field inventory, de-duplication decisions, source-independent Mermaid, proposed
axioms and annotations when needed, review notes, and a machine-readable
`review.json`. Start that record from
[`../governance/templates/proposal-review.json`](../governance/templates/proposal-review.json).
When a package enters review, each artifact is recorded as an exact
`{path, sha256}` object; bare paths do not satisfy the gate.

The governing lifecycle is documented in
[`../governance/README.md`](../governance/README.md). Active proposals are
design-only: their review status may be `draft` or `under-review`, never
`accepted`. An explicit ontologist decision is recorded before the package is
moved to [`../archive/design-records/`](../archive/design-records/). Executable
implementation begins in a later change from that archived decision.

Proposal vocabulary is review-only. It may not appear in executable RML,
SHACL, SPARQL contracts, serving schemas, or UI code while the proposal is
active. Acceptance is not inferred from successful validation, an instruction
to continue, lack of objection, or implementation speed. Accepted proposals
move to `archive/design-records/`; rejected proposals remain archived with
their rejection rationale so they cannot be accidentally revived.

## Remaining-card decisions accepted December 5

PQA1 and RV1 were explicitly accepted December 5 and moved to the design-record
archive. Their decision records are published before implementation. They do
not accept other open metric or source decisions.

| Package | Exact decision |
| --- | --- |
| [PQA1: PAQ-A opening-state comparison](../archive/design-records/paq-a-start-state-comparison/README.md) | Use one consistent admitted PA-start comparison boundary for every PAQ-A observation; contribution scoring and the complete reference population stay unchanged. Preserve immediate-boundary evidence separately for calculations that require it. |
| [RV1: explicitly overturned pitch reviews](../archive/design-records/mlb-game-reviewed-pitch-completion/README.md) | Extend the accepted M2 pattern to completed overturns, leaving unknown original content generic. Reuse the operative counted judgment and disclose the narrowly scoped original-umpire agency transfers/removals. This does not settle review mechanism or legal-eligibility denominators. |

## Metric decisions accepted December 5

The user explicitly approved C4 and D4 on December 5. Their decisions are
archived and published before implementation; the active roadmap tracks delivery.

| Package | Decision and boundary |
| --- | --- |
| [C4: placement metric anchor](../archive/design-records/metric-placement-boundary-anchor/README.md) | Use the existing adjudicated second-base placement as a zero-credit analytical anchor when order and the complete history support it. No physical location inference; pinch-runner transfer remains separate. |
| [D4: recorded defensive observations](../archive/design-records/recorded-defensive-observation-products/README.md) | Offer explicitly labeled recorded-act and recorded-defender averages on the two public cards, with sample coverage and separate identities. Preserve strict metrics and the PAQ-2.1 tie-breaker. This answers a narrower question, not completion of the exhaustive-action population. |

## Accepted decisions and implementation status

[SR1: separate scoring judgments](../archive/design-records/mlb-game-revised-official-result/README.md)
was accepted December 5 for game 824785, PA 47: preserve the original hit
judgment and source evidence, and represent the corrected error judgment
separately. Implementation follows the separately published decision, using
accepted terms and supported provenance. PA 70's independent running addition
has already completed; it does not claim that PA 47 is repaired.

[SR1B: corrected scoring process](mlb-game-revised-scoring-process/README.md)
proposes the remaining containment and correction-chain pattern. It preserves
the original scoring history and connects the distinct corrected judgment to
its predecessor decision using existing input/output relations, without placing
the correction inside the original PA. It is under review, not implemented.

[RV2: explicit ABS review evidence](mlb-abs-review-evidence/README.md) proposes
a detachable MLB Savant evidence product and an exact post-promotion
correspondence to existing review identities. Five retained reviews in game
822773 have matching explicit ABS observations. The proposed scope starts
with that fixture and then permits bounded incremental completion for already
promoted 2026 regular-season games. It adds no ontology terms and preserves the
existing MLB-game graphs. It is a draft, not an accepted source or identity
policy. Traditional-review classification and Review Dependence's complete
legal-decision denominator remain separate open work; see the
[review delivery note](graph-native-metric-suite-batch-review/review-player-delivery-2026-12-06.md).

[H11: completed-history dependency isolation](mlb-game-completed-history-dependency-isolation/README.md)
proposes preserving three independently completed scoring histories before a
later unrelated missing-anchor or review defect. It specifies the generic
future selection rule and exact retained execution keys for 823144, 822842 and
823814, while classifying eight other unresolved games outside that scope.
H6B's accepted clock-only isolation does not cover these new conditions. H11
is a draft; no executable selector or RDF has changed under this package.

[F6H: F6 recognition in personal histories](mlb-game-f6-personal-history-reuse/README.md)
proposes reusing the unchanged accepted one-runner error-advance recognizer in
the history selector, with three exact retained scoring histories in 823172.
F6 already interprets that event for counted fouls; this draft requests the new
history-selection use and targeted execution. It does not cover arbitrary
errors or the two error-scoring runners in 822762. No implementation is recorded.

The December 4 [H8R decision](../archive/design-records/mlb-game-h8-retrospective-history-inventory/README.md)
is accepted and archived. It extends H8's retrospective inventory by four exact
retained histories in games 823555 and 823897, using three unchanged maps for
26 candidate missing triples. Implementation and execution remain tracked in
the [active roadmap](../ROADMAP.md#bulk-rml-repair-implementation-december-4).

EG2-EG5 were explicitly accepted on October 9 and moved to the
[design-record archive](../archive/design-records/README.md). The
[active roadmap](../ROADMAP.md#empty-games-complete-population-execution-plan)
tracks their implementation; they no longer await review.

Accepted and rejected packages live in the
[design-record archive](../archive/design-records/README.md). Their READMEs
record the scope and evidence at the time of review; they are not live work
queues. The [MLB game repair plan](../sources/mlb-game/review/rml-audit-2026-10-03.md#current-repair-plan-and-scope)
and its [October 4 closure](../sources/mlb-game/review/rml-audit-2026-10-03.md#six-item-repair-implementation-october-4)
track implementation and targeted promotions. Use
[metric readiness](../serving/METRIC-READINESS.md) for downstream populations.

Recent accepted packages include:

| Decision | Accepted scope |
| --- | --- |
| [W4](../archive/design-records/mlb-game-automatic-ball-walk-award/README.md) | Adjudicated automatic fourth-ball walk awards and targeted additions |
| [EG1](../archive/design-records/mlb-game-empty-game-completion/README.md) | Bounded existing-pattern additions for the inventoried Empty Game exclusions |
| [BK1](../archive/design-records/mlb-game-balk-runner-attribution/README.md) | Separately recorded balk attribution and targeted additions |
| [F8](../archive/design-records/mlb-game-foul-substitution-review-completion/README.md) | Counted-foul substitutions and paired reviews |
| [P1](../archive/design-records/mlb-game-actual-pitcher-participation/README.md) | Actual pitching participation across a replacement |
| [H4](../archive/design-records/mlb-game-runner-review-completion/README.md) | Runner-review completion |
| [O1](../archive/design-records/mlb-game-placement-replacement-overlap/README.md) | Supported placement-to-pinch-runner history overlap |
| [W3](../archive/design-records/mlb-game-final-award-selection/README.md) | Final award selection |
| [F7](../archive/design-records/mlb-game-prepitch-batter-chain/README.md) | Pre-pitch batter replacement chain |
| [F6](../archive/design-records/mlb-game-error-count-prefix/README.md) | Error-count prefix |
| [F5/D2](../archive/design-records/mlb-game-foul-defense-selection-repair/README.md) | Foul and defensive selection repair |

The [metric suite batch review](graph-native-metric-suite-batch-review/README.md)
retains the original research inventory. Subsequent accepted decisions
supersede its older open questions; its draft status grants no additional
semantic approval. The accepted source-independent MLB review remains in
[FINAL-MLB-RML-REVIEW.md](../archive/design-records/FINAL-MLB-RML-REVIEW.md).

## Accepted defensive-indifference completion

[D3: defensive-indifference completion](../archive/design-records/mlb-game-defensive-indifference-completion/README.md)
was explicitly accepted December 3, 2026 for retained-input execution of the already accepted D2 mapping outside
EG1's fixed repair inventory. The verified 822711/75 witness lacks one existing
act classification; its movement and outcome are already present. No new
meaning, selector, acquisition or database rebuild is authorized. Implementation
follows the separately published acceptance record.

## Recently accepted execution batch

[A3 contact membership and A2R/A3R source recovery](../archive/design-records/mlb-game-contact-membership-completion/README.md)
are accepted execution scopes for current offensive exclusions. A3 reuses the
unchanged accepted contact-membership selector; A2R and A3R separately cover
bounded recovery of identified missing inputs. The package inventories 70
contact candidates, with two verified retained witnesses and explicit limits
for uninspected cases. A3 and A2R/A3R were explicitly accepted December 3,
2026; their archived scope governs execution.

The companion history review accounts for all eighteen diagnosed Reach
coalescence PAs with missing history support. These packages were explicitly accepted December 3, 2026;
selection candidates are not claims of completed RDF additions or full metric
population.

| Decision | Review boundary |
| --- | --- |
| [H6](../archive/design-records/mlb-game-history-selection-completion/README.md) | Walk-off scoring, independent valid history endpoints, complete earlier halves of called games, and reconciled intentional-award overlap; 73 supported selection candidates in five games |
| [H7](../archive/design-records/mlb-game-history-without-clock-measurement/README.md) | One fully reconciled personal history with an unmeasured interval while its unreliable entry clock remains unavailable |
| [H8](../archive/design-records/mlb-game-final-review-effect-completion/README.md) | Three narrowly specified final review effects; eight supported history candidates |
| [H9](../archive/design-records/mlb-game-history-anchor-completion/README.md) | Fourth-ball action association, a counted catcher pickoff out at home, and explicit pinch-runner overlap |
| [H10](../archive/design-records/mlb-game-duplicate-runner-observation/README.md) | H10A preserves both source records while correcting duplicate movement assertions; H10B separately proposes binary Reach credit from an independently adjudicated single and complete safe history, without assigning hit/error distances |

[K2: compound-result selection completion](../archive/design-records/mlb-game-compound-selection-completion/README.md)
and [A2: offensive attribution completion](../archive/design-records/mlb-game-offensive-attribution-completion/README.md)
were explicitly accepted December 3 and moved to the design-record archive.
K2 covers two generic selector repairs and 17 targeted result additions; A2
covers pattern-level retained-input completion of existing secondary-error and
Walk/HBP award mappings across regular-season offensive exclusions.

[K3: terminal compound selection](../archive/design-records/mlb-game-terminal-compound-selection/README.md)
was explicitly accepted December 3 as K3A and K3B. K3A covers four corroborated cases:
separating earlier movements from the final double play, an explicit pickoff,
and explicit batter interference. K3B asks whether a fully reconciled runner
chain and official compound result suffice when prose omits the runner's out.
Both decisions are archived; implementation follows the published acceptance.

[EG4N: initial lineup change versus actual-batter replacement](../archive/design-records/mlb-game-initial-batter-credit-normalization/README.md)
was explicitly accepted December 3. It clarifies EG4's repeated-replacement exclusion. In the retained
822918/48 witness, an untouched initial lineup change precedes one replacement
between actual batters, separated by an automatic strike. The package proposes
generic normalization and one targeted official-credit addition, with no new
ontology terms or attribution rule. Implementation follows the published decision.

[Q4L: preserve established Batter Act identities](../archive/design-records/mlb-game-legacy-batter-act-identity-reuse/README.md)
was explicitly accepted December 3. It covers a bounded family of retained-input offensive repairs:
preserve a uniquely corroborated terminal batter's legacy act and its children,
add a missing count-award participant and accepted dependencies, and complete
official credit. The exact 822918/48 witness exposes why four credit maps alone
cannot complete B1. Matching cases share one authorization; conflicting
or other legacy-act patterns remain excluded.

[EG6A/B/C](../archive/design-records/mlb-game-empty-game-final-boundaries/README.md)
were accepted together on October 12 and moved to the design-record archive.

The packages below are all **under review** with a null ontologist decision.
They are design-only and authorize no ontology, RML, SHACL, acquisition, RDF,
SQL, or UI change. Each link keeps one answerable modeling boundary visible;
the Mermaid shows candidate world-side structure and the competency questions
list the decisions still required.

The attribution review has a separately accepted and implemented
[A1 contact-play parthood slice](../archive/design-records/mlb-game-batted-runner-resolution-containment/README.md).
Its remaining state, destination and non-contact patterns stay in the active
review; that package's null decision does not undo the archived partial decision.

### Implementation gates

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Season plans without complete phases](mlb-organizations-season-plan-without-phase/README.md) | [shape](mlb-organizations-season-plan-without-phase/source-independent-mermaid.md) | [decisions](mlb-organizations-season-plan-without-phase/competency-questions.md) |
| [Transaction person resource kind](mlb-transactions-person-resource-kind/README.md) | [shape](mlb-transactions-person-resource-kind/source-independent-mermaid.md) | [decisions](mlb-transactions-person-resource-kind/competency-questions.md) |
| [Occurrent evidence in authority products](authority-graph-occurrent-evidence-placement/README.md) | [shape](authority-graph-occurrent-evidence-placement/source-independent-mermaid.md) | [decisions](authority-graph-occurrent-evidence-placement/competency-questions.md) |

### MLB game and shared baseball ontology gaps

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Deferred MLB-game measurements](mlb-game-deferred-measurements/README.md) | [shape](mlb-game-deferred-measurements/source-independent-mermaid.md) | [decisions](mlb-game-deferred-measurements/competency-questions.md) |
| [Batter-consequence attribution for TFS and PAQ-2](mlb-game-batter-consequence-attribution/README.md), with [resolution/award links accepted separately](../archive/design-records/mlb-game-resolution-award-links/README.md) | [shape](mlb-game-batter-consequence-attribution/source-independent-mermaid.md) | [decisions](mlb-game-batter-consequence-attribution/competency-questions.md) |

### MLB people gaps

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Uniform-number evidence](mlb-people-uniform-number/README.md) | [shape](mlb-people-uniform-number/source-independent-mermaid.md) | [decisions](mlb-people-uniform-number/competency-questions.md) |
| [MLB debut evidence](mlb-people-debut-evidence/README.md) | [shape](mlb-people-debut-evidence/source-independent-mermaid.md) | [decisions](mlb-people-debut-evidence/competency-questions.md) |
| [Draft evidence](mlb-people-draft-evidence/README.md) | [shape](mlb-people-draft-evidence/source-independent-mermaid.md) | [decisions](mlb-people-draft-evidence/competency-questions.md) |

### MLB organization gaps

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Alternate organization names](mlb-organizations-alternate-names/README.md) | [shape](mlb-organizations-alternate-names/source-independent-mermaid.md) | [decisions](mlb-organizations-alternate-names/competency-questions.md) |
| [Provider organization codes](mlb-organizations-provider-codes/README.md) | [shape](mlb-organizations-provider-codes/source-independent-mermaid.md) | [decisions](mlb-organizations-provider-codes/competency-questions.md) |
| [Provider status](mlb-organizations-provider-status/README.md) | [shape](mlb-organizations-provider-status/source-independent-mermaid.md) | [decisions](mlb-organizations-provider-status/competency-questions.md) |
| [First-year evidence](mlb-organizations-first-year-evidence/README.md) | [shape](mlb-organizations-first-year-evidence/source-independent-mermaid.md) | [decisions](mlb-organizations-first-year-evidence/competency-questions.md) |
| [Season format flags](mlb-organizations-season-format-flags/README.md) | [shape](mlb-organizations-season-format-flags/source-independent-mermaid.md) | [decisions](mlb-organizations-season-format-flags/competency-questions.md) |
| [Season counts](mlb-organizations-season-counts/README.md) | [shape](mlb-organizations-season-counts/source-independent-mermaid.md) | [decisions](mlb-organizations-season-counts/competency-questions.md) |
| [Qualification thresholds](mlb-organizations-qualification-thresholds/README.md) | [shape](mlb-organizations-qualification-thresholds/source-independent-mermaid.md) | [decisions](mlb-organizations-qualification-thresholds/competency-questions.md) |

### MLB venue gaps

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Azimuth geometry](mlb-venues-azimuth/README.md) | [shape](mlb-venues-azimuth/source-independent-mermaid.md) | [decisions](mlb-venues-azimuth/competency-questions.md) |
| [Elevation, unit, and datum](mlb-venues-elevation/README.md) | [shape](mlb-venues-elevation/source-independent-mermaid.md) | [decisions](mlb-venues-elevation/competency-questions.md) |
| [Time-zone evidence](mlb-venues-time-zone/README.md) | [shape](mlb-venues-time-zone/source-independent-mermaid.md) | [decisions](mlb-venues-time-zone/competency-questions.md) |
| [Address evidence](mlb-venues-address-evidence/README.md) | [shape](mlb-venues-address-evidence/source-independent-mermaid.md) | [decisions](mlb-venues-address-evidence/competency-questions.md) |
| [Contact evidence](mlb-venues-contact-evidence/README.md) | [shape](mlb-venues-contact-evidence/source-independent-mermaid.md) | [decisions](mlb-venues-contact-evidence/competency-questions.md) |
| [Provider active status](mlb-venues-provider-status/README.md) | [shape](mlb-venues-provider-status/source-independent-mermaid.md) | [decisions](mlb-venues-provider-status/competency-questions.md) |

### MLB transaction gaps

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Death code](mlb-transactions-death-code/README.md) | [shape](mlb-transactions-death-code/source-independent-mermaid.md) | [decisions](mlb-transactions-death-code/competency-questions.md) |
| [Uniform-number code](mlb-transactions-uniform-number-code/README.md) | [shape](mlb-transactions-uniform-number-code/source-independent-mermaid.md) | [decisions](mlb-transactions-uniform-number-code/competency-questions.md) |

### Statcast restart

| Review boundary | Mermaid | Questions |
| --- | --- | --- |
| [Pitch Speed Process Profile](statcast-pitch-speed-process-profile/README.md) | [shape](statcast-pitch-speed-process-profile/source-independent-mermaid.md) | [decisions](statcast-pitch-speed-process-profile/competency-questions.md) |
| [Bat-tracking geometry](statcast-bat-tracking-geometry/README.md) | [shape](statcast-bat-tracking-geometry/source-specific-mermaid.md) | [decisions](statcast-bat-tracking-geometry/competency-questions.md) |
| [Arm-angle geometry](statcast-arm-angle-geometry/README.md) | [shape](statcast-arm-angle-geometry/source-specific-mermaid.md) | [decisions](statcast-arm-angle-geometry/competency-questions.md) |
| [Batted-ball expectancy](statcast-batted-ball-expectancy/README.md) | [shape](statcast-batted-ball-expectancy/source-specific-mermaid.md) | [decisions](statcast-batted-ball-expectancy/competency-questions.md) |
| [Run and win expectancy](statcast-run-win-expectancy/README.md) | [shape](statcast-run-win-expectancy/source-specific-mermaid.md) | [decisions](statcast-run-win-expectancy/competency-questions.md) |
| [Defensive alignment](statcast-defensive-alignment/README.md) | [shape](statcast-defensive-alignment/source-specific-mermaid.md) | [decisions](statcast-defensive-alignment/competency-questions.md) |

The already accepted MLB organizations, people, venues, and transactions
source contracts are preserved in
[`../archive/design-records/`](../archive/design-records/).

The required progression is:

1. competency questions and source evidence;
2. field-level de-duplication inventory;
3. source-independent Mermaid shapes;
4. ontologist review;
5. accepted `review.json` archived in a separate change;
6. accepted ontology and identity changes;
7. source-specific Mermaid review and explicit ontologist acceptance;
8. source-specific RML and SHACL implementation;
9. one-record and one-game semantic proof; and
10. bounded corpus promotion.

Generated Mermaid from finished RML is a regression artifact, not a substitute
for pre-implementation review. The current semantic baseline is frozen and
unratified; an existing executable artifact is not itself evidence that its
pattern was accepted.

F9 counted-foul completion, M1 error-step credit, and P1 count-interval ordering
were accepted together on October 12, 2026 and moved to the design-record archive.
Implementation follows the separate acceptance commit.
