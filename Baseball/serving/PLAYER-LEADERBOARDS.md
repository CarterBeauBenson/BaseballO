# Player leaderboards

The [current leaderboard decision](../archive/design-records/all-player-leaderboards-2026-12-05/README.md)
removes appearance minimums from every metric. Show names and metric values for
the top five supported players, automatic
loading on page entry and date changes, and a complete list on card selection.

Cards, result filters and detail headlines distinguish supported player scores,
complete populations with no applicable observations, and incomplete player results.
A missing aggregate score does not hide a supported player leaderboard.
Review mechanisms retain their separate availability; one populated mechanism
does not make the other complete. Prepared graph-scoped names apply to each
mechanism's player rows as well as ordinary player summaries.

The page loads its restored date selection once after the catalog arrives.
Range changes immediately invalidate old scores/downloads and cancel requests;
400 ms of quiet input starts one shared refresh. Invalid or reversed custom
dates wait for correction. Card selection fetches the full ranking and evidence
from the individual metric endpoint; the overview carries only the top five.

The server's `playerLeaderboard` presentation adapter lists every supported
player score, including a one-observation sample. PA totals, batting-game share,
running attempts, runs scored, recorded defensive plays and review counts are
not ranking thresholds. Observation counts remain visible. The December 5
decision supersedes the former 3.1-PA, 40%-of-team-games and activity-specific
minimums; it does not change metric applicability, formulas or completeness.

The server sorts supported rational player scores by exact integer cross multiplication.
All leaderboards use descending order, explicitly labeled. Equal exact values share
a competition rank; player IRI deterministically orders ties. Cards show at
most five rows, and the full list preserves all supported players. Rounding
is only for display. A one-PA high score remains listed with its sample count.
Contribution Mix retains exact channel counts and evaluates and orders its
logarithmic scores approximately, before display rounding. Equal numerical
entropy evaluations share a rank; channel permutations and proportional counts
preserve ties. This does not turn logarithmic results into exact fractions.

## Serving interface and admission boundary

`playerLeaderboard` consumes only trusted serving results. It does not read
source payloads, infer completeness, average partial plays, or calculate a
new player score. The HTTP request allowlist still rejects evidence,
`playerResults`, arbitrary graphs and completeness declarations.

An admitted adapter supplies a `playerResults` array and either
`playerPopulationComplete: true` or the accepted complete-player-record coverage
contract with explicit exclusions. Each displayed player's applicable selected
range must be complete; missing observations cannot be discarded to raise a score.
Each row must carry the metric ID, player IRI, available exact metric value,
matching start/end dates and game set, complete metric evidence and its
observation count. Supporting PA/team counts remain available when known; they
are not appearance gates. A metric's actual calculation denominator must still
be supported. Optional `playerLabel` is display text only.
Rows must be unique by player. Missing, conflicting or out-of-scope evidence
withholds the ranking. These interface flags serialize an independently
established admission result; setting a flag is not an admission procedure.
Complete reference populations remain required for PAQ. Removing display
minimums does not make an undefined percentile or empty denominator a score.

The normalized `leaderboard` output contains the no-minimum policy, status,
message, gap codes, observation counts and ranked rows. The overview keeps five
rows and the full count; detail retains every ranked row. An empty applicable
population is distinct from unavailable player scores. Current
individual Walk/HBP and run-history results remain inspectable separately.

## Conditional producers and remaining populations

Run Construction Depth and Run Construction Breadth now have live player
producers. NiFi validates the
complete counted-run census and game roster against the final source before
promotion. SQL independently checks selected schedule coverage and requires a
complete C1 history for every counted run. Breadth additionally requires every
advance's supported contribution channel, including explicitly excluded
error/FC/interference batting progress. Only then does it emit scorer means
and complete player results. Non-scoring games remain in each player's team
exposure. Pinch runners need no inferred PA count or batting minimum.

Offensive Reach, Hidden Help Rate, Empty Games and Contribution Mix also have conditional player
producers. They require separate complete runner-resolution admission, B1
official PA counts for rates and complete selected schedules. Empty Games
requires at least one verified official PA in an eligible game, not an exact
PA denominator. The existing B1 player checker can establish that eligibility
through a complete, unambiguous ordinary-turn pattern even when a different
turn leaves the full count unresolved. A confirmed positive settles a nonempty
game; declaring an Empty Game requires the complete applicable turn and runner
inventory. Known zero counts are included and no appearance minimum applies.
Supported contact, award
and independent-steal channels preserve the accepted batting exclusions and
independent running's effect on Empty Games. Unknown contribution channels or
unresolved consequence coalescence withhold the complete population. See the
[source/serving contract](../sources/mlb-game/pipeline/BATTING-PROGRESS-ADMISSION.md).

Accepted B2 contact continuations now reach these four producers through exact
C1 membership and nonbranching segment reconciliation. Several safe advances
count a surviving runner once; a terminal out removes intermediate credit.
The real six-movement example yields Reach 2 and exact RDF/SQL agreement in
the [continuation proof](../benchmarks/metrics/contact-progress-2026-09-15/README.md).

Contribution Mix additionally requires a complete independent-attempt census.
It pools exact positive play/channel counts, preserves nonpositive running
attempt counts as supporting observations, and includes zero-PA runners. Known
empty entropy denominators yield no score; ambiguous strikeout/running-out
strategy and unattributed runner outs withhold the population. Seventeen public
metrics have conditional player producers; the two review metrics have
numerical reducers but unfinished player integrations. The current per-metric
status is in [METRIC-READINESS.md](METRIC-READINESS.md).

Reach and Help may also consume independently admitted complete contribution
inputs. A known batting score does not require unrelated running to have been
classified, so that uncertainty no longer suppresses these two batting means.
It still matters to Empty Games and Contribution Mix.

The isolated browser fixtures are UI tests, not live baseball data. Each
deployed build needs applicable population admission. Compatible existing
proofs may be reused under the owning contract; a serving change or stale
derived product alone does not require regenerating RDF.

1. Complete player aggregates and their full applicable game/PA/run populations
   must be supplied through the accepted source-to-SQL lifecycle. Partial award
   consequences or a subset of scoring histories do not qualify. All thirteen
   reference-game scoring histories now reconcile; this is separate from
   complete selected-range admission.
2. Complete selected-period participation and team-game exposure must be
   established, including absent games and applicable multi-team history.
   Missing graphs cannot silently shrink metric denominators.
3. Every metric lists its supported player scores without an appearance
   minimum. Defensive, run-construction, running and review observation counts
   remain visible. Contribution Mix has no batting-or-running threshold.
   Participation and the metric's applicable observations must still be complete.
4. Affected-player review attribution is already accepted. Review cards now
   display separate traditional-replay and ball/strike leaderboard groups,
   with no pooled denominator or combined player rank. The trusted producer
   must supply each row's supported `mechanism`, or separate complete results
   in `byMechanism`. Source/graph population production remains unfinished.

The public participation text names PAs, runs, defensive resolutions or review
decisions. It does not expose ontology Role terminology. The same player may
appear in both review groups, each with its own observation count and rank.

## Contribution Mix serving rows

The trusted producer supplies `aggregate: {kind: "channel_entropy",
channelCounts: [batterSelf, batterOther, runnerSelf]}` for the complete selected
period. Count each positive play once per channel before pooling. The server
computes the existing normalized Shannon entropy from these exact nonnegative
integer counts. It rejects a fraction-valued mean or an empty positive-channel
population; averaging daily entropy scores would change the metric.

Rows preserve `independentRunningEpisodes`, `plateAppearances` and team exposure
when established, alongside complete metric participation and date scope.
These supporting counts are no longer appearance thresholds; zero remains
distinct from missing. Positive running channel counts are not the full
eligible running population. Scores carry `value: null`, `approximateValue`, and exact `channelCounts`;
both the preview and expanded table support this representation.

The [current readiness record](METRIC-READINESS.md) separates pending SQL
publication from exact missing or withheld inputs. Metric work starts from
existing promoted RDF; source-proof recovery or corpus refresh is not a
blanket prerequisite for serving or presentation changes.
