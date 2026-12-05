# Graph-native metric suite

This suite implements 20 metric calculations: 19 public metrics and backend-only
Role Realization Breadth. It is separate from PAQ-1 and
the existing Empty Game Explorer queries. The canonical catalog and shared
availability requirements are `sparql/metrics/metric-catalog.json` and
`sparql/metrics/gap-register.json`.

This is the calculation contract, not a live release report. Use
[metric readiness](METRIC-READINESS.md) for current populations and pending SQL
publication, and [component ownership](METRIC-SUITE-IMPLEMENTATION.md) for the
implemented serving path. The dated implementation notes below preserve how
the contract developed; their early limited-result captures are historical.

## Calculation contract

The kernels in `sparql/serving/metric-kernels/` consume **admitted SPARQL
bindings**, not MLB JSON or source event labels. They are derived SQL-serving
calculations, registered as such in `sparql/source-scope-catalog.json`.
`scripts/generate_metric_suite.py --check` detects drift from their generator.
The `authoritativeQuery` catalog field identifies the canonical calculation
query; it does not claim that an empty VALUES template extracts source facts.

`serving/metric_suite.py` validates identities, executes the kernels and
retains rational numerators and denominators as arbitrary-precision decimal
strings. Fractions are reduced before persistence. Sorting and tie comparison
use exact rational arithmetic; display rounding is the last step. SPARQL
uses integer cross multiplication for percentile comparisons.

| Metric | Implemented calculation |
| --- | --- |
| TFS | Sum retained progress minus direct destruction and opportunity erosion. |
| PAQ-2 | Exact TFS midrank in the complete season reference population. |
| PAQ-A | Same percentile calculation within the declared admitted PA-start base/out cohort (PQA1). |
| Offensive Reach | Number of distinct trajectories receiving positive attributed progress. |
| Hidden Help Rate | Other-runner progress while batter progress is zero / PAs with zero batter progress. |
| Rally Kill Rate | PAs directly putting an existing runner out / PAs beginning with a runner. |
| Rally Kill Severity | Existing-runner destruction / PAs beginning with a runner. |
| Opportunity Erosion | Mean PA erosion; individual erosion is also a TFS component. |
| Empty Game Rate | Complete player-games with at least one PA and no qualifying positive episode / games with at least one PA. |
| Empty Game Damage | Sum of the magnitudes of negative PA and admitted independent episode scores in an Empty Game. |
| Contribution Path Diversity | Three-channel normalized Shannon entropy counting each positive play once per channel, plus exact counts and breadth. |
| Recovery Quality | Midrank of nonterminal pitches after the first two-strike state, within the admitted two-strike reference cohort. |
| Defensive Acts | Distinct supported acts in a complete defensive play, including overlapping acts. |
| Defender Breadth | Distinct agents in that defensive structure. |
| Run Construction Depth | Distinct state-changing episodes on the admitted scoring trajectory. |
| Run Construction Breadth | Distinct offensive players supporting that trajectory, including the scoring runner. |
| Adjudication Volatility | Reversed / explicitly resolved reviews in the declared mapped population. |
| Review Dependence Rate | Review-dependent operative outcomes / eligible operative outcomes. |
| Role Realization Breadth | Batter, Baserunner, Pitcher and Fielder kinds actually realized in the game; generic parents excluded. |
| PAQ-2.1 | Exact lexicographic percentile of TFS, Recovery Quality, then defensive act count, within the applicable population. |

For ordinal state `s` and safe terminal state `e`, retained progress is
`(e-s)/(4-s)` when positive and credited. Direct destruction is `1/(4-s)`.
Surviving-runner erosion is `attributedOuts / ((4-e)*(3-outsBefore))`.
The third out charges the remaining opportunity of stranded runners, without
inventing an additional out. Scored and directly out paths receive no survivor
erosion. Ordinals HOME=0, bases=1/2/3 and SCORE=4 are calculation states, not
new spatial assertions. All primitive TFS fractions fit a denominator of 36.

The accepted contact exclusions remove error/FC **progress credit**; they do
not remove the actual shared-play terminal state from erosion. Independent
advances may supply terminal context but are not batter progress. Only
attributed distinct outs enter the erosion factor. A continuous path ending
in an out retains no intermediate progress. The original start determines
destruction, rather than the last intermediate base.

Midrank is `100*(2*lower+ties-1)/(2*(N-1))`; N below two is unavailable.
Every tied value has the same rank. PAQ-A requires explicit cohort identity.
The reference is fixed before a player/display filter is applied. A season
coverage gap cannot be solved by ranking just the covered games.
The in-progress-season cutoff includes all eligible completed PAs through the
reporting cutoff. `paq21_population` excludes known inapplicable recovery or
defensive dimensions. Unknown applicability blocks reference completeness;
missing applicable dimensions remain unavailable. Neither affects ordinary
PAQ-2 eligibility by itself.
`player_paq` returns exact mean, median, the whole value distribution and
inclusive top (>=75) / bottom (<=25) quartile rates. `summarize` provides exact
complete-population means; with threshold 2 it also provides the
multi-trajectory rate for Offensive Reach. Use it on Empty Game Damage
values only for the admitted Empty Game population.

CPD retains exact rational channel proportions and the expression
`-sum(p*ln(p))/ln(3)`. Its logarithmic value is explicitly approximate;
it is not presented as an exact rational. Entropy uses a reducer on canonical
SPARQL rows because SPARQL 1.1 has no portable logarithm operator. Defensive
Acts counts distinct act individuals; superclass typing does not add an act.

Empty denominators, incomplete aggregates, incomplete cohorts, conflicting
identities, cyclic paths and missing outcomes never become zero. Exact
duplicate identities are coalesced; conflicting observations are rejected.
Inputs to the pure kernels are an engineering interface, not a source
admission mechanism. The HTTP API cannot accept facts or completeness flags.

`batch-release-policy.json` records the named September 8 decisions.
`empty_game_eligible` requires a complete PA count of at least one; zero-PA
runners remain eligible for independent baserunning metrics.
`independent_runner_damage` returns a positive damage magnitude, comprising
direct runner destruction plus surviving-teammate erosion. First and third,
zero outs, first caught stealing with third unchanged gives 2/3. The separate contribution helper implements the subsequently accepted positive weights and net score.
`empty_game_damage` consumes signed episode scores, so a positive damage
magnitude must be negated if supplied as a damage-only episode score.
Positive running weights are now accepted; speed-based error attribution remains open.

## RDF, SQL and API

The current dashboard uses the independent `materialize-dashboard.py` NiFi
owner and prepared SQL. It selects 19 public metrics from the suite's 20
calculations; the full report/legacy Explorer builder remains separate.
See [implementation ownership](METRIC-SUITE-IMPLEMENTATION.md) for current
tables, population preparation, readers and publication behavior.

### Historical integration notes

The versioned notes below preserve the earlier integration stages. Their
limited-result captures, old single-builder ownership, SPARQL fallback and
pending review language are historical. They do not describe the current
dashboard request path or authorize another source refresh.

Suite 2.0.9 adds **Run Construction Depth** for complete individual scoring
histories explicitly represented by the accepted C1 personal process. The
query inventories every member episode independently of movement bindings;
missing or conflicting members withhold the result rather than reduce its
depth. Held-base episodes contribute zero. Each result retains its run,
runner, whole, episode trace and exact fraction in SQL and JSON.

The [real-game proof](../benchmarks/metrics/c1-run-depth-2026-09-14/README.md)
supports nine of 13 observed runs in game 566279, including Wilmer Flores at
depth 3. The overall population value stays unavailable. The page lists
complete individual results and the four unresolved runs separately.
Routine promotion and materialization remain owned by the existing NiFi lane;
an isolated proof is not a claim that its new graphs have been promoted.

`sparql/metrics/suite-evidence.rq` inventories existing PA, batted-play, run,
realized-role and replay structures within explicitly selected promoted game
graphs. The current adapter admits AV only over fully linked, explicitly
resolved mapped replay reviews. Unsupported dispositions are counted as
unresolved and excluded from that stated denominator. Conflicting original,
operative or disposition assertions make the result unavailable. It does not
infer official accuracy or claim a complete league-wide review population.

Suite 2.0.14 follows both accepted review graph contracts. Older play-level
reviews remain scoped through their recorded final-result judgment. M2 pitch
reviews are scoped through their operative counted Ball/Strike Process and
its PA. The query matches their asserted specific disposition types, so the
authoritative graph does not need inferred parent-type triples. Distinct
reviews remain distinct even within one PA; duplicate scope paths cannot
inflate the denominator. The [full-game serving proof](../benchmarks/metrics/m2-serving-2026-09-15/README.md)
retains all three reviews and verifies exact SQL/RDF equivalence. The source
mapping proof and this extraction proof do not establish a player population
or the complete eligible, never-reviewed decision census.

At that stage TFS exposed the bounded award consequences documented below;
broader adapters reported shared gap codes and observed evidence rather than
zero-filled player or PA rankings. Later accepted integrations are recorded in
the implementation guide; the remaining populations are in metric readiness.

Suite version 2.0.2 composes that inventory with the accepted
`sparql/metrics/runner-movement-evidence.rq`, scoped to the same explicit game
graphs. It preserves each act/resolution pair, PA, runner, origin designation,
safe destination, causal award, required rule and source-record binding in the
existing SQL evidence table. The canonical movement query is reused directly;
there is no additional RDF predicate or source mapping.

`coverage.runnerMovements` counts observed pairs and the presence of those
paths. It separately counts pairs with one, multiple or no metric-origin
values. Multiple bindings remain visible, and duplicate rows cannot inflate
pair counts. One bound value is an inventory fact, not a completeness or
attribution certificate. Counts of missing bindings describe query evidence,
not a runner's physical absence. The metrics page summarizes these counts;
the full coverage object remains in downloadable results. No trajectory
coalescence, unsupported unchanged-runner state, or new score is inferred.

`metric-suite-schema.sql` adds disposable evidence, result and manifest
tables to the existing serving build. Each game receives all 20 status/result
records. Values, evidence and serialized results have exact preservation
checks and fingerprints. Repeating a game replaces its own partition.
Selection pools resolved review counts, rather than averaging game rates.
The schema contains no proposal vocabulary.

The initial integration used `scripts/pipeline/materialize-serving-layer.py`
for routine computation, with immutable builds, atomic promotion and suite
fingerprints. The dashboard now has its independent owner described above;
the full report builder retains its separate release.

The Explorer exposes `/metrics`, `GET /api/metrics/catalog`, and
`POST /api/metrics/query`. The latter accepts only `metricId`, `gameSet` and
`dateScope`. The original implementation used validated SQL when available
and otherwise scoped authoritative SPARQL with the same reducer. Those early
fallback captures are not evidence of the current dashboard path. The UI shows
exact values, definitions, coverage, supporting evidence, unavailable reasons
and downloadable results and gaps. Server-calculated scope/provenance remain
attached to the result. The existing temporary game-set provenance dependency
is a declared coverage limitation and does not admit a PAQ season cohort.

The batch review is [here](../proposals/graph-native-metric-suite-batch-review/README.md).

## Shared dashboard selection

Suite 2.0.10 adds `POST /api/metrics/dashboard`, accepting only `gameSet` and
`dateScope`. This historical implementation selected all 20 metrics over one
common evidence read. SQL checked each selected game's result, including
checksums, then read its evidence once. Its RDF fallback compiled and executed one
canonical evidence query and invoked the same metric calculations.
Every result matched an individual query over those bindings. The response
preserved fractions, scope, coverage, evidence, graph count, implementation
fingerprint and serving or RDF provenance. Requiring materialized results
disabled fallback in that version.

The current public dashboard exposes 19 cards and uses prepared SQL. The
historical fallback path above is superseded for that interface.

This is a read-only view within the existing metric-suite route and admission
contract. Metric meanings, RML, source SHACL, ontology, source selection and
population prerequisites are unchanged. NiFi's existing materializer still
owns routine refresh; the dashboard never starts ingestion or source mapping.

The [live dashboard proof](../benchmarks/metrics/dashboard-2026-09-14/README.md)
records the actual endpoint response and browser presentation. Its SQL path
is separately checked with complete-run RDF fixtures and exact round trips;
the live capture used authoritative RDF fallback, not a finished SQL refresh.

## September 9 accepted policy implementation

The following sections record earlier implementation stages. Pending source
reconciliation, live RDF fallback and refresh submissions describe those stages,
not today's work queue. Current metric work starts from existing promoted RDF;
these historical submissions do not authorize another source refresh.

The [PQA1 decision](../archive/design-records/paq-a-start-state-comparison/review.json)
supersedes the earlier PAQ-A comparison boundary. `paq_a_population` forms
every cohort from an admitted PA-start base/out state, its evidence and the
complete declared season population. Later movement affects the unchanged
contribution score but does not move a PA to a different starting-state cohort.
Missing opening-state evidence prevents population admission. The separately
retained immediate consequence state remains unknown when its timing is unknown;
PQA1 does not change other metrics' boundaries or infer that timing.
The lower-level percentile kernel still consumes already admitted cohort keys.

`independent_runner_contribution` takes one already complete, coalesced episode,
using the same participant/out-state contract as the accepted damage helper.
Its canonical SPARQL component adds 1/3 for first-to-second, 1/2 for
second-to-third, and 1 for third-to-home. A direct first-to-third path and its
supported segment sum both yield 5/6. Results retain advancement, damage and
net = advancement minus damage as exact fractions. The existing terminal-out
policy remains: a coalesced path ending out keeps no intermediate advancement.
The helper does not infer continuity or accept raw source segments as a path.
This is a calculation component of the suite, not a newly admitted live metric.

`review_dependence_by_mechanism` receives one declared population per call and
keeps traditional replay and ball/strike challenges separate. Every eligible
outcome enters its mechanism's denominator, including unreviewed outcomes;
the numerator requires supported operative review dependence. Its internal
`reviewDependent` flag is passed to the older kernel column named `reviewed`;
a review's mere presence must not populate that flag. Unknown eligibility or
dependence blocks the affected mechanism, and incomplete populations remain
unavailable. Outcome categories and season-specific eligibility still require
a reviewed source contract.

Supported safe end-state association need not assert physical location or a
stasis. A supported final operative outcome need not have its original call
available for ordinary trajectory scoring. Official statistical PA attribution
and actual consequence contributors remain separate. These are accepted policy
requirements; no new RDF representation or source admission is inferred.
The subsequent [explicit continuity acceptance](../archive/design-records/metric-suite-gap-answers-2026-09-09/continuity-decision.json)
settles question 7: an independently verified complete intervening history can
establish continuity for the same person with compatible endpoints and all
events accounted for, provided no replacement, out, score or inning ending
breaks the trajectory. Separate contribution episodes remain separate. Matching
identifiers or adjacent rows alone are insufficient. C1/C2 subsequently accept the graph representation and projection described
below. Source reconciliation was pending at that stage. The helpers still
require admitted histories and do not join raw source segments; current
population status is recorded in metric readiness.

The next evidence extraction increment retains `episode`, `safeJudgment`,
`safeDecision` and `originRecord` from the canonical movement query through
SQL storage. Those fields are IRI-validated. Coverage reports the observed
supporting paths without asserting population completeness; conflicting
episode assertions remain separate evidence rows for the same act/resolution
pair. An unrelated record or decision about a different resolution cannot
supply the missing support.

That evidence extraction increment passed twenty-two focused Python
query/serving tests and eight browser/API/compiler tests.

## Accepted C1/C2 implementation

The [C1/C2 decision](../archive/design-records/runner-continuity-boundary-projection/review.json)
was published before implementation. The source's personal Process SHACL
contract enforces the accepted whole/episode pattern using existing relations.
`trajectory`, `trajectoryHalf` and `trajectoryInterval` now survive evidence
extraction and SQL; coverage counts observed bindings without certifying them
as complete histories.

`project_runner_boundary` executes the canonical `runner-boundary-projection`
SPARQL component. It selects a supported safe base at the independently
supported boundary only if the admitted history supplies no later or
ambiguously concurrent state-changing/unknown event that defeats it. State
change, terminal outcomes and unresolved review evidence prevent stale-state
projection. A supported newer safe outcome supplies the new state. The
returned base is analytical and receives no RDF predicate or contribution
credit. The complete-history flag is internal input admission, never a public
API option or a conclusion drawn from mapped row counts.

The [source contract](../sources/mlb-game/review/runner-continuity-source-contract.md)
documents the required real-history evidence. The accepted personal-whole RML
and source reconciliation are implemented; particular incomplete histories
remain withheld. C1/C2 acceptance does not certify every live population.

## First live award consequence

Suite implementation 2.0.6 adds `loaded-award-tfs.rq`, an analytical selection
over **all canonical movement bindings for each candidate PA**, including
missing and conflicting paths. The accepted
[award and origin decision](../archive/design-records/runner-award-origin-final-decision/user-decision.md)
already supplies the causal, normative and origin meanings. This increment
introduces no ontology terms, predicates, identity policy or source mapping.

The selection requires four distinct runners, acts, resolutions and episodes
under one award and one batter. The positively supported grid is batter
HOME→1B, existing runner 1B→2B, existing runner 2B→3B, and existing runner
3B→score. Each advance requires the accepted causal award and required-rule
paths, its source record, and its own destination decision or Run resolution.
Existing runners also require their act's source-origin designation and record.
Missing paths, contradictory codes or types, duplicate identities, extra
movement observations and contact/award ambiguity withhold the entire chain.
Exactly four rows alone is never sufficient.

For this bounded consequence, progress is `1/4 + 1/3 + 1/2 + 1 = 25/12`.
All four paths resolve safely or score, so direct destruction and erosion
are zero for the consequence. No pre-award out count is invented, and no
unchanged-runner or cross-PA history is reconstructed. The general TFS kernel
and its approved formula are unchanged.

`live_result('tfs', ...)` returns these results in `consequences`, each with
`grain: award_consequence`, `completePlateAppearance: false`, exact components
and the four supporting movement bindings. The outer complete-population
result remains unavailable, retaining every existing TFS requirement. Coverage
counts supported consequences and other observed PAs; it never assigns zero to
missing PAs. No mean, ranking, season percentile or whole-game score is derived
from this subset. SQL preserves the exact nested result and evidence unchanged.

The [live HTTP capture](../benchmarks/metrics/loaded-award-823016-2026-09-09.json)
records a real **25/12** result for game **823016**, PA source index **40**, batter
**687637**, after the existing NiFi lane refreshed that game. The request selected
the 15 loaded regular-season games on 2026-08-25: one supported consequence,
1,163 other observed PAs, and no claim of complete PA coverage. Execution used
authoritative RDF fallback and took 17.484 seconds; this is not proof of a
current production SQL build. NiFi continues to own materialization.

To inspect it, open `/metrics#tfs`, select regular season and custom dates
2026-08-25 through 2026-08-25, then inspect the metric. The result shows the exact
fraction, rounded display, math and four advances with their evidence. The
download preserves the complete response.

Remaining work is broader source coverage and complete consequence boundaries,
operative outs and continuity where needed, followed by complete reference
populations. This bounded result closes the lack of any real TFS-consequence
output; it does not close the general completeness or C1/C2 source-history gaps.

## Per-game evidence coverage and bounded refresh

Suite implementation 2.0.7 adds `coverage.byGame` to TFS responses. Each entry
retains its exact promoted graph, observed PA count, movement binding inventory
and number of supported award consequences. `withRunnerEpisodeRecordBinding`
counts distinct act/resolution pairs with all three bindings in the **same
observation**. Separate incomplete observations cannot be combined to satisfy
that count. Duplicate bindings do not inflate it. The inventory remains
independent of score admission and never certifies a complete history.

Games with PA evidence and no movement evidence remain visible with zero
observed movements and `populationComplete: false`. Selected graphs with no
evidence rows at all are counted separately in `selectedGraphsWithoutEvidence`;
the adapter does not invent their per-game evidence. Missing bindings alone
do not establish that a source is stale, a runner was absent or a game had no
offensive contribution. The page exposes this inventory under **Movement
evidence by game**, and SQL and JSON downloads preserve it exactly.

The [live coverage capture](../benchmarks/metrics/runner-evidence-by-game-http-2026-09-09.json)
verified all 15 selected graphs on 2026-08-25: 1,567 observed movements, 118 with
joint runner/episode/record bindings, and one supported award consequence.
Per-game counts reconcile exactly to the overall counts. The actual API used
authoritative RDF fallback; this capture does not prove a finished SQL build.

The [day-refresh submission](../benchmarks/metrics/runner-evidence-day-refresh-submission-2026-09-09.json)
requests that date through the existing source-owned NiFi backfill lane.
Its normal release prerequisite is proof game 566279. The latest completed
proof predates the accepted C1 SHACL change, so an additional
[proof-refresh submission](../benchmarks/metrics/runner-evidence-proof-refresh-submission-2026-09-09.json)
requests that same configured proof through RML, SHACL, graph-pair promotion,
SQL and cleanup. Both receipts record submissions, not completion. NiFi's
existing release/retry and deferred batch-materialization stages own the
remaining execution. The daily 05:00 Eastern schedule is unchanged.

Refreshing accepted mappings can improve binding coverage. It does not
establish the complete boundaries, personal histories, operative outs or
reference populations still required for broader metrics. No source mappings,
validation gates or semantic approvals are changed by this increment.

## Live Offensive Reach consequence

Suite implementation 2.0.8 exposes **Offensive Reach** for the same supported
loaded Walk/HBP consequences as TFS. The shared canonical SPARQL selection
counts distinct runners only after requiring a separate, positively advanced
act/resolution path for each runner in the complete four-step award chain.
Within this bounded grain, each runner has exactly one admitted trajectory.
The count is `4/1`; TFS for the same chain remains `25/12`. The count is not
derived by rounding or otherwise converting TFS.

The adapter preserves the same movement records and evidence IRIs in both
results. Offensive Reach reports `positiveTrajectories` as its component and
retains `grain: award_consequence` and `completePlateAppearance: false`.
Its outer selected-population value remains null, with the existing
ATTRIBUTION, PATH_IDENTITY and COMPLETENESS requirements. Missing, conflicting,
independent or extra movement evidence cannot enter through a separate,
less restrictive Reach adapter. Duplicate rows do not increase the score.
No whole-game total, average or multi-trajectory rate is computed from the
covered subset.

The [real HTTP capture](../benchmarks/metrics/offensive-reach-823016-http-2026-09-09.json)
records Offensive Reach **4** for game 823016, PA source index 40, batter 687637.
The request selected the 15 loaded regular-season games on 2026-08-25 and used
authoritative RDF fallback. It returned one supported award consequence.
The page at `/metrics#offensive-reach` displays the integer count, exact
fraction, distinct-trajectory explanation and all four advances. Set custom
dates to 2026-08-25 through 2026-08-25 to reproduce that selection.

The current accepted formula, RML, source SHACL, personal-trajectory model and
population admission requirements are unchanged. This is reuse of an admitted
consequence by another implemented metric, not evidence that the broader
source-history or reference-population gaps have closed.
