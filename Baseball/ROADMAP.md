# BaseballO roadmap

This is the ordered continuation plan. Start with the
[active execution checklist](#active-execution-checklist), using the
[requirements inventory](#nineteen-card-accountability) for each metric's inputs,
formula, qualification and dated population baseline. Publication evidence belongs
in [metric readiness](serving/METRIC-READINESS.md); runtime queues and build progress
belong to NiFi's owner records, not this work queue.
The [previous roadmap](archive/operational-history/2026-09-23/ROADMAP.md) is
retained as history; its completed setup tasks and superseded design questions
are not instructions to repeat that work.

**Current ranking rule, December 5:** the user removed appearance minimums from
all metrics in [decision 84f8e4f2](archive/design-records/all-player-leaderboards-2026-12-05/README.md).
List every supported player score with its observation count. Metric applicability,
denominators, selected-range completeness and unknown-value handling are unchanged.
Dated counts and references to former thresholds below remain historical evidence;
they do not reinstate those thresholds or describe a new measured population.

**December 14 delivery baseline.** Published SQL contains player results for
13 of 19 cards across 2,429 regular-season games. Empty Games is complete at
662 players. Plate Appearance Contribution lists four. Each recorded-defense
card fell from 35 to 15. The dashboard now returns HTTP 200, and the browser
shows every published Empty Games result. First-load and warm performance
remain open. [Publication and HTTP evidence](serving/METRIC-READINESS.md#december-14-published-sql-and-dashboard-availability)

The remaining-card repair now keeps D4's checked recorded-act inventory
independent of an absent inning run aggregate. It requires the existing Q6
`graphSourceReconciled` result and current D1 selected-act conformance, preserves
the original withheld proof, and still rejects incomplete plays, contradictory
totals and every other source or graph defect. Strict defense and PAQ-2.1 are
unchanged. Two focused checks cover the supported case and retained refusals;
NiFi has published both recorded defensive products; their full populations
remain open.

The same repair restores the existing exact runner-resolution/scoring proof
compatibility chain across two guarded batting-census-only edits. Original
producer identities, proof hashes and earlier positive-only/H10 restrictions
remain intact. Game 823369 now loads both original admitted checks instead of
falling through to a retired raw-input lookup. No proof or RDF was rewritten;
the existing NiFi owner discovers the changed reader and retries its pending work.

PQA1 and RV1 were explicitly approved December 5; their decision records are
published before implementation. [PQA1](archive/design-records/paq-a-start-state-comparison/README.md)
uses a consistent PA-opening comparison state for PAQ-A;
[RV1](archive/design-records/mlb-game-reviewed-pitch-completion/README.md) extends
the accepted M2 review pattern to explicitly overturned pitches.
The former changes the comparison question; the latter includes narrowly scoped
agency corrections, so neither is disguised as an ordinary SQL repair. Review
mechanism and legally eligible decision populations remain distinct open inputs.

Existing review extraction now attributes the retained 822773/15 overturned
pitch to Carter Jensen through its exact event record and sole actual batter.
It no longer requires an additional motion link; ambiguous batting stints stay
unassigned. The review family refreshes its bindings while the other three
families reuse unchanged answers with their original query provenance. Nine
review checks and two family-reuse checks passed; this fixes attribution, not
the still missing complete review populations.

D4 also reuses an original withheld defensive proof only when its exact retained
selected-inventory SHACL equals the current constraints and every promotion,
RDF, census and report hash still matches. Games 823871 and 823872 retain 16
and 19 checked acts. This is a recorded-defense-only fallback for a missing or
stale check; current substantive failures and strict/combined reads retain their
original behavior. The focused source and family integration checks passed.

The user accepted **SR1B, RV2, H11 and F6H on December 6**. The separate
archived decision commit precedes executable work. SR1B preserves the original
824785/47 scoring account and adds the explicit correction chain; RV2 owns its
new ABS source boundary and canonical-review join. H11/F6H add six named
retained scoring histories through the existing history owner. No approval
changes metric definitions, grants arbitrary source expansion or authorizes a
rebuild. Completion still means published complete player populations.

<a id="december-4-active-execution-checklist"></a>

## Active execution checklist

### Definition of done

**A repair is done when the original failing case produces the expected
result in the layer it affected.** For the dashboard outage, the default
full-season request must return HTTP 200, the page must render all 19 cards,
and Empty Games detail must match the active SQL publication. For a graph
repair, the promotion receipt closes the graph work. Any dependent metric
stays open until its published results meet the criteria below.

**A metric is done when its published results account for every applicable
player and observation in the selected games.** Use the accepted formula,
denominator and reference population. Include every supported player score,
even zero, with its observation count and without an appearance minimum.
There must be zero unresolved exclusions or cases of unknown applicability.
A verified empty population is a valid result. Explain an undefined
denominator or an inapplicable score in the displayed result. For the same
range and publication, SQL, API, card, detail and export must agree on player
names, values, denominators and observation counts.

**The dashboard is done when all 19 public metrics meet that standard through
`/metrics`.** The default full season loads automatically. Supported date
ranges, including custom ranges, show up to five leaders in descending order
and open the full rankings. On this workstation, the live dashboard must
load in **at most five seconds on first load and two seconds when warm**.
Requests read prepared SQL, and NiFi keeps those results current through its
incremental publication flow.

Link the observed outcome when closing a repair. For metric or dashboard
delivery, record the dated build, selected range, population and observed
live result in [metric readiness](serving/METRIC-READINESS.md). Reopen the
affected item and its dependents if a later publication regresses.

### December 14 work order

Resume at the first open item. While an owning NiFi stage is waiting, take
the next independent item. The numbered tasks use the December 14 review and
the existing [nineteen-card delivery criteria](#3-deliver-all-nineteen-public-metrics).

1. [x] **Restore the full-season dashboard.** On December 14 the default page
   rendered 19 cards and the dashboard and detail routes returned HTTP 200.
   All 662 Empty Games rows matched offense SQL. The first and warm renders
   took 10.915 and 4.363 seconds using the paired SQL reader. The new compact
   overview awaits a Dashboard SQL publication turn and a live timing check.
   [Serving repair 93fd2073](https://github.com/CarterBeauBenson/BaseballO/commit/93fd2073) · [Browser readback](serving/METRIC-READINESS.md#december-14-dashboard-recovery)
2. [ ] **Release the offense and combined builds.** Start with the 41 games in
   `pendingParticipationGames` in the last `progress-offense.json` and
   `progress-combined.json`. Follow the first unresolved game through its
   promotion and participation receipt. Use the existing admission queue to
   distinguish pending work from a failed handoff, then let the owning stage
   complete or retry it. Dashboard SQL can publish each ready family independently.
   Compare the new Contribution population to four players and check Empty
   Games for complete coverage and supported zeros. For the six H11/F6H
   game/player pairs already promoted, read both Scoring History Length and
   Run Contributors in the new SQL. Record the score or the exact remaining
   exclusion for each product. [Admission queue](sources/mlb-game/pipeline/admission-evidence-queue.py)
   The queue now selects the explicit participation requests ahead of the 232
   unrelated runnable games that preceded the first blocker. Publication and
   the six player readbacks remain open.
3. [ ] **Explain and repair the defensive regression.** Compare the listed players
   in the 35-player and 15-player publications of Recorded Defensive Acts and
   Recorded Defenders Involved. Trace lost rows to their game-level exclusions
   and D1/Q6 evidence. Fix the first demonstrated defect in its owner. Check
   the resulting SQL and card counts, sample sizes and exclusions. A player
   returns to a ranking when the existing coverage rule is satisfied.
   Retained evidence reproduced 16 of the 20 lost players' earlier scores on
   both cards. Seven substantive game failures still affect four players.
   Check the new defensive publication against those results.
4. [ ] **Correct ABS review attribution, completeness and delivery.** In the
   cross-source query, require evidence for the batter at the reviewed pitch.
   Exercise a mid-PA substitution where two batters have acts in the same PA.
   In the source census, withhold completeness for empty event arrays and
   preserve a supported zero across observed pitches. In the dispatcher,
   recover an interruption between recording a queued game and delivering its
   request, keeping one outstanding acquisition. Use the promoted 822773
   fixture to verify its five canonical matches before bounded season dispatch
   and publication of the supported Review Overturns rows. Traditional replay
   and Review Dependence's legal denominator remain open. [ABS query](sparql/metrics/review-abs-evidence.rq) · [Source owner](sources/mlb-abs-review/README.md)
   The corrected query matched all five fixture reviews against promoted RDF.
   The consumer withholds empty feeds, and staged request delivery can resume
   after interruption. The source-census edit awaits the named review below.
5. [ ] **Align Explorer with the accepted scoring correction.** On the existing
   824785/47 fixture, make the PA-result and hit indexes follow the operative
   scoring decision. The corrected play must yield an error and zero hits in
   Explorer and the metric reader, with the original single still queryable as
   history. Isolate an absent or damaged scoring receipt to this candidate so
   the shared dispatcher can select unrelated repairs. Live promotion still
   needs the exact retained response. [PA index](sparql/query-index/components/20-plate-appearance-results.rq) · [Hit index](sparql/query-index/components/30-hits.rq) · [Pending recovery decision](proposals/mlb-game-scoring-revision-recovery/README.md)
   Receipt failure isolation is implemented. The admitted index contract
   change awaits review.
6. [ ] **Keep ambiguous pickoffs local to the affected history.** In history
   selection, require an explicit review target before comparing play IDs.
   Exercise the 823814 case with both identifiers missing. The affected
   history stays withheld and the remainder of the game finishes context
   preparation. [Context builder](scripts/pipeline/prepare-rml-context.py)
   The source builder is frozen. The pickoff change, ABS source census and
   scoring index contract are pending in the [December 14 repair proposal](proposals/source-and-query-index-repairs-2026-12-14/README.md).

### Continuing repair work and delivery criteria

**Current user priority:** full population of all nineteen metrics. Consume the
approved targeted source repairs, preserve the complete Empty Games population,
and repair shared admission, calculation and publication defects. Continue
independent supported families while one family awaits source execution or a
specific modeling decision. Code or a partial leaderboard does not close a
full-population delivery box.

Follow the [December 14 work order](#december-14-work-order) first. Use the
remaining checklist for independent work when a higher-priority item is
waiting. Read the published exclusions and the owning stage's terminal
evidence for the selected repair. If a task is waiting on NiFi or a genuinely
new semantic decision, leave its box open, record the exact dependency beside it,
and continue an independent task. Do not poll healthy runs or reopen accepted
definitions. Existing named repair approvals retain their scope.

- [ ] **December 6 offensive regression:** finish the existing per-PA boundary
  check when its exact B2 census arrives after player participation. The owner
  now dispatches and prioritizes that missing dependency without changing a
  semantic producer or regenerating RDF. Games 822678/822680 reproduce the loss
  of previously admitted PA children. Focused owner/queue checks pass; close
  this item only after the affected player populations recover in published SQL.
- [ ] **December 6 percentile census handoff:** consume already-admitted B1
  repairs whose original producer fingerprint differs but whose exact current
  source census and SHACL are unchanged. The generic retained-batting reader
  now reads game 824865's existing admitted result, preserves its provenance,
  and rejects changed inputs/constraints or negative results. Four focused
  checks pass. The published snapshot has 85 incomplete batting admissions;
  close this dependency only after the complete reference census is published.
- [ ] **December 6 defensive repair discovery:** prioritize retained inputs
  named by failed defensive checks in the published regular-season SQL over
  already-completed input scans. The existing D1 owner now finds 53 available
  witnesses, including 823081 (30 selected acts absent in its recorded report).
  It retains the source hash, unchanged four maps, bounded retries and exact
  graph checks. Two focused discovery checks pass; additions and population
  recovery still belong to NiFi and the next defensive publication.
- [ ] **December 6 count-proof handoff:** compose the already-recorded
  pitch-count compatibility chain through its explicitly accepted intermediate
  producers. Game 823486 now loads its original admitted count result rather
  than reporting a missing/stale proof. Original evidence, producer identity,
  positive-only restrictions and ordered-endpoint checks remain unchanged.
  Three focused checks pass; complete Recovery reference publication remains
  the delivery requirement. No new compatibility entries or semantic pins.
- [ ] **December 6 missing boundary/count dispatch:** the existing admission
  queue now prioritizes explicit missing/stale boundary and pitch-count checks
  for the current regular season, alongside its prior player dependencies.
  Opening-day 823244 has its exact retained input and needs the ordinary B2/PA
  sequence; it does not need acquisition or an unsafe legacy-proof shortcut.
  Completed negative checks and unchanged terminal jobs retain their normal
  skip behavior. Eight queue checks pass; population delivery stays open.
- [ ] **December 6 uncaught-strike contribution:** consume EG3's accepted zero
  batting credit independently of its undefined numeric runner weight. The
  shared contribution inputs and Reach/Help reader now preserve this supported
  result, actual safe state and PA-start comparison state. Game 822839/60
  reproduces the consumer defect; two focused regressions pass. Contribution
  Mix and immediate-boundary uncertainty remain separate. Close after the
  corrected player results reach the published SQL and dashboard.
- [ ] **December 6 refreshed foul-report dispatch:** the foul worker now reads
  the existing admission owner's checked count report before the original
  promotion report. A new receipt invalidates its discovery cache; any selected
  repair keeps that report's exact retained source, with no fallback acquisition
  if those bytes change. Game 823812 exposes five missing counted-foul patterns
  at PAs 0, 58, 75, 78 and 80. Three focused checks pass. NiFi's additions and
  subsequent count-reference publication remain outstanding.
- [ ] **December 6 history request identity:** unrelated pitch/review context
  edits no longer replace a completed history repair request. Requests identify
  the accepted history selector baseline after the existing transitive check;
  execution and proof artifacts retain their actual code hashes. Four focused
  checks pass. Verify NiFi's next ordinary handoff preserves completed requests;
  remaining history selections and player populations stay separate work.
- [x] **H11 graph promotion.** On December 7 the history owner added one
  approved scoring history in each of games 823144, 822842 and 823814.
  Their SQL readback is open in item 2. [Accepted H11 scope](archive/design-records/mlb-game-completed-history-dependency-isolation/README.md)
- [ ] **December 6 live reader handoff:** deploy the published request-reader
  improvements independently of pending source/calculation edits. The existing
  owner now builds an immutable reader-only copy with explicit base/reader
  provenance; published producers and SQL remain paired. Focused deployment
  checks pass. The bounded handoff of `0e84cbd5` deferred to an active writer;
  data/family pointers are unchanged. The existing NiFi launcher retries on its
  next launch. Confirm the live pointer and HTTP result after that handoff.
- [x] **F6H graph promotion.** On December 7 the history owner added all three
  approved scoring histories in game 823172. Their SQL readback is open in
  item 2. [Accepted F6H scope](archive/design-records/mlb-game-f6-personal-history-reuse/README.md)

- [ ] **SR1B retained-input execution:** the generic separate scoring account,
  source SHACL, operative-result query and NiFi dispatch are implemented.
  Original Single evidence survives; branch/cycle conflicts remain withheld.
  Game 824785/47 is waiting for its exact revised source bytes, retired after
  the earlier independent D3 promotion. The owner records that hold without
  retries or acquisition. [SR1R](proposals/mlb-game-scoring-revision-recovery/README.md)
  is the separate, unapproved one-response recovery request. Code completion
  is not a repaired historical game.
- [ ] **RV2 fixture correspondence and population.** Game 822773 has a promoted
  source census with five reviews from 324 observations. The last dispatcher
  record reports a memory wait. Canonical correspondence, season dispatch and
  published player coverage remain open in item 4.

### 1. Fix the known delivery defects

- [ ] **PQA1 and RV1, approved December 5:** implement the uniform PA-opening comparison context and complete explicitly overturned pitch reviews within their archived scopes. Publish affected prepared results through existing NiFi owners; preserve unknown review mechanisms, legal-decision denominators and strict PAQ-2.1.

  PQA1 now produces all 74 opening comparison states in retained game 823244;
  PA 41 uses first base/two outs and retains its -3/4 contribution. All other
  contribution output is unchanged. The policy/version and prepared-reference
  metadata distinguish the new cohorts from prior immediate-state products.
  Twenty-five focused calculation/cache checks passed. The season publication
  remains the delivery requirement.

  RV1's generic selector, strict-safe maps, owning SHACL and review query are
  implemented. Its scoped retained 822773 RML proof produces 60 additions and
  four approved agency removals, preserves 36,563 unrelated base triples, and
  conforms to authoritative SHACL. The existing runner repair worker discovers
  matching retained cases in bounded batches; current review inventories constrain
  older witnesses. Source conformance and retry checks passed. These fixture
  counts are not a claim of live promotion or complete review rates.

  The exact RV1 context compatibility record preserves unrelated original
  admission results and their existing restrictions, and only the review family
  needs the expanded query bindings. No unrelated RDF refresh is requested.

- [ ] **C4 and D4, approved December 5:** implement the [placement metric anchor](archive/design-records/metric-placement-boundary-anchor/README.md) and [recorded defensive products](archive/design-records/recorded-defensive-observation-products/README.md) after publishing their decision record. Preserve supported-order requirements, zero placement credit, recorded-inventory integrity and strict PAQ-2.1. Apply the subsequent no-minimum leaderboard decision to all products. Deliver the separate recorded products through the existing NiFi/SQL/UI owners; no source rebuild or RML changes.
- [x] Catalog all nineteen public metrics and the companion/legacy/Jimmy products, including inputs, formulas, qualification and owners. Inventory published in `afef8820`.
- [x] Record the December 4, 08:13 Eastern baseline: 2,429 selected games, five populated leaderboards, zero complete public populations. This is a dated measurement, not a completed metric.
- [ ] **Bulk RML repair, December 4:** let the existing NiFi owners complete the approved matching attribution, compound and history additions; retry the five retained games that never reached their first promotion. Consume resulting source evidence and publish affected metric products. The implementation/submission record below is intermediate progress, not closure of source or metric populations.
- [x] **Historical Empty Game Damage qualification repair:** `cf9bd40d` isolated unknown participation to affected rows under the then-current 40% rule. December 5 live dashboard and detail APIs both returned ten ranked players from offense build `20261205T124821Z-dashboard-offense-9ac7bb9c`; one unknown qualification row no longer suppressed the board. The later December 5 decision removes that appearance rule. The full metric population remains open.
- [x] **Empty Games classification:** December 6 offense build `20261206T140948Z-dashboard-offense-21f916b7` publishes all 662 applicable players with zero unresolved exclusions. The live card and detail API agree, including zero counts and no appearance minimum. [Measured delivery](serving/METRIC-READINESS.md#december-6-thirteen-populated-cards-one-complete-population). Range/performance work remains tracked separately below.
- [ ] **Review inputs and prepared integration.** Publish supported ABS
  Review Overturns rows through the existing player/game/mechanism producer
  and range reader. Track traditional review coverage and Review Dependence's
  eligible decisions separately under M7. See item 4 for the fixture and
  correspondence work.
- [ ] **Combined publication handoff.** Resume from the participation checks
  in item 2. An earlier build reported a changed PA boundary admission. If
  that failure recurs, use its recorded game and receipt to repair the owning
  handoff. Full PAQ tie-breaker population remains open below.

#### Bulk RML repair implementation, December 4

The existing A2/A3/D3 owner previously discovered only Reach/Help exclusions.
Its accepted scope covers prepared offensive exclusions, with Reach/Help as the
initial consumers. Discovery now also reads contribution, loss/erosion, damage,
channel, run-construction and Empty Games exclusions. It still requires the
same explicit PA-level attribution gap and excluded affected person. A finite
`possiblePositivePlayers` list may identify an affected runner for inspection;
it does not grant credit. Unchanged source selectors and existing graph/SHACL
checks decide which absent facts can be added. No mapping, context, ontology,
semantic freeze, source-acquisition scope or accepted interpretation changes.

One consistent prepared-data snapshot expanded actor-matched candidates from
618 PAs in 537 games to 815 PAs in 680 games: **197 additional PAs and 143
additional games**. Four independently recorded runner-only PA candidates are
also now discoverable. These are discovery opportunities, not claims of missing
triples or successful additions. A retained 822717/25 witness selects an actual
secondary-error addition. Seven focused discovery/retry tests passed, including
dispatch after the binary metrics pass, exact affected-runner matching, and
negative cases for unrelated people, defensive failures and generic gaps.

The RML launcher now preserves complete context-generator stderr and its exit
code in NiFi's existing log. Windows PowerShell previously stopped at the first
`Traceback` line, hiding the cause. A focused regression covers successful stderr
output and a failing multiline traceback. No new diagnostic gate was added.
The quarantine request's existing `afterServingBuild` handoff also now accepts
current dashboard-family build IDs and reads their owning progress/evidence,
instead of accepting only the retired report-build ID format. It waits on the
exact named build and rejects another build's status. Two focused readiness
tests passed; NiFi retains the request asynchronously while the build is active.

| Existing owner | Recorded batch / next execution |
| --- | --- |
| Offensive attribution | Discover matching A2/A3/D3 facts across the expanded offensive consumers; retain bounded requests, source hashes, existing retries and additive promotion. |
| Compound results | 52 accepted candidate games have no checkpoint; `--next` selects 823857. Actual NiFi timer and worker are running/valid. An old configuration file saying `timerEnabled:false` is not the runtime state. |
| Runner histories | 228 requests await execution/preparation: 192 have history-owned inputs/receipts; 36 have another retained quarantine input. Four separately selected jobs were waiting for memory with no consumed attempt. None was a recorded mapper failure. |
| First ingestion of retained quarantines | 849809, 849812, 849813, 849820 and 849831 have no promotion records. Their earlier failures occurred in context preparation before RMLMapper. Current context preparation for 849809 succeeds. Use the existing explicit five-game replay request, with no remainder and no existing game-graph replacement. |
| Completed or superseded work | All thirteen named H6-H10 priority games have successful owner outcomes. Current defense/foul checkpoints contain no failed jobs. The three historical EG1 failures are in the latest plan's resolved games. Do not remap these based on old failure labels. |

At 13:48 UTC, SQL build `20261204T131926Z-dashboard-offense-b64b4e8a`
held up repair execution through `serving-worker-active`; source timers remained
enabled and subsequently resumed. Keep
the memory reserve, single-writer lease, optional-work deferral and 05:00
acquisition schedule intact. NiFi owns execution; do not manually loop over the
candidate games or turn the bulk request into a season rebuild.

Submission recorded December 4 at 13:48 UTC: `Quarantine Replay Request`
emitted one FlowFile for exactly 849809, 849812, 849813, 849820 and 849831,
with `afterServingBuild` bound to the build above. The request processor returned
to stopped and the owning queue accepted it. This records asynchronous
submission, not successful RML, SHACL or promotion. Discovery/logging changes
are published in `ee02be96`; the dashboard readiness handoff is `857a544d`.

Four otherwise supported H8 histories in 823555 and 823897 were outside H8's
original named retrospective inventory. The user explicitly accepted the
[H8R package](archive/design-records/mlb-game-h8-retrospective-history-inventory/README.md)
on December 4: only those four exact retained additions, with their pinned source
hashes (26 candidate triples through three unchanged maps). The acceptance is
published in `a54d5b61` before implementation. The history owner now binds this
inventory to the exact retained source hashes and history keys, refuses source
acquisition, and selects only the three approved personal-history maps. It keeps
the original input receipts and includes H8R in its execution evidence. Its
existing one-minute NiFi timer and worker are running and valid; no new lane or
schedule is needed. Completed matching repairs remain complete. The ordinary
bounded metadata inspection discovers the inventory extension; it does not
request a corpus remap. H8R is now complete: NiFi promoted 823555 at
15:17:42 UTC (one history, six triples; run `84f5ab3f691d4e7d8ec96fbccacc53f7`)
and 823897 at 15:58:50 UTC (three histories, twenty triples; run
`0630ab53d5274846b9c46fb4555368e0`). Both used retained inputs with zero
acquisitions and additive promotion. Other authorized repair families continue
independently. No mapping selector, ontology term or acquisition scope changes.

Seven focused discovery/execution checks passed: retained receipt reuse,
missing or changed input refusal without network access, exact history/map
limits, already-present history handling, and the existing source-reuse paths.
No corpus transformation or aggregate gate was run as a developer check.

December 4, 22:25 Eastern observation: offensive-attribution checkpoints report
501 completed jobs (238 at the earlier snapshot), compound results 58 (52), and
all 801 selected history jobs complete. Another 44 history requests await source
preparation, down from 228. These are repair-job counts, not complete metric
populations. Two isolated owner failures remain: 824807's receipt comparison
rejects a same-hash witness moved from its original sample to a quarantine copy
although its 21 histories were already promoted; 824785's staged attribution
addition fails B1's exact PA/result/batter membership check. Other jobs continue.

The five first-ingestion replays above all failed before RMLMapper because the
immutable execution snapshot omitted `batting-admission.py`. The snapshot now
includes that existing dependency and the two files its census fingerprint reads.
A focused existing snapshot regression ran the real staged context CLI through
scoring-credit generation. This repairs shared packaging, with no context,
mapping, SHACL, ontology or semantic-freeze changes. NiFi owns their bounded retry.

At the December 4 check, offense publication awaited game 824838's participation
evidence and the dashboard API timed out after 30 seconds. That publication wait
subsequently cleared: the December 5, 07:30 Eastern offense snapshot
`20261205T120924Z-dashboard-offense-b0ae105d` covers all 2,429 regular-season
games with prepared participation for that full range.

| Published metric | Complete scored players | Leaderboard players under the accepted qualification rule |
| --- | ---: | ---: |
| Empty Games | 655 | 655 (no appearance minimum) |
| Hidden Help | 518 | 246 |
| Offensive Reach | 484 | 221 |

Reach and Help each gained eleven scored players and five qualified players
over the preceding publication. Empty Games remains below the earlier 661-player
baseline: game 823082 excludes six players through runner-resolution graph
conformance, and 824295 excludes one through its missing inning-run total. These
seven exclusions remain unresolved; publication alone does not close the metric.

The 07:49 Eastern source observation reports 631 completed offensive-attribution
jobs, 70 compound jobs and all 845 selected history jobs complete. One active
history request, 823470, awaits preparation; 824807's receipt mismatch and
824785's attribution rejection remain isolated failures.

The five-game retry submitted at 03:30 UTC did not reach RML: its scheduling
dependency referenced a dashboard build that had ended `waiting-for-source`
without an archived terminal record. The planner failed when the later live
progress replaced it. No replay work remained queued. At 12:54 UTC, the same
five retained games were resubmitted without that obsolete scheduling dependency;
the request processor emitted one FlowFile and returned to stopped. At 12:55 UTC,
NiFi had five payloads queued for RML and one active mapper stage. Game 849809's
new run `e040a2afce94425490970bafdaf3f0c4` completed context generation (281
pitches, 52 roster players, 94 runner records), confirming the packaging fix in
production. The existing proof retry awaits promotions; five successful
promotions are not yet claimed.

Both dashboard builders now retain per-build terminal evidence for
`waiting-for-source`, `unchanged` and `failed` attempts before replacing live
progress. Two focused existing regressions confirm that a later publication
preserves the earlier terminal record and the replay readiness lookup can still
resolve it. This fixes the shared status handoff without changing calculations,
source semantics, schedules or the retained five-game scope.

December 5 investigation: all five first-ingestion replays have now promoted
successfully, between 12:57 and 12:59 UTC. The existing promotion records contain
30,352 triples for 849809; 33,279 for 849812; 29,906 for 849813; 31,717 for
849820; and 27,591 for 849831. These were first promotions of the retained games,
not replacement of existing game graphs.

824807's history retry now recognizes only the original receipt's explicit
same-hash copy from the sample to its owned quarantine input. All other request
scope fields and original provenance remain exact. One bounded receipt-only
retry addresses the recorded comparison failure without acquisition or another
history mapping. Five focused receipt/retry checks passed.

824295's B1 census now uses the already accepted actual-batter selection for a
verified initial pinch hitter even when an unrelated inning total is missing.
The source remains inconsistent and the null-total diagnostic remains present;
the accepted EG6C called-final exception can now recognize it. PA identities and
roster are unchanged. Three focused checks passed; the retained-input comparison
confirmed the exception, not a fabricated zero or full source admission. Its
existing admission owner must refresh the affected proof before publication.

823082's six-player regression is a missing defensive-indifference type on its
existing PA 64 runner act. The D3 owner did not discover the exact C2 conformance
failure because it previously looked only for later analytical attribution gaps.
The unchanged D3 selector supports the retained row; this is a dispatch defect,
not an unsupported baseball pattern. Discovery now dispatches D3 from the exact,
hash-bound C2 PA inventory as well as the existing attribution gaps. That route
cannot select A2/A3 additions or acquire a missing response. Stale RDF evidence
and unrelated conformance failures do not authorize a selection.

824785's separate PA 47 rejection is a source revision from single to fielding
error. The additive request must not attach ErrorProcess to the existing
SingleProcess result. Preserve that graph and report the correction separately;
independent supported PA 70 running work need not claim that PA 47 is repaired.
The attribution owner now records the conflicting result and isolates that PA
from additive selection. Its retained-input selection contains only PA 70's
existing D3 pattern; the earlier B1 source and unrelated PA expectations remain
unchanged. Ten focused checks passed across D3 discovery, source-conflict
isolation and the existing retry paths. NiFi owns the bounded additions and
subsequent metric refresh; neither exclusion is declared resolved by code alone.

The full-season custom date range also missed the prepared season result when
its start was Opening Day rather than January 1, forcing a slow request-time
aggregation over the same games. The reader now reuses a current prepared result
only when the selected game set is identical, the schedule is complete, and the
year and reference cutoff are unchanged. Its focused dashboard/detail regression
passes, including refusal for partial ranges and stale publications. The existing
NiFi serving owner must publish the matching reader and prepared result together.

The live default dashboard returned HTTP 200 with nineteen cards in approximately
eight seconds during this investigation: six cards have populated leaderboards,
thirteen remain unavailable, and no complete public metric population is claimed.
Empty Games still serves 655 players until the repaired source/admission evidence
reaches the next offense publication. This is the observed delivery state, not a
claim that the custom-range timeout or all metric coverage is already resolved.

The Empty Game Damage reader now excludes only rows whose batting qualification
is unknown, retains malformed-data checks and the 40% threshold, and reports
the excluded count without claiming a complete population. Four focused checks
passed. Applying the reader to offense build
`20261205T124821Z-dashboard-offense-9ac7bb9c` yields ten qualified players,
128 below the minimum and one with unknown qualification among 139 scored
players. Another 509 players still lack complete metric scores. The live server
now verifies ten ranked players in both dashboard and detail, including names,
descending scores and the unchanged minimum of 65 batting games for a 162-game
team season. The dashboard now has seven populated cards, with Reach at 223
qualified players and Help at 248. This change does not complete those populations.

History 824807's existing owner completed its receipt retry at 13:17 UTC with
`evidence-refreshed` and no error. Its histories were already present. The
remaining changed single/error assertion is documented in the
[SR1 package](archive/design-records/mlb-game-revised-official-result/README.md).
The user chose separate scoring judgments on December 5: retain the hit judgment
and its original evidence, and represent the error judgment separately. The
in-place judgment/decision replacement is not authorized. Implementation follows
the separately published decision and the accepted graph-pattern constraints.
NiFi separately completed 824785's PA 70 D3 addition at 13:25 UTC: one triple,
with PA 47's source conflict retained explicitly in its successful receipt.

The old December 3 combined-build exception was a mutable child PA-proof
reference: the report hash changed while all 86 member decisions stayed the
same. The subsequent immutable-proof and safe-fallback fixes already address
it; current loading rejects that legacy reference without raising the old
exception. Game 825017's admission is eligible for the existing bounded refresh.
The Dashboard SQL timer, materializer and retry owner are running and valid,
with one update queued at this investigation. No duplicate request or new gate
was added. The combined-publication box remains open until the owner publishes.

The same publication has 10,049 TFS PA boundary gaps across 1,124 games, with
overlapping causes. One reproduced defect in `pa-boundary-admission.py` preferred
the old promoted census whenever a newer checked B2 census was withheld elsewhere.
It now uses the exact promotion/RDF/source/receipt-bound current census, retaining
all source issues and existing PA-specific SHACL; old evidence is a fallback only
when no checked current census exists. One focused regression covers repaired-half
admission, missing-fact refusal, unrelated C3 withholding and RDF/source mismatch
refusal. Retained comparisons remove stale history issues at 823071/7 and
823331/20-21; 822805/65 retains its independent administrative-boundary issue.
NiFi's existing bounded refresh detects the changed census. No RML, RDF mutation,
proof relabeling or compatibility-pin update was performed. New live population
counts remain pending; this fix is not claimed to explain every boundary gap.

Review-player integration also lacks specific upstream inputs, not just SQL
plumbing. Current suite evidence has dispositions and some pitch-subject
attribution, but no admitted review-mechanism population; review dependence also
needs eligible never-reviewed decisions and supported outcome dependence.
The existing review inventory explicitly remains diagnostic. Both player readers
still return `REVIEW_PLAYER_POPULATION`, and the other-family builder does not
prepare those aggregates. Connecting reducers alone cannot supply supported
rankings; no empty storage or guessed mechanism classification was added.

The next population pass repaired four engineering dependencies:

- The existing admission queue now prioritizes current-season Empty Games
  exclusions even when a player proof already exists. This brings 824295's
  stale admission ahead of general maintenance. Same-input terminal checks
  and bounded retries remain unchanged; two focused queue checks pass.
- Dashboard family rotation now bounds offense priority across changing
  repair receipts and implementation hashes. Independently ready siblings get
  a turn before another offensive priority turn. Waiting-source and exhausted
  retries remain excluded. Nineteen focused family tests pass; NiFi's existing
  timer uses the change after the active build, without new lanes or concurrency.
- Contribution calculation now accepts explicitly uncredited error steps in
  otherwise supported independent-running paths. Complete retained cases
  822685/73 and 822688/33 yield TFS -7/12 and -5/4 respectively; only the actual
  independent first-to-second advance earns running credit. Three focused
  regressions pass; missing attribution and incomplete histories stay withheld.
- Defensive player projection now accepts its already checked independent
  roster instead of also requiring unrelated whole-game batting/run admission.
  Four focused tests preserve complete defensive observations and exact means.
  This removes a secondary blocker for 824295/824807, but does not make incomplete
  defensive act inventories complete or promise immediate new defensive ranks.

These changes require publication by the existing NiFi owners before new player
counts can be claimed. Low available host memory also defers repair stages under
their existing 1-1.5 GiB requirements; no memory limits were weakened. SR1B's
separate corrected classification process remains under review; the user's SR1
choice to preserve separate judgments does not implicitly accept that additional
containment/input-chain pattern.

The subsequent boundary-census fix retires an outgoing runner at its already
reconciled replacement endpoint. In retained 822678, PAs 68-69 now expect the
actual two runners rather than retaining the replaced person as an additional
occupant. Independently supported incoming movement establishes later state;
administrative replacement or automatic placement alone does not. Pending
unknown entries now carry the existing C3 issue into later PAs until supported
movement/termination, and reset at the next half. This prevents an absent graph
stasis from being mistaken for an empty base. Two focused checks cover both
replacement and zero-episode placement. Prepared metadata has 2,276 later
graph-conformance rows in 495 games following replacements; that is an upper
bound for investigation, not a claim that this fix resolves them all. Existing
NiFi B2/PA refresh owns execution; no RML or RDF changes are required.

At the December 5, 14:14 UTC bounded check, offense build
`20261205T133047Z-dashboard-offense-fbc23873` was healthy: 2,460/2,460 game
calculations and 2,200 player-game preparations, with a ten-second-old checkpoint.
It then ended at 14:15 UTC waiting for participation evidence in 2,364 games;
it did not publish. Available host memory had recovered to approximately 1.6 GiB
after the user's app cleanup. The existing complete participation publication
remains served. The builder now checks for definitely absent batting/individual
participation inputs before expensive calculations when retaining that valid
publication. Three focused checks cover early waiting, subsequent publication,
and recovery from a damaged prior snapshot. The normal publication checks remain.

Contribution Mix no longer applies one batter's classified-PA mismatch to every
player in the game. Full PA inventory, each player's complete PA ownership,
runner census and affected-participant uncertainty remain mandatory. Retained
824051 restores 49 of 52 player-game products; its three ambiguous participants
remain withheld. Four focused checks pass. This is a calculation result, not a
published season-player gain.

The repair observer now distinguishes exact resolved historical Empty Games
failures from active work using checkpoint hashes in the existing current plan.
It preserves the original receipts and rejects stale plans or changed failures;
four focused checks pass. HISTORY's producer fingerprint now includes only the
batting-module helpers it actually uses, plus all its existing other dependencies.
Unrelated future batting-census edits no longer reopen history validation.
Existing proofs retain their original producers and require the normal refresh;
no compatibility bridge or admission relabeling was added. The focused history
component's 24 tests pass. The last served snapshot still has seven populated
cards; these changes do not close any full-population delivery box.

The participation bottleneck has a separate dependency repair. The owner can
reuse an existing Jena report for the exact same promotion/RDF only when the
current retained source yields byte-identical participation SHACL and all
receipt/source/report hashes remain valid. It recomputes the existing outcome,
preserves the original producer, and keeps a missing or incompatible PA-boundary
child pending independently. The known prior-stricter B1 prefix change is bound
to its exact implementation; future census changes do not inherit that reuse.
For 822678, the read-only check restores all 56 admitted roster players with
the original source and report. A later retained response changes PA 58 from
Error to Single and is correctly refused for that report. This avoids treating
source revisions as a replacement for existing accepted evidence. The five
focused regressions cover reuse, changed artifacts/data, future code changes,
and continued boundary refresh. NiFi still owns the resulting publication;
the 2,364 pending games are not claimed restored from this one-game check.

The next offense attempt (`20261205T150535Z-dashboard-offense-bc165496`)
failed before calculation because its immutable runtime omitted K1's accepted
review JSON. Release capture now includes design-record JSON decisions and
inventories, while excluding historical executable examples. Two focused release
checks pass. The running one-minute NiFi timer captures committed code on its
next permitted turn and retains existing derived checkpoints; no manual rebuild
or processor reconfiguration is required. Family rotation remains independent.

The Empty Games queue now prioritizes its two current-season excluded games
ahead of general missing-participation maintenance, preserving direct handoffs
and same-input retry limits. Two focused checks verify 824295 and 823082 run
before an older unrelated wait. 824295 now has 52/52 admitted participants and
supported EG6C source conditions; its changed scoped resolution constraints
still need the existing NiFi check. 823082's D3 addition is already promoted.

Run Contributors now retains an exact distinct-person total when every possible
owner of an unattributed safe step already has independent positive evidence
elsewhere in that complete history. The step receives no contribution credit.
Retained 822854's affected run has breadth two and no remaining unresolved runs;
823172's affected run has breadth three, with three unrelated missing histories
still unresolved. Unknown actors, additional possible contributors, conflicting
channels and missing episodes stay withheld. Five focused checks pass; these
are calculation results awaiting NiFi publication, not season population gains.

Two-Strike Extension Rank's prepared inputs were withheld across 2,460 games
by stale count-proof identity, before its reducer ran. The count owner now
recognizes the exact unchanged dependencies across the unrelated B1 edit;
actual count/B1 implementation changes still close that compatibility. The
shared loader also retains exact-promotion reports with the same source producer
across loader-only changes, preserving original positive and negative outcomes.
All existing receipt/RDF/source/shape/report checks remain. Focused owner tests
pass; read-only loads restore the original admitted checks for 822773 and 823505,
including 822773's zero-pitch PA exclusion. Their retained graph calculations
classify 84 and 85 PAs, with 45 and 34 two-strike-eligible PAs. Full-season
reference completeness and publication remain required; these examples do not
establish a complete reference population.

The dashboard overview now carries five named rows per leaderboard/mechanism,
with the full qualified-player count, qualification and exclusion summaries.
Opening a card fetches its complete ranking and evidence; automatic overview
loading no longer downloads that detail. The live pre-change overview was
2,352,415 bytes and took 22.06 seconds under severe host memory pressure.
Nine focused checks preserve full detail results, counts and separate mechanisms;
the 655-player fixture shrinks from 1,233,073 to 5,950 bytes. This is a serving
improvement, not a new metric population or a production latency claim.

Published in `bdcca106` and deployed by restarting only the Explorer. The first
live post-restart overview returned 51,762 bytes in 6.69 seconds (97.8% smaller
than the pre-change response). Empty Games detail returned all 655 named players
in 1.93 seconds; its first five exactly match the preview and both use the same
full-season range. All nineteen cards retain their full counts; seven boards
remain populated, no population is complete, and seven Empty Games player
exclusions remain. These are individual timings under current host conditions,
not a claim that the five-/two-second targets are met consistently.

The review integration check confirms a prerequisite before SQL wiring: the
accepted MLB-game producer supplies mapped dispositions and exact pitch-subject
attribution, but not a mechanism census, complete resolved-review population,
or all eligible decisions with decision-time availability and actual outcome
dependence. The existing reducers correctly require those inputs. Complete the
owning review contract and supported query inputs before connecting player rates;
mapped-review diagnostics cannot stand in for an admitted population. This does
not establish that the original provider lacks the evidence.

C4/D4 acceptance was published in `c61e7709` before implementation. C4 now
projects only the existing C3 placement-unknown PA/history pairs from a checked
retained B2 census. The original source bytes, physical-boundary issues and proof
status remain intact; new PA SHACL checks the placement judgment, rule input,
decision, Person, second-base identity and complete membership before the metric
uses that anchor. No RML, physical stasis or timestamp is added. The retained
823585 witness identifies four placement boundaries; a focused RDF-to-calculation
example gives third-out TFS of -3/4 with zero placement progress. These are
implementation witnesses, not published season population gains.

D4 adds distinct recorded-act/agent products and prepared player/game means,
observation counts and contact-coverage totals. The two public cards replace
the strict cards while the strict IDs remain queryable and PAQ-2.1 is unchanged.
Missing recorded facts still exclude affected player records; no sample is not
zero. Existing paired family readers retain their known products while new IDs
await publication. Defense/review builds reuse exact pre-C4 graph answers with
their original provenance; offense/combined obtain the new placement bindings.
The existing NiFi admission owner discovers stale D1 checks and C4 PA children.
Unknown older D1 review-selection dependencies still require its bounded refresh
from retained evidence; the implementation does not bless those old negatives
or recover new source inputs. Both delivery boxes remain open until publication.

Implementation is published in `4716bbbd`. After restarting only the Explorer,
the live overview returns all nineteen public cards over 2,429 selected games;
the two new recorded products explicitly report `FAMILY_PUBLICATION_PENDING`.
The seven populated boards and 655 Empty Games players are retained. The strict
`resolution-depth` detail endpoint still responds under its original identity.
Source/admission, prepared-SQL, mixed-reader and UI focused checks passed.
NiFi owns the affected evidence refresh and derived publication asynchronously.

The December 5 publication follow-through found two scheduling defects and a
roster dependency: defense finished 2,460 game preparations before waiting on
144 participation checks; the combined build then held the heavy-worker lease
while admission work was excluded. The dependency queue read only offense's
terminal waiting list. It now consumes all four existing family wait lists,
and all families check participation before expensive preparation. A dependency
wait gives admission work the existing ten-minute handoff even after the RDF
repair-priority phase has ended.

Defense/review preparation can now reuse the unchanged roster target from its
original checked SHACL report when unrelated batting constraints changed. The
owning loader verifies the exact promotion/RDF and original artifacts, compares
the current roster constraint and returns roster evidence only. It does not
grant PA counts, batting eligibility or child checks. Pending 822703 and 822780
both expose their verified rosters through this route. Focused source, queue,
builder and resource-handoff checks pass; published population gains still
require the owning build to finish.

The C4 refresh also reuses exact pre-change offensive/combined query answers
when a fully admitted B2 proof and its checked complete census establish that
the unchanged game has no placement histories. Placement games and unavailable,
partial or mismatched evidence still query normally. Reused answers retain their
original query hash; this avoids unnecessary graph reads without treating the
new calculations as already published.

### 2. Complete shared inputs and publish their dependent products

These are shared repairs, not a requirement to finish all source families before
publishing any metric. Use existing RDF first; distinguish missing facts, stale
admission evidence, query/consumer defects and unpublished derived products.
Publish supported improvements as they become available, then close each metric
only at its full-population finish line. Take the first failed layer through its
existing owner; one substantive defect gets the smallest useful developer check.

- [ ] **M1 - Eligibility and denominators:** complete official PA recipients, actual participants, exact PA/batting-game counts and team exposure for every applicable player-game. Consume accepted substitution/interrupted-turn evidence and propagate the counts required by each metric's actual denominator; no appearance threshold applies.
- [ ] **M2 - Positive offense and channels:** complete contact/award attribution, binary help decisions and independent-running episodes/channels. Reuse supported binary positivity without inventing numeric distance; preserve error/FC exclusions and one positive per play/channel. Deliver Reach, Help, Mix and Empty Games through their own requirements.
- [ ] **M3 - Numeric contribution and damage:** complete original paths, immediate base/out states, credited distance where needed, final states, attributed outs and stranded survivors; allocate shared-out/independent damage once. Preserve unsupported hit/error distance or strategy as explicit gaps. Deliver Contribution, Runner Out/Loss, Opportunity Lost and Empty Game Damage independently where their inputs suffice.
- [ ] **M4 - Scoring histories:** account for every counted run, complete personal history and state-changing episode. Resolve contributor ownership separately, so supported history length does not wait on unknown contributors. Deliver both run-construction products.
- [ ] **M5 - Pitch/count histories:** complete the applicable ordered count/pitch population through accepted foul, review, substitution and count-award patterns. Identify first two-strike state, nonterminal physical pitches and terminal event; awards must not become invented pitches.
- [ ] **M6 - Defensive populations:** identify the actual failing source/admission/query layer; complete applicable play, act and agent coverage and player projection. Count distinct supported acts/agents without requiring strict act chronology or treating scorebook credits as a complete act inventory.
- [ ] **M7 - Review populations:** complete resolved reviews for overturn rate and all legally eligible decisions for dependence rate, including never-reviewed decisions. Resolve affected players, mechanism, decision-time availability and actual final-outcome dependence; keep mechanisms separate.
- [ ] **M8 - Season references:** prepare each of the four complete references as its own dependencies finish: contribution for PAQ; contribution plus immediate situation for adjusted PAQ; count histories for extension rank; contribution plus applicable extension/defense for tie-breakers. Preserve exact ties and season/cutoff populations independently of display dates.

### 3. Deliver all nineteen public metrics

Empty Games has a complete published population. The other eighteen metric
boxes remain open. Each uses its [inventory row](#all-nineteen-public-metrics)
and the [definition of done](#definition-of-done). The December 14 work order
tracks restoration of HTTP access to the published results.

- [x] **Empty Games** - December 6 full-season card/detail: 662 applicable players, zero unresolved exclusions, supported zeros included and no appearance minimum. Build `20261206T140948Z-dashboard-offense-21f916b7`; [delivery evidence](serving/METRIC-READINESS.md#december-6-thirteen-populated-cards-one-complete-population). Dependencies: M1/M2.
- [ ] **Offensive Reach** - complete average distinct positively helped histories per PA. Dependencies: M1/M2.
- [ ] **Help Without Advancing** - complete helping numerator and zero-batter-progress PA denominator. Dependencies: M1/M2.
- [ ] **Contribution Mix** - complete pooled play/channel counts and supported batting/running attribution. Dependencies: M2.
- [ ] **Plate Appearance Contribution** - complete mean attributed progress minus destruction and erosion per PA. Dependencies: M1/M3.
- [ ] **Runner Out Rate** - complete directly damaging PA count and runner-aboard PA denominator. Dependencies: M1/M3.
- [ ] **Runner Loss per PA** - complete weighted direct runner loss, including zero-loss applicable PAs. Dependencies: M1/M3.
- [ ] **Scoring Opportunity Lost** - complete actual-end-state erosion per eligible PA. Dependencies: M1/M3.
- [ ] **Empty Game Damage** - complete average damage per Empty Game and correctly isolated missing-evidence exclusions. Dependencies: M1/M2/M3.
- [ ] **Scoring History Length** - complete mean state-changing episodes per counted run scored by the player. Dependencies: M4.
- [ ] **Run Contributors** - complete mean distinct supported offensive contributors per run scored by the player. Dependencies: M2/M4.
- [ ] **Plate Appearance Quality** - complete player means of season-reference PA contribution percentiles. Dependencies: M1/M3/M8.
- [ ] **Situation-Adjusted PAQ** - complete player means of PA-opening base/out-cohort percentiles under PQA1. Dependencies: M1/M3/M8.
- [ ] **Two-Strike Extension Rank** - complete applicable extension percentiles and observation counts. Dependencies: M1/M5/M8.
- [ ] **Recorded Defensive Acts** - complete recorded-act averages for players who actually acted in the verified recorded plays, with D4 contact coverage and sample counts. Dependencies: M6/D4.
- [ ] **Recorded Defenders Involved** - complete distinct recorded-agent averages for those recorded participating plays, with the same coverage disclosure and no appearance minimum. Dependencies: M6/D4.
- [ ] **Replay Overturn Rate** - complete affected-player resolved/reversed review results, separated by mechanism. Dependencies: M7 and prepared integration.
- [ ] **Outcomes Changed by Review** - complete affected-player dependent/eligible decision results, separated by mechanism. Dependencies: M7 and prepared integration.
- [ ] **PAQ with Tie-Breakers** - complete applicable lexicographic reference and player averages from a current combined publication. Dependencies: M1/M3/M5/M6/M8 and combined handoff repair.

### 4. Finish the selected-range experience

Use the existing component/API/browser checks when the corresponding behavior
changes; these items are delivery requirements, not a new aggregate test suite.
Do not withhold a correct population publication for unrelated optimization.

- [ ] **Range correctness:** published results pool exact sums/counts or numerators/denominators for the selected period; Empty Games stays a count, Mix uses pooled channels, and percentile references stay fixed to season/cutoff. Preserve complete metric denominators through trades and incomplete data.
- [ ] **Visible delivery:** automatic full-season load shows top fives and opens all supported players on card selection; names, values, observation counts, units, descending ties, dates and card/detail totals agree. Supported zero, inapplicable and incomplete states remain distinct; small samples remain visible.
- [ ] **Range changes:** existing full-season, month/week, custom cross-month and empty-range behavior works; obsolete responses cannot overwrite a newer selection. Inspect only the relevant existing smoke coverage and live behavior.
- [ ] **Prepared serving:** UI requests only read/filter/lightly aggregate prepared SQL; no source recovery, SPARQL, history reconstruction or season scoring. Record measured first-load/warm response times against the existing five-/two-second targets and repair measured bottlenecks.
- [ ] **Full delivery:** all nineteen metric boxes are closed, all applicable players are accounted for, and the existing readiness record links the actual published population and range results. No completion claim based solely on code, tests, graph totals or submitted jobs.

### 5. Preserve and finish the other existing products within their scope

Additional product deliverables remain tracked separately and do not block the
nineteen-card suite; shared inputs required by those metrics remain necessary
under M2/M3. These items concern existing formulas/routes and confirmed defects;
they do not add new
cards, source acquisition or season-wide SQL migration. Use the
[additional-product inventory](#other-existing-calculations-and-products) for
the full legacy query list and requirements.

- [ ] **Independent running components:** complete advancement, damage and net inputs needed by dependent metrics, including zero-PA runners and shared-out ownership; retain their existing presentation scope.
- [ ] **Roles Played:** preserve the four actually realized role kinds in backend products through affected changes; no public role card or assignment-based counting.
- [ ] **PAQ/Reach summaries:** feed existing medians, quartiles, distributions and multi-history rates from complete underlying observations without rounded/daily-summary averaging.
- [ ] **Legacy Explorer products:** reconcile shared changes with PAQ-1/Good At Bat, Empty Game analyses and all seventeen cataloged query contracts; fix confirmed breaks in their existing owners/routes and retain versioned meanings. Record any product-specific unresolved limitation explicitly rather than declaring the whole catalog complete.
- [x] **Jimmy reference scorecard:** attributed ten-player/35-entry source example is implemented and documented in `serving/JIMMY-SCORECARD.md`. This closes only the reference-example deliverable.
- [ ] **Jimmy rules:** establish faithful FC/error allocation, MOV/RUN split, available-value timing, running attachment/substitution and auxiliary metric rules from primary material; document any remaining ambiguity without importing BaseballO or another site's rules.
- [ ] **Jimmy automation:** after the faithful rules and any genuinely required modeling decisions are settled, implement and publish the supported collection through the existing architecture with full applicable-player coverage. Missing Jimmy rules do not block original metrics.

## December 3 direction: Jimmy's metrics and BaseballO's metrics

The user requested a fresh assessment, restarted the local services, and chose
to adopt Jimmy O'Brien's metrics as their own attributed collection while
continuing BaseballO's original work. These are two collections within the
existing serving architecture. Jimmy's definitions retain their identity;
BaseballO's nineteen public metrics retain their accepted meanings and delivery
requirements. The original suite is not an implementation of Jimmy's formulas.

Jimmy's published scorecard is reproduced as an attributed source-example tool.
Automating his scores from existing RDF remains pending the unresolved rules
below; the immediate production work is the original suite's Offensive Reach.
Use his [scorecard](https://docs.google.com/spreadsheets/d/1lLaSNr0QLMFnHk5purOTr0GSOLM_rCDFCp3c-TbzdYI/edit?gid=582354462)
and [explanatory episode](https://www.youtube.com/watch?v=0JiQMywjFRA) as the
primary references. His Quality At Bats discussions are a related candidate;
their exact current definition still needs to be established.

- Record the source version, formula, attribution rules and worked examples
  for each Jimmy metric before presenting results under his name. Unspecified
  cases stay identified rather than silently borrowing BaseballO's rules.
- Keep each collection's names, explanations and results distinct. Credit the
  creators and historical inspiration; label any BaseballO adaptations as ours.
- Treat [Ninety Feet](https://ninetyfeet.org/about/) as an independent comparison.
  Its BG+, Net BG and detailed allocation rules are that site's implementation,
  not established Jimmy definitions or an endorsement from Jomboy Media.
- Start with a small set of explainable plays and games, then deliver full
  selected-period player results. Share existing evidence and engineering where
  useful without making one collection wait for all of the other collection.
- The [calculation specification and reference scorecard](serving/JIMMY-SCORECARD.md)
  reproduce all ten named players and 35 entered rows from the published
  current-weight example, with source-cell explanations and a disclosed footer
  correction. This is a source-example tool, not a populated season metric.
- The user then chose to keep Jimmy's collection faithful and finish the existing
  BaseballO metrics while seeking his missing rules. Resume full-population
  delivery with Offensive Reach. Its measured December 3 baseline remains
  210 scored players, 23 qualified, and 452 rostered players excluded for incomplete
  records. Jimmy's automated season collection remains pending its FC/error,
  extra-advancement, base-state timing and running-attachment rules; no BaseballO
  adaptation has been chosen. Do not borrow another implementation's rules and
  present them as Jimmy's. No new source facts, ontology terms or RDF rebuild
  are authorized by this delivery direction.

The user clarified that marginal completion does not count as success. A source
example, passing check, submitted build or partial ranking cannot close a season
delivery. Each delivery must name its usable result and actual population;
automated metric completion requires the whole applicable population. Preserve
the original nineteen-metric finish line while delivering the collections
independently.

### Offensive Reach delivery work, December 3

Keep the current complete Empty Games publication available. Complete Reach's
applicable full-season population before calling it delivered, then apply the
same repaired inputs to the other original metrics under their own contracts.

1. Consume already-complete batting contributions in the player summaries even
   when unrelated running attribution remains unresolved. Commit `4b27d223`
   implements this for Reach and Help without invalidating the retained game
   calculations. The existing NiFi SQL owner prepares the updated rows.
2. Finish the participation checks holding the offensive candidate. Commit
   `333f8f93` makes the admission owner prioritize the candidate's actual pending
   games as well as exclusions in the retained publication. A retained result
   does not erase a new promotion's need for its own check.
3. Finish exact official-PA credit through the accepted source owners. The
   published baseline's 130 excluded player-game rows are accounted for: 11
   already have newer admitted checks; 57 lack compound results; 12 lack EG4
   credit; one has an obsolete triple-play census expectation; 25 have batter
   replacement reconciliation issues; 15 have interrupted-turn expectations;
   and nine have sacrifice-fly compound-result gaps. These counts describe
   that publication, not the evolving working database. The triple-play
   expectation repair is included in `4b27d223`; unchanged SHACL still has to
   find its already-mapped result and exact official count.
4. Repair actual missing attribution through its accepted source owner. Bounded
   checks of 823082/63, 824216/7 and 824215/69 found the same missing attribution
   in current RDF and retained SQL. Do not assign unknown companion movements
   zero batting credit merely because they lack an award/contact link. Preserve
   the existing meaning while resolving source coverage or its explicit review.
5. Measure the published full-season API population and player totals after
   NiFi publication. A fixed reader, successful test, queued source repair or
   complete working database is not the delivered result.

The EG4 owner correction is published in `6d1cdccb`: complete Empty Games no
longer hides the six already-approved games still needing exact PA credit.
It selects only existing official-credit mappings for those substituted turns.
The user explicitly accepted two source execution scopes on December 3:
[K2](archive/design-records/mlb-game-compound-selection-completion/README.md) covers 17
compound-result turns and its generic review/foul-tip selector fixes;
[A2](archive/design-records/mlb-game-offensive-attribution-completion/README.md) covers
retained-input discovery and targeted completion of existing secondary-error
and Walk/HBP award patterns across the regular-season offensive exclusions.
Implement these accepted decisions through the existing source and serving
owners. Acceptance alone does not submit repairs or complete populations.

K2's generic selector and retained-input owner are implemented. All 17 reviewed
turns select with the current code; the separate compound worker keeps one
writer and processes a bounded batch with each game's admission handoff. The
same update corrects B1's supported unfinished-turn handling and retains exact
selected census corrections before source retirement. Six interrupted-turn
cases have sufficient retained responses for that path. Prior valid evidence
keeps its original producer; these changes do not request corpus regeneration.
Source promotion and the resulting published player population remain NiFi's
delivery stages, not outcomes established by the focused developer checks.

A2 is implemented in the existing runner repair worker after the finite
official-PA backlog. It reads the SQL owner's retained offensive evidence,
records exact promotion/row/source identities, and uses only retained responses
for the two approved mapping families. Each request retains bounded retries;
successful additions hand their affected games to the existing admission owner.
The three reviewed witnesses select exactly their documented missing patterns.
Other discovered exclusions may have no supported A2 addition and remain gaps.

The failed December 3 offense build exposed an evidence-publication defect:
repeating a PA check could overwrite the child report referenced by a player
check. PA evidence now publishes atomically at immutable content-addressed
paths. Existing valid references remain usable; a changed legacy dependency
requires its owning check to run again rather than aborting unrelated SQL work.

Nine interrupted-turn and seven separately recorded substitution cases have no
retained complete response. Five substitution cases have current withheld
player proofs; two first need the existing admission owner to refresh theirs.
The existing September 30 named-game recovery authorization covers these exact
recorded failures. The runner repair owner can recover their witnesses with
two recorded acquisition attempts per case/promotion, preserve the original
census and refresh the selected player checks against existing RDF. This branch
runs no RML and changes no RDF; it is separate from K2 and A2's retained-input
limits. Completion still requires the resulting published player rows.
The original nine requests and acquisition budgets remain intact. If another
owner supplies a resolving retained witness first, reuse it for the selected
graph check without acquiring again. Do not treat historical failure evidence
as a current player proof, or let one conflicting source stall other cases.

Five additional retained compound-result cases are documented in
[K3](archive/design-records/mlb-game-terminal-compound-selection/README.md). Four have
corroborated terminal evidence requiring generic selector corrections; the
fifth needs an explicit decision about a complete runner chain whose prose
omits the final out. The user explicitly approved K3A and K3B on December 3;
their separate decision record is published in `9389d857`. Three additional
sacrifice-fly cases lack retained responses. The existing compound owner now
registers those as conditional jobs under September 30's named-game recovery
authority and the prior EG6C selection boundary. K3 does not authorize expanding
those three retrospective selections. Unknown or unsupported recovered source
remains unresolved; registration does not establish a successful addition.

K3's generic selectors and five retained-input jobs are implemented. The focused
check selects all five K3 witnesses and all seventeen existing K2 witnesses with
their original runner-row identities. Future ingestion uses the same generic
selectors. NiFi still owns targeted addition, admission and SQL publication;
selector success alone does not establish populated metrics.

The retained-player reader also failed to revisit old substitution errors even
when the unchanged B1 parser already reconciled the retained complete response.
Eight documented turns now project only their resolved current census rows,
preserving the original roster, official counts and all unrelated issues. The
ordinary admission refresh selects those older withheld player checks once.
This is expectation reuse over existing source and RDF, not an RML change.
Six more turns reuse RML's existing single-batter decision instead of B1's
duplicated administrative-prefix allowlist. All fourteen source expectations
resolve in the focused retained-evidence check; the distinct two-PH case
822918/48 remains withheld by the official-credit selector.
Its [EG4N decision](archive/design-records/mlb-game-initial-batter-credit-normalization/README.md)
was explicitly accepted December 3: EG4's repeated-chain exclusion ignores a proven untouched
initial lineup change before the one actual-batter replacement. The supported
0-1 flyout would credit Crawford under the unchanged ordinary-result rule.
Acceptance was published in `e3d8f204`. Its generic source selector and exact
retained-input four-map credit job are implemented. The source census assigns
Crawford the PA, but the existing RDF has only his legacy generic Batter Act
and lacks Robles's Batter Role/Act and automatic-strike pattern. Current Q4
would also choose a different Crawford Act IRI. Credit alone cannot complete
this game's exact B1 inventory. Preserve that explicit gap; do not duplicate
Crawford's act, reassign its children, or weaken the graph check.
The complete additive repair is accepted as
[Q4L](archive/design-records/mlb-game-legacy-batter-act-identity-reuse/README.md),
explicitly accepted December 3. It preserves established act identities and covers all matching
2026 regular-season offensive exclusions with verified retained input, a unique
terminal-batter legacy act and a missing count-award participant with no
delivered pitches. Nonmatching legacy cases stay separate. The identity choice
must persist through later admission refreshes, not only the initial repair.
Q4L is implemented in the existing Empty Games repair owner. It discovers the
approved family from prepared offensive exclusions, binds each request to its
retained response and current promoted RDF, and selects only the missing
participant, count-award and official-credit maps. The retained B1 census carries
the verified existing act identity through subsequent source-only refreshes.
The retained 822918/48 developer fixture produces 44 new triples and conforms to
the composed owning SHACL, preserving all old triples and both Crawford swings.
The implementation does not establish runtime completion: NiFi still owns
addition, admission and publication of the affected rate rows.
NiFi completed 822918's retained identity projection at 19:16 UTC on December 3.
The 19:17 player check admits all 52 rostered players, including Robles and
Crawford, and confirms the complete roster. That final handoff changed proof
references only; its graph facts were already present. This completes the
worked game's identity repair, not the matching family's published metric
population. Legacy promotions without a batting-proof field now retain the
existing independent B1 proof and its exact source binding through the repair.
Successful rate repairs now receive one prompt offense build before normal
family rotation resumes; a failed build consumes that priority too.
An offense build waiting for participation evidence now yields until its inputs
change instead of repeating the same blocked build. Actual admission receipts
wake the existing SQL owner; independent metric families can continue meanwhile.
The shared resource owner also gives source repairs their existing ten-minute
window after a blocked or failed SQL build, not only after publication. This
prevents a second dashboard family from immediately consuming the slot needed
by the first family's missing participation checks.
Repair discovery now reads the latest prepared offensive evidence with a
read-only SQLite snapshot; it no longer waits for a successful publication to
discover what is preventing publication. The published pointer remains the
exclusive UI input. Compatible player-proof selection also preserves valid
original roster evidence when a later response only omits unused zero-PA
players, and skips broken child references without accepting those proofs.

The substituted-strikeout reader correction recovers four complete Reach and
four Help player-games in retained prepared evidence. It keeps the official
PA recipient separate from the actual terminal batter and requires supported
zero batting progress. It does not infer positive histories or clear the
remaining source-attribution/history gaps.

The source batch explicitly accepted December 3 is recorded in the
[design archive](archive/design-records/README.md): A3 covers 70 contact-membership
candidates, with separately bounded A2R/A3R recovery of identified unavailable
inputs. H6–H10 account for all 18 diagnosed Reach plate appearances with
missing history support. Implementation follows this separate approval record.
H7 permits complete history membership despite a missing clock measurement; H10A
specifies an exact duplicate-episode correction, and H10B separately accepts
binary Reach support from an independently adjudicated single. Neither that
binary decision nor the identity correction assigns hit/error distances.

The batch is implemented in the existing source and serving owners. H6/H7/H8
retrospective execution is restricted to the reviewed source hashes and history
keys; H9 and future ingestion use the accepted generic boundary selectors.
NiFi completed H10A at 20:55 UTC on December 3: exactly 30 removed triples and
five added record links, leaving 33,895 triples before subsequent history
additions. It acquired no input. The receipt is
`pipeline/control/mlb-game/history-addition/824327-identity.json` under the
runtime state root. Its exact correction precedes history additions in the
existing NiFi lane; it does not establish H10B's complete history or a new
dashboard population.
The A3 fixtures select two and three missing memberships, and separately
approved recovery uses retained inputs first with two recorded network attempts
per identified request. H10B prepares binary Reach from the complete safe
history and adjudicated single. The existing C2 owner keeps aggregate numeric
attribution unavailable; no unsupported error annotation or distance is added.
The remaining additions and next prepared dashboard publication remain
NiFi-owned delivery steps. The continuation repair preserves completed fixed
history additions through their exact additive promotion ancestry and original
retirement receipts, so later additions do not trigger requests for retired
inputs. Newly approved history requests receive a bounded discovery turn ahead
of older waiting jobs. The existing repair observer also includes the offensive
attribution and batting-witness owners; their recorded failures cannot disappear
from the summary merely because they share the runner worker.

The existing A2/A3 owner now prioritizes near-complete player records with known
participation meeting the accepted 40% full-team schedule rule, while rotating
through the remaining jobs. Named B1 witness recovery can also proceed from its
exact recorded source issue when the player proof is absent. NiFi execution
and resulting player-population gains remain pending; scheduling changes do
not establish completed metric coverage.

[D3](archive/design-records/mlb-game-defensive-indifference-completion/README.md)
was explicitly accepted December 3, 2026:
the existing D2 selector recognizes a defensive-indifference advance in
822711/75, but its accepted retrospective execution was limited to EG1's old
inventory. The accepted scope permits retained-only completion for matching
current offensive exclusions. Its implementation follows the separate
acceptance commit in the existing offensive repair owner: add only the missing
existing act type and update that selected runner-resolution expectation before
the unchanged graph check. The retained 822711 witness emits exactly one triple
and passes selected SHACL. An immutable request may use an already-retained
verified response, including a prior authorized recovery; D3 cannot use a
current acquisition request. These checks do not establish a runtime promotion
or a newly populated player.

The offense attempt ending at 19:48 UTC retained the prior publication while
nine participation checks were pending. Its immutable release was captured at
19:17:27, before the Q4L reader fix was committed at 19:18:20; the current reader
loads the complete 52-player proof for 822918. The next NiFi launch captures
that correction. The other diagnosed participation handoffs remain with the
existing admission queue; current retained censuses reconcile, and recorded
memory deferrals are execution limits rather than new semantic gaps. This
attempt is not a new dashboard publication.

The remaining current foul-repair failure in 824862 was an irrelevant clock
comparison: a recovered response moved one selected pitch start by one
millisecond, while the five authorized foul maps emit no clock facts. The
owner now compares every non-clock event field exactly and retains the
original promoted census, timestamps and source hash for unchanged SHACL.
Its normal implementation-sensitive retry will execute the existing repair.
The twelve recorded compound failures predate current K2/K3 selectors; all
twelve retained cases now select their approved compound parts. These are
retry-ready source selections, not completed promotions or published scores.

The December 3 full-season API assessment serves 2,429 regular-season games:
seven of nineteen original leaderboards have qualified players, and only Empty
Games has a complete population (662 players; 11,757 Empty Games). NiFi's
earlier scoped history inventory had 855 completed selections and none pending
at that check; this does not include the newly diagnosed H6–H10 selections.
Other repair failures and metric coverage gaps remain. Preserve that completed
Empty Games result while developing both collections. The older execution plan
below remains the original-suite backlog, subject to this new delivery direction.

## Historical October 13 handoff: history batch complete; development paused

This section records the October handoff. Services resumed on December 3;
the direction above supersedes the development pause.

The user asked to unblock the five remaining discovered history repairs, then
set this project aside. Do not start another metric expansion or repository
sweep as part of this handoff. Resume the execution plan below when requested.

The shared defect in games 823064, 823394, 823546, 824654 and 824998 was one
missing, already-approved defensive-indifference act classification per game.
Commit `3d22162c` makes the history worker include that unchanged D2 mapping
alongside its selected histories. It also removes false pending counts for
superseded fixed-list repair requests. The focused 27-test check passed.
NiFi completed and promoted all five repairs by 21:09 UTC (5:09 p.m. Eastern):
20 histories and 155 added triples. Its 21:10 report lists no pending discovered
or fixed history repairs and no history-repair failures. The owner receipts are
under `pipeline/control/mlb-game/history-addition/` and `repair-status.json`.
All five runner-resolution checks pass. Three games still retain their existing
whole-history population limitations despite passing selected-history graph
checks; completion of the requested additions does not erase those limits.

The published dashboard remains available at `http://127.0.0.1:4173/metrics`.
The latest measured full-season Empty Games population is 662, with no appearance
minimum. Batting rates now require a PA in 40% of selected team games, rounded up.
Other rate/defensive/review coverage remains unfinished; see
[metric readiness](serving/METRIC-READINESS.md) before resuming. Fixing this
history batch does not make all nineteen metrics complete.

Daily acquisition keeps its existing schedule. The October 6 optional-work
deferral remains in force. Dashboard SQL and routine admission refresh were
temporarily paused to let these five repairs use the shared memory slot. Both
were restored to RUNNING after completion; the operational receipt is
`operations/history-repair-handoff-2026-10-13.json` under the runtime state root.
The interrupted SQL build retains its checkpoints and published snapshots;
NiFi owns its subsequent derived updates. Development is paused, not daily
acquisition or the restored runtime workers.

## Fixed architecture and scope

```text
Authorized source ingestion: API -> RML -> source SHACL -> authoritative Fuseki
Metric serving: existing RDF -> SPARQL and calculations in NiFi -> prepared SQL -> UI
```

Authoritative RDF is persistent. Reviewed game query indexes and SQL products
are derived and replaceable. Seven detachable MLB source modules own acquisition,
validation, promotion, retry, quarantine and provenance. Cross-source work begins
at the triple store. The dashboard's SQL owner is independent of source ingestion,
the legacy report builder and authority SQL.

On October 9 the user approved [independent offense and defense publication](archive/design-records/dashboard-offense-defense-isolation/README.md).
The same Dashboard SQL owner now schedules offense, defense, combined metrics
and other metrics separately, sharing the existing working store and memory
lease. Each family publishes an immutable prepared snapshot; the dashboard
combines those snapshots with their own freshness. A defensive exception does
not roll back, delay, or relabel offensive results. Actual runner outcomes remain
offensive dependencies. Isolation neither changes the accepted contribution
rules nor counts incomplete players as complete.

Metric, performance and UI work starts from existing promoted RDF. A missing
input is a precisely recorded gap. An approved source addition preserves unrelated
RDF; a full RDF rebuild requires explicit authorization. The September 17 batch's
permission is not a standing rebuild instruction.

## 1. Complete the nineteen metrics: execution plan

Updated October 13, 2026. Empty Games reached its complete published player
population at 21:36 UTC on October 12, then regressed to 608 when a new build
overtook the participation checks for two repaired games. The 02:30 UTC
publication on October 13 restores all 662 players, with no summary gaps.
The handoff repair retains complete results during future pending checks.
Continue with the offensive rate/contribution families
and the shared count/history repairs; keep the nineteen-population finish line. The execution sequence
below replaces the earlier immediate-work list; prior versions remain in Git.
[Metric readiness](serving/METRIC-READINESS.md) retains
publication measurements. [The gap register](sparql/metrics/gap-register.json),
accepted decisions, and the presentation/qualification contracts retain the
metric meanings. This update changes the plan, not runtime behavior or semantics.

The [October 12 full RML cross-metric audit](serving/RML-CROSS-METRIC-AUDIT.md)
covers all 565 triple maps, seven source modules and nineteen metrics. It adds
count-history, defensive, review and admission handoff findings alongside the
Empty Games findings A1-A5. Correct the final Empty Games error-credit
integration first, then consume shared repaired facts with each metric's own
attribution and completeness requirements. This does not change source
authorization or make the Empty Games inventory the inventory for every metric.

### Starting point and finish line

October 12 population follow-through: completion means **100% of each metric's
applicable population**, not a passing subset. Publication
`20261012T203817Z-dashboard-offense-61dcb86a` now serves **662/662 eligible
Empty Games hitters**, 49,627 eligible player-games and all 2,429 regular-season
games. Fourteen eligible hitters have zero Empty Games and remain included.
The total is 11,757 Empty Games. The live full-season dashboard response reports
complete Empty Games coverage and no population gaps. Its prepared SQL request
took 1,348 ms in the measured call; that is one observation, not a load benchmark.

The dashboard still has only **six populated qualified leaderboards and one
complete population out of nineteen**. The next primary work is offensive
attribution/PA completeness, using the approved K1 and H5 repairs and the now
implemented M1 error-step arithmetic. F9 counted-foul additions and P1 count
ordering proceed through their existing owners. Complete the two review
integrations and defensive coverage independently. Never undo the published
Empty Games result merely because those families remain unfinished.
See the [audit follow-through](serving/RML-CROSS-METRIC-AUDIT.md#implementation-follow-through-october-12).

H5 history alignment is now accepted in decision commit `01afdcdb` and implemented
with passing focused discovery/recovery checks. NiFi can discover separate missing
histories even where an earlier narrow repair completed. The offense build's
admission-cache exception is fixed in `d3f510a9`; its historical 650/662 measurement
was superseded by the complete 662-player publications described above.

The cross-metric follow-through now records the same missing K1 compound
classification in 90 turns across 87 games. NiFi's existing compound owner
handles that whole recorded family with targeted additions and retained inputs;
no full-game replacement is authorized. History metadata discovery proceeds
during serving builds, so the H5 repair queue can advance without another heavy
worker. B1 also reconciles the existing unfinished-turn rule for generic runner
outs; game 822701's retained census now reconciles 72 official PAs. Source checks
and queued repairs remain intermediate work until their player results publish.
The existing ten-minute repair window now uses the newest family publication;
the composed pointer's older offense timestamp no longer permits consecutive
heavy serving builds to bypass that window. The resource limit and schedules
are unchanged.

| Layer | Last observed state | What this establishes |
| --- | --- | --- |
| Promoted RDF | 2,455 active games; the published 2026 regular-season selection contains all 2,429 games | Game presence does not establish complete player classifications |
| NiFi repair failures, October 11 | Shared optional-field and scoring-shape defects fixed; 78 affected additions completed | One old failed receipt has no remaining Empty Games exclusion and does not block serving |
| Dashboard build, October 12 at 10:38 UTC | `20261012T102243Z-dashboard-offense-92574551` published | All four families have independent publications |
| Published dashboard, October 12 at 21:36 UTC | 662/662 Empty Games hitters; 49,627 eligible player-games; 14 zero totals included | Complete Empty Games population is served; eighteen other populations remain incomplete |
| EG5 completion, published | Five repairs added 65 missing scoring triples; 823331, 823664 and 823855 have cleared | 823701 and 824992 retain the reviewed mixed-error boundary; no unapplied approved repair remains in the current work list |
| Repair publication priority | A newly completed Empty Games repair receives one offensive build attempt before normal family rotation | Preserve active builds, bounded retries and independent sibling publication |
| Eligibility repair, addition complete | B1 reconciles neutral defensive prefixes; NiFi added 823565's missing EG4 PA credit | The affected player clears in the corrected reader projection |
| EG2 contact selection repair, published | Four cases select complete runner links after neutral pre-pitch administration or a reconciled pinch-hitter chain | Targeted additions completed; their gains are included in the 628 complete hitters |
| Integration | Seventeen conditional player producers; two unfinished review player integrations | Finishing the repair queue alone cannot finish all nineteen cards |

The finish line is **nineteen working public metrics over the complete applicable
full-season populations**, with automatic top fives, player names, correct
selected-range values and usable full rankings/details. Every applicable
observation must be accounted for. Known zero, inapplicable, no qualifiers and
unknown are different states. A real empty qualifying population needs evidence;
placeholders or smaller passing subsets do not satisfy completion.

Preserve the settled presentation:

- Default to the full regular season; respect an explicitly selected date range.
- Pool accepted observation sums and denominators for period averages/rates.
  Empty Games is a count, with every eligible player's supported total, including
  zero, and no appearance minimum. Do not average game averages.
- All metrics have no leaderboard appearance minimums under the December 5
  decision. Keep observation counts visible and preserve complete selected-range
  evidence, including team changes; a missing metric denominator is not zero.
- Contribution Mix retains its pooled channel calculation. Exact arithmetic is
  rounded only for display where applicable; its logarithmic entropy is approximate.
- Percentile displays are 0-100 and use the complete eligible selected-season
  regular-season reference through the reporting cutoff, not the displayed subset.
- Traditional replay and ball/strike challenges stay separate. Role Realization
  Breadth stays backend-only; the public target is nineteen cards.

### Delivery order

**Empty Games is the first end-to-end milestone.** Finish its eligibility,
classification, prepared SQL and live card/details before making another metric
the primary delivery task. While NiFi executes that work, independent engineering
on the remaining families can proceed. Do not turn a healthy queue into a reason
to stop work or make all nineteen wait for a season-wide audit.

| Milestone | Work | User-visible exit | Dependencies |
| --- | --- | --- | --- |
| 1. Empty Games | M0-M2 and M9 | All eligible players, including zero totals, appear with correct full-season counts and matching details | Its own eligibility/classification evidence; no exact PA total needed just to establish positive eligibility |
| 2. Other progress metrics | M2 and M9 | Offensive Reach, Help Without Advancing and Contribution Mix populated | Complete metric-specific PA/channel inputs and applicable qualification |
| 3. Contribution and damage | M3 and M9 | Plate Appearance Contribution, Runner Out Rate, Runner Loss per PA, Scoring Opportunity Lost and Empty Game Damage populated | Supported boundaries, outcomes and attribution; damage additionally needs Empty Game classification |
| 4. Scoring histories | M4 and M9 | Scoring History Length and Run Contributors populated | Supported personal scoring histories; breadth additionally needs contributors |
| 5. Standalone percentile families | M5, applicable M8 and M9 | Plate Appearance Quality, Situation-Adjusted PAQ and Two-Strike Extension Rank populated | First two need contribution inputs; extension needs count histories and can finish independently |
| 6. Defensive family | M6, remaining M8 and M9 | Defensive Acts, Defenders Involved and PAQ with Tie-Breakers populated | Tie-breakers additionally need contribution and two-strike inputs |
| 7. Review family | M7 and M9 | Replay Overturn Rate and Outcomes Changed by Review populated, with separate mechanisms | Player-linked review/decision populations; independent of contribution and defense |
| 8. Complete dashboard | M9 across all nineteen | Full-season and custom-range cards, rankings and details agree and respond promptly | All seven family milestones delivered |

Milestones 4, the extension part of 5, 6 and 7 have independent engineering
paths. Their placement is delivery priority, not a dependency on unrelated
families. Publish each supported improvement through the existing owner; partial
publication is progress, while the affected milestone remains open. Keep the
existing single heavy-worker lease and memory reserve: this plan does not add
parallel heavy processes or change the ingestion topology.

### Empty Games: complete population execution plan

**October 12 decision checkpoint:** the latest measured population is 631/662
complete hitters (95.3%), with 32 held player-games across 30 games. Published
EG5 engineering fixes completed all five selected additive repairs and cleared
three player-game exclusions. All 30 remaining games are covered by the
[EG6 review](archive/design-records/mlb-game-empty-game-final-boundaries/README.md), covering
shared attribution, generic selection and called-game census boundaries.
EG6A/B/C were accepted together in decision commit `cb62852c` on October 12.
All three slices are implemented: error-step and substituted-batter attribution,
the generic source selections, and the Empty Games-only called-final census.
NiFi must now apply matching EG1 additions, refresh affected source proofs,
and publish the offensive player results. Counts above are the measured baseline,
not a projected gain. The milestone stays open until the UI reports zero incomplete.

Unchanged ordinary-game query answers retain their original query provenance.
Changed RDF, substituted batters, interference awards and compound sacrifice
classifications receive the updated query. This avoids re-querying the season
merely to apply the approved binary reader changes.

Deliver one complete metric before switching the primary task. Empty Games
requires supported offensive eligibility and whether the player made any
accepted positive batting or independent-running contribution during that game.
Its public value is the number of eligible games classified as empty, including
a displayed total of zero. There is no PA minimum or rate denominator.

Use the existing source/admission owners, prepared player tables, dashboard
builder and UI. No new pipeline, database, aggregate validation gate or corpus
RDF rebuild is part of this plan. F9, defensive completeness, damage weights,
percentile references and review-card implementation are not prerequisites.
Fix a shared component only when an actual Empty Game exclusion depends on it.

**October 9 execution correction:** use the entire published remainder as the
work population and a shared defect/selector as the unit of implementation.
Fix and exercise each generic rule once, then let NiFi find every matching
authorized occurrence. Individual games are witnesses and execution batches,
not separate design tasks. Do not close a category from one successful example.
The existing dashboard owner emits the grouped remainder after publication;
the existing source owner caches a grouped work list for each publication and
implementation. This adds no validation gate or new pipeline topology.

The historical October 9, 19:17 UTC offense publication had 520 complete eligible players and 142 incomplete
players, spanning 153 player-games in 139 games. The entire approved existing-
pattern repair scope has been examined: 316 candidate games no longer contain
their original exclusions; 139 still do, and none currently has an unapplied
approved selector. This does not authorize rerunning those 139 games or treating
them as complete. Fix retained-reader dependencies independently; the prepared
EG2-EG5 source/meaning decisions were explicitly accepted on October 9;
implementation is now authorized through the existing owners.

**Approved implementation sequence (October 9):** EG2 selections, EG3 binary
running entry, EG4 official PA decisions and EG5 secondary-error/RBI decisions
are implemented across their source, graph and prepared-reader owners. Focused
regressions pass. NiFi now applies matching additive repairs, checks the affected
facts, refreshes graph answers and publishes the prepared family snapshots.
Read the next publication's grouped remainder; fix any recorded execution defect
through that same bounded owner. Do not call code publication metric completion.

| Order | Work and existing owner | Exit evidence |
| --- | --- | --- |
| EG-A. Publish the work already completed | Let the running Dashboard SQL build finish without restarting it. Read its full-season Empty Games result and compare excluded player/game identities with the October 6 baseline. Use current NiFi receipts to distinguish an unfixed case from a fix absent from the captured build. | New published build ID; displayed/excluded players; unresolved eligibility/classification counts and affected games. The old 879-row list is replaced by the new exact remainder. |
| EG-B. Finish eligibility | Admission evidence and `player_ranges.py:qualification/project`: consume current individual PA checks; repair stale handoffs and substitution/compound-result joins by shared cause. A verified eligible PA establishes positive eligibility without an exact PA total. A verified zero-PA game is ineligible. Unknown credit remains distinct from both. | Zero `OFFENSIVE_ELIGIBILITY` rows in the selected season. Each player's expected game membership agrees with independently established eligibility, including low-appearance players and team changes. |
| EG-C. Finish classification | Follow each remaining exclusion through existing RDF, attribution/movement SPARQL, retained SQL bindings and `player_ranges.py:project`. Correct missing joins or overbroad dependencies before selecting any source repair. One supported positive proves non-empty; proving empty requires the complete applicable batting and running inventory. Review `progress_census`, `empty_population` and resolution checks where an unrelated play still blocks a player. | Every eligible player-game is explicitly empty or non-empty; zero `COMPLETE_EMPTY_GAME_CLASSIFICATION` rows. Unresolved running in another batter's PA cannot be silently omitted, and an unrelated player's gap cannot erase a supported positive. |
| EG-D. Close actual missing-fact cases | NiFi's existing EG1 owner applies accepted BK1/W4/D2/W5 selections, skips cases resolved by the reader, retries repaired execution failures and adds only authorized missing facts/dependencies. Use the cases below, then group the exact remainder by cause. Preserve successful proofs and unrelated RDF. | Each affected case either disappears from the published exclusion set or has one precise remaining semantic/source issue. A successful or `already-present` worker receipt alone does not close it. |
| EG-E. Publish the corrected counts incrementally | The admission owner completes each repaired game's existing checks; Dashboard SQL refreshes its affected inputs/player products and dependent prepared ranges. Reuse compatible products. Where a shared calculation fingerprint or stage makes Empty Games wait for unrelated metric work, isolate that dependency within the existing builder. | Published SQL accounts for every expected eligible player-game exactly once; period counts are sums of those classifications. New receipts actually appear in the published snapshot. |
| EG-F. Deliver and verify the card and ranking | The live API and UI automatically load the full regular season, show named top-five results and open every eligible player's ranking/details. Exercise a short range, a custom cross-month range and an empty range using existing focused coverage. | Card, expanded ranking and details use the same build/range and agree with SQL. Zero totals and low-appearance players remain present, with no batting minimum applied. |

EG-B through EG-D are related work queues, not three season-wide passes. Finish
each shared cause across all affected cases, hand those games to the existing
owner, and continue independent causes while NiFi runs. EG-E is repeated after
productive batches; it is not held until the whole repair-status report clears.
The shared heavy-worker lease and memory reserve stay in place. Inspect NiFi
at a publication or recorded failure, not by continuously polling healthy work.

The latest measured publication and subsequent fixes are recorded in
[metric readiness](serving/METRIC-READINESS.md).
NiFi refreshes these reader corrections from retained bindings without source
work or unrelated metric recalculation. Keep a running snapshot intact and
collect later changes in its next incremental publication; a code commit is
not delivered coverage.

Current remainder, grouped by cause:

| Case | Current diagnosis | Next action and closure condition |
| --- | --- | --- |
| SQL attribution and proof compatibility | Published fixes preserve admitted PA scopes, known positives across complete safe paths, and accepted exclusions in interference and substituted turns | NiFi refreshes affected retained products; verify the exact remaining player-games in published SQL. Do not repeat their source work. |
| Defensive indifference | 82 unresolved selected PAs contained these advances; [D2](archive/design-records/mlb-game-defensive-indifference-running/README.md) is accepted and implemented | NiFi applies targeted type additions and refreshes derived products. Verify the resulting player coverage; this diagnostic PA count is not a promised player gain. |
| Walks after reconciled reviews | [W5](archive/design-records/mlb-game-walk-after-reconciled-review/README.md) is accepted and implemented; 822714 received ten missing triples without removals | NiFi reopens matching still-excluded cases, completes admission and refreshes SQL. Confirm those players in the next publication. |
| Eight eligibility records | 822729/609280 has an unselected reviewed compound result; seven other identities involve substituted batting participation | EG2c and EG4 implemented; NiFi applies official-credit and compound additions. Preserve actual participation; do not assign earlier acts to the replacement. Identities are in metric readiness. |
| Three `forced_balk` PAs | BK1 explicitly excludes this source code | EG2e now selects only explicit disengagement violations using the existing balk pattern; targeted execution/publication is pending. |
| Uncaught third strikes with WP/PB entry | Structured attribution exists, but first-base entry credit remains distinct from the occupied-base running weights | EG3 accepted October 9 for binary running credit only, without a batting benefit or scalar weight. |
| 822688, PA 67 | The sacrifice fly has a runner-level RBI credit for Conine; other error advances have no RBI credit | EG5b implements a distinct scoring decision and binary credit under the existing result exclusions; the reader uses promoted graph decisions. |
| Remaining error/contact/award paths | Source witnesses distinguish pickoff/throwing errors, interrupted contact plays and reviewed HBP awards | EG2a/d and EG5 generic selectors and judgments are implemented. Existing accepted repairs remain with NiFi; avoid blanket reruns of successful EG1 cases. |

If an exact remaining case needs new semantics or falls outside named source
approval, prepare that concrete decision while continuing independent work.
Do not reopen settled classifications, attribution policy or ordinary
SHACL bookkeeping. Research source/rule uncertainty before asking the user.

**Empty Games is done only when:**

- All 2,429 expected 2026 regular-season games are accounted for at the current
  reporting cutoff, with complete schedule and roster coverage.
- The published result has zero unresolved eligibility rows, zero unresolved
  applicable classification rows and zero excluded players due to incomplete
  records. Its player population is marked complete.
- The ranking's player identities exactly match the established eligible
  population. Do not hardcode 281, 814, or any desired player total as the target;
  verified participation determines it. Players with no eligible games stay
  ineligible; eligible players with zero Empty Games remain visible.
- The full-season card and expanded ranking agree with the same SQL publication,
  including selected-range counts, zero values, ties and player names.
- Existing API/UI checks confirm automatic loading and range changes. Record
  first-load/warm timing against the existing five-/two-second targets; fix
  measured request overhead without delaying a correct coverage publication.

Record these outcomes in the existing [readiness document](serving/METRIC-READINESS.md).
The complete population was published at 21:36 UTC October 12 and verified
through the live dashboard response. Continue the remaining metric milestones;
do not reopen this population repair because a sibling metric is incomplete.

The four counted-foul exceptions (823013, 823804, 824118 and 824744) have a prepared
[F9 repair](archive/design-records/mlb-game-counted-foul-edge-completion/README.md) accepted and implemented on October 12. NiFi owns their targeted additions. They belong to the later count-history milestone; neither that review
nor the unfinished review metrics should hold this Empty Games plan open.

Already completed source work stays completed: the 849823/849825 replays,
823631's foul addition, W4's five-triple automatic-ball walk addition for 822834,
the selected history repairs, and the retired-input lifecycle correction. Inspect
their current handoffs if a consumer fails; do not rerun them merely because an
older roadmap said promotion was pending. Required source SHACL, the optional
processor deferral and all 05:00 acquisition schedules remain unchanged.

### M0. Find and repair the first failing component in each family

Trace the actual path from promoted RDF through SPARQL, bindings, calculation,
SQL, API and card. Review the path for each family as it is delivered; this is
part of the repair, not a new global validation gate. Existing queries may need
rewriting. Neither matching old SQL nor a generated kernel proves correctness.

| Component | Work to resolve in its existing owner |
| --- | --- |
| `sparql/metrics/suite-evidence.rq`; movement, attribution, location and pitch-count evidence queries | Correct source/graph scope, identities, optional joins, applicability and observation cardinality; no fixed IRI or game exceptions |
| `serving/metric_suite.py:evidence_query` and `normalize_bindings` | Confirm the executed query projects the needed fields, preserves unbound values and uses current promoted/indexed products |
| `scripts/generate_metric_suite.py`, generated metric kernels and runtime reducers | Match accepted equations, attribution, denominators, ties and exact arithmetic; repair the generator for generated-query changes |
| Existing admission handoff and build diagnostics | Separate an actual absent fact, obsolete proof, consumer defect and unpublished product; retain exact affected game/player/PA/run/decision identities |

Use recorded terminal evidence first. For an actual analytical defect, use a
small concrete promoted/retained example to follow referents -> bindings ->
inputs -> score. Fix joins that multiply or omit observations. Missing chronology
must not discard an accepted unordered count. Do not implement parallel semantic
validation in Python or infer completeness from the subset a query returned.

### M1-M6. Complete the existing player families

| Work | Existing component owners | Required repair and completion evidence |
| --- | --- | --- |
| M1. Eligibility and denominators | MLB admission evidence; `serving/player_ranges.py:qualification`; dashboard proof handoff | Read current individual/whole-game PA evidence. Preserve accepted substitutions and interrupted-turn decisions. Establish positive game eligibility separately from exact PA counts; exact counts remain required for affected rate denominators. Every applicable player-game has a supported disposition. |
| M2. Progress and channels | Attribution/movement SPARQL; `batting_progress_evidence`, `contact_progress_path`, `binary_help_inputs`; player projection | Resolve Empty Game classification and complete progress/channel inventories. A supported positive proves a game was not empty; absence of a positive requires the complete applicable inventory. Keep accepted error/FC exclusions, independent runner credit and one contribution per play/channel. Unknown progress is localized to affected players without shrinking their selected-range denominators. |
| M3. Contribution, outs and damage | Boundary/resolution owner; `runner_boundary_states`, `contribution_game_inputs`, `contribution_players` | Consume supported immediate origins, actual end states, operative outs and attribution. Use accepted overlap, placement/replacement, actual-end-state erosion and stranded-runner decisions. Include independent negative running once in Empty Game Damage. Do not infer a hit-and-run from a strikeout/caught-stealing pair alone. |
| M4. Scoring histories | Run SPARQL; personal-history reducers and player products | Account for every counted run and its personal history. Depth counts state-changing episodes; breadth counts distinct supported contributors including the scoring runner. An unknown contributor must not invalidate a known history length. |
| M5. Two-strike histories | Pitch/count SPARQL, count admission and recovery reducer | Consume current foul, review, substitution and automatic-count evidence. Separate non-applicable PAs from missing applicable histories. Count nonterminal extensions after the first two-strike state; do not invent timestamp order or require a physical pitch for an accepted adjudicated count change. |
| M6. Defense | Defensive admission, act/agent queries and player projection | Reconcile current D1/Q6 results with applicable full-population evidence. Count distinct field/throw/catch/tag acts and actual agents, once each at their accepted identity. Overlap is allowed; a catch also typed as fielding counts once. Defensive Acts does not require an ordered chain. Complete both defensive cards and the applicable PAQ tie-breaker input. |

For each family, diagnose source-proof compatibility before treating a withheld
whole-game status as missing RDF. Use supported scoped observations under their
accepted requirements. Correct SPARQL/SQL over existing facts first; genuinely
missing facts use only the already authorized additive scope that covers them.
A local successful addition does not certify an unrelated whole-game population.

### M7. Finish both review integrations

`player_ranges.py` and `player_range_query.py` still have a
`REVIEW_PLAYER_POPULATION` unavailable path. Existing `review_player_evidence`
and `summarize_review_players` reducers are not an end-to-end player product.

- Extract the reviewed decision/subject, affected player, mechanism, completion,
  initial and operative outcome from accepted RDF, including supported nonpitch
  subjects. The affected player is not automatically the challenger/final batter.
- Prepare Replay Overturn Rate from resolved reviews affecting that player.
  Prepare Outcomes Changed by Review from **all eligible decisions**, including
  never-reviewed ones, with supported decision-time eligibility and actual outcome
  dependence. The denominators are different; review occurrence is not reversal.
- Trace missing eligibility/availability fields through retained evidence before
  calling them source gaps. Research factual gaps using primary documentation;
  record any genuinely new semantic assumption for the user's decision.
- Persist player/game/mechanism numerators, denominators, applicability and
  unresolved counts. Wire both prepared readers, qualification, labels, card and
  detail routes. Keep traditional replay and ball/strike challenges separate.
- Replace the unavailable branches only once their producers supply supported
  results. Empty populations stay explicitly inapplicable/no qualifiers as
  justified; they must not be filled with invented zero rates.

### M8. Prepare all four season reference populations

| Metric | Required inputs | Delivery requirement |
| --- | --- | --- |
| Plate Appearance Quality | M1, M3 | Complete eligible season PA contributions and exact percentile ranks |
| Situation-Adjusted PAQ | M1, M3 and immediate base/out cohorts | Complete matching cohorts, accepted small-cohort behavior and exact ranks |
| Two-Strike Extension Rank | M1, M5 | Complete eligible two-strike population and extension ranks |
| PAQ with Tie-Breakers | M1, M3, M5, M6 | Complete separately applicable population; lexicographic contribution, recovery, then distinct defensive acts |

Owners: `serving/reference_products.py`, reference rank materialization and
Dashboard SQL. Prepare each reference as soon as its own inputs are complete.
Keep missing evidence, missing prepared products and a wrong cutoff/key distinct.
Use complete individual PA admissions where the existing contract supports them;
do not shrink the reference to passing games or the five displayed leaders.
NiFi stores ranks and player aggregation components for the season/cutoff.
Date-filter changes must not launch new season calculations.

### M9. Publish each family through SQL, API and the UI

M9 is part of every milestone, not work deferred until the last metric is coded.

| Layer / owner | Required result |
| --- | --- |
| `metric_blocks.py`, `player_ranges.py`, `reference_products.py` | Correct prepared game/player products, sums, observation counts, applicability, localized exclusions, and reference results |
| `scripts/pipeline/materialize-dashboard.py` and serving release owner | Incremental family/partition refresh; compatible immutable publication; failed candidates preserve the last usable pointer |
| `dashboard_display_label`, prepared ranges | Stored player names and correct full-season response; invalidate affected range caches when dependent inputs/calculations/references change |
| `player_range_query.py`, metric query builder and `web/server.mjs` | Overview and detail consume one compatible published snapshot; inclusive selected dates and exact aggregates agree; custom ranges use indexed filtering/lightweight pooling |
| `web/metrics.js` and presentation contracts | Automatic full-season load, nineteen cards, named top fives, full rankings on click, visible selected dates, values/units and understandable loading/error states |

Scope refreshes to their cause: extraction changes refresh affected bindings and
products; calculation changes reuse compatible retained bindings; proof/additive
RDF changes refresh their dependent products; label/UI changes preserve scoring.
A season-wide refresh of derived SQL does not authorize rebuilding season RDF.
No dashboard request may call SPARQL, reacquire source, reconstruct histories or
recalculate the season. Use existing tables/products rather than a second
serving implementation. Persist review mechanism data in the owning products.

The UI must refresh every card for the chosen range and prevent an old response
from overwriting a newer selection. Show the actual smaller population when
fewer than five have supported scores. Card selection opens all supported players with matching
values, ties, dates, observation-count/denominator explanation and existing download/detail
behavior. Counts retain zero totals; every metric has no appearance minimum. Keep role machinery
and repair implementation details out of the normal baseball-facing flow.

Use existing focused checks for the component changed and NiFi's existing stages.
At family publication, follow a corrected observation into published SQL and the
live response/detail; inspect browser behavior when its implementation changes.
At final delivery, exercise full season, a month/week, a custom cross-month range
and an empty range with existing browser/API smoke coverage. Include tied ranks,
team changes and zero versus unknown where relevant. No new aggregate gate or
GitHub validation pipeline is part of this roadmap.

Measure real first-load and warm responses. Retain the engineering targets of
at most five seconds first load and two seconds warm on this host; profile and
fix the measured bottleneck instead of raising a timeout. Record actual timings,
not just prepared-query timing. Correct partial publication must not wait for
unrelated performance optimization.

### Nineteen-card accountability

This is the complete requirements inventory requested on December 4, including
implemented and populated metrics. It replaces the earlier undated status
table; earlier dated completion records remain historical evidence.
It records dependencies and delivery work, not a new semantic policy or gate.
All nineteen definitions are accepted. All rows include M0 query/consumer
diagnosis and M9 SQL/API/UI delivery. Names come from
[metric presentation](web/metric-presentation.json); calculation contracts come
from the [metric catalog](sparql/metrics/metric-catalog.json),
[batch policy](sparql/metrics/batch-release-policy.json), and their executing
[reducers](serving/metric_suite.py) and [player projections](serving/player_ranges.py).

#### Shared requirements, including what already exists

| Requirement | What must exist | Existing implementation/evidence | Remaining delivery obligation |
| --- | --- | --- | --- |
| Selected population and identities (M1) | Complete regular-season schedule; game dates; player/team identities and names; team exposure for the entire selected range; trades and substitutions | Schedule/participation owners and prepared labels exist. The December 4 snapshot verifies 2,429/2,429 selected games. | Preserve full denominators and names through each family; schedule completeness does not establish every player's exact PA or metric observation count. |
| PA eligibility and ownership (M1) | Official PA recipient/count; actual batter/runner participants separately; interrupted-turn and adjudicated-count facts; applicable versus inapplicable observations | B1, EG4/EG4N and Q4L patterns and consumers exist. | Consume current admitted facts at their supported scope; propagate exact PA and batting-game counts. Never substitute final batter for official credit. |
| Offensive attribution (M2) | Contact/award-to-movement links; batting versus independent running; error/FC exclusions; terminal-out treatment; complete positive channels and exact identities | Existing A2/A3, EG, D3 and related accepted patterns/reducers; four populated offensive/history cards plus Empty Games | Complete remaining applicable attribution and reader coverage. Binary positivity can be known when distance is unknown. D3 concerns defensive-indifference running, not fielding completeness. |
| Runner states and numeric contributions (M3) | Original path start; immediate preconsequence bases/outs; supported continuous movements; final safe/scored/out/stranded state; attributed distinct outs; actual-end-state erosion | C1/C2 history/boundary contracts, contribution math and approved H6-H10 repairs exist. | Finish affected observations and consume valid scoped evidence. Preserve unmeasured intervals; do not fabricate clocks, strategy or hit/error distances. |
| Counted-run histories (M4) | Every counted Run, complete personal history, exact state-changing members and their contributors where required | Counted-run/history owners; both run-construction player producers are populated. | Account for every applicable run. A missing contributor must not suppress a supported history length. |
| Pitch/count histories (M5) | Delivered pitches; adjudicated count changes; operative foul/review/substitution effects; first two-strike state; nonterminal extensions and terminal event | Existing count/foul/award mappings, admission and recovery reducer | Complete applicable count histories and their consumer. Automatic awards are count changes, not delivered pitches. |
| Defensive observations (M6) | Complete applicable batted-play inventory; distinct field/throw/catch/tag acts, actual agents, realized roles and play membership | D1/Q6 patterns, defensive owner and numerical reducers exist. | Reconcile source, admitted population and consumer failures. Missing published values do not prove missing provider facts. Distinct counts need no strict act ordering. |
| Review observations (M7) | Resolved reviews for overturns, legally eligible decisions for dependence, affected player, mechanism, original and operative result, decision-time availability and outcome dependence | RV2 implements a conditional prepared player/game producer for the ABS side of Review Overturns. | Verify canonical pitch and batter correspondence and publish supported ABS results. Complete the traditional review population and the separate eligible-decision population for dependence. |
| Four reference populations (M8) | Complete accepted season/cutoff observations for PAQ, situational PAQ, two-strike rank and PAQ tie-breakers; exact ties and applicability | Reference-product code exists. | Populate each reference from its own complete inputs before display filtering. Do not rank only passing PAs/games or the displayed leaders. |
| Prepared results and publication (M9) | Player/game sums, numerators, denominators, channel counts, applicability, qualification counts and localized exclusions; compatible immutable family publications | Incremental SQL builds, range readers and family publication are implemented. | Finish missing review integration; fix qualification propagation/isolation; refresh only affected derived products. Combined family has a recorded boundary-admission failure, not a demonstrated need to remap RDF. |
| Presentation (M9) | Automatic full-season top five; selected-range averages/rates, Empty Games count, pooled Contribution Mix; all supported names on expansion; descending values/ties, units and observation counts | Nineteen cards, automatic range loading and full ranking/detail routes exist. | Populate every applicable player without appearance minimums; preserve supported zero values and distinguish unknown and inapplicable. No live SPARQL, source recovery or season scoring on UI requests. |

#### All nineteen public metrics

D4, accepted December 5, replaces the two strict public defensive cards with
separate recorded-observation products. Their populations were not measured in
the December 4 baseline below. The strict products remain queryable and retain
their outstanding completeness requirements, including PAQ-2.1's dependency.

Live snapshot: **December 4, 2026, 08:13 Eastern (13:13 UTC)**, selected regular
season March 25-September 27, 2,429 games. **Five populated leaderboards; zero
complete applicable-player populations.** This snapshot supersedes older
population counts, including the earlier complete Empty Games publication.

The counts column is **scored / listed / incomplete excluded players**. Scored
means a numeric selected-range result, not a zero-observation roster entry.
Listed means qualified and exposed by the leaderboard; Empty Games has no
minimum. A dash means the API does not enumerate the incomplete population for
that unavailable product. Excluded counts can include unresolved applicability;
they must not be read as established counts of otherwise eligible players.

| Public metric / stable ID | Required calculation and denominator | Required facts beyond the shared population | Scored / listed / excluded | Remaining work in the existing owners |
| --- | --- | --- | --- | --- |
| Plate Appearance Contribution / `tfs` | Mean attributed progress minus direct destruction minus erosion per PA | Affected runner census; path origins; credited distances; terminal states; operative outs and attribution | 49 / 0 / 613 | M1/M3: complete numeric contributions, boundaries and credit. The 49 scored players are below the existing minimum. |
| Plate Appearance Quality / `paq-2` | Mean individual TFS percentile, 0-100 | Complete eligible regular-season TFS reference through cutoff; exact ties; PA-to-reference join | 0 / 0 / - | M1/M3/M8: finish contributions and prepare full reference/ranks. Display dates do not shrink the reference. |
| Situation-Adjusted PAQ / `paq-a` | Mean TFS percentile within the matching base/out situation | TFS reference plus occupied bases/outs immediately before the consequence, after intervening events | 0 / 0 / - | M1/M3/M8: finish immediate situation cohorts and ranks; fewer than two reference observations cannot yield a percentile. |
| Offensive Reach / `offensive-reach` | Mean distinct positively helped runner histories per PA | Positive batting attribution; exact distinct histories, including batter's own; actual and credited batter identities | 389 / 150 / 273 | M1/M2: finish affected PA/attribution/history coverage. H10B binary credit does not require invented numeric hit/error allocation. |
| Help Without Advancing / `hidden-help-rate` | PAs helping another runner divided by PAs with zero batter progress | Known absence of batter progress; positive batter-attributed teammate progress; exact applicable PA census | 439 / 186 / 220 | M1/M2: complete binary decisions and denominator; independent running does not become batting help. |
| Runner Out Rate / `rally-kill-rate` | PAs directly putting an existing runner out divided by PAs starting with runners aboard | PA-start runner presence; final distinct outs; batter attribution; batter/existing-runner distinction | 48 / 0 / 611 | M1/M3: complete out and denominator coverage. Count each PA once; unrelated unknown positive distance need not block a known out decision. |
| Runner Loss per PA / `rally-kill-severity` | Weighted existing-runner destruction divided by all runner-aboard PAs, including zero-loss PAs | Runner Out Rate facts plus lost trajectory's original start and accepted weight | 48 / 0 / 611 | M1/M3: complete origin/path joins and destruction; do not average only damaging plays. |
| Scoring Opportunity Lost / `opportunity-erosion` | Mean attributed erosion per eligible PA | Actual terminal runner states; outs before consequence; attributed outs; stranded survivors at inning end | 72 / 0 / 590 | M1/M3: complete boundary/state coverage. Scored or directly out runners have no survivor erosion. |
| Empty Games / `empty-game-rate` | Count games with an official PA and no qualifying positive offense | Official eligibility plus binary batting/running classification; complete potentially positive inventory when no positive is known | 661 / 661 / 1 | M1/M2: resolve the one current incomplete classification. Preserve zero counts and no appearance minimum; known positive settles non-emptiness. |
| Empty Game Damage / `empty-game-damage` | Mean negative PA/independent-running damage per Empty Game | Complete empty classification; negative contribution components; shared-out/teammate erosion allocation without duplication | 143 / 0 / 505 | M1/M2/M3 plus M9: finish numeric coverage and isolate two rows with unknown participation instead of suppressing the board. Eleven known scored rows already meet the unchanged minimum. |
| Contribution Mix / `contribution-path-diversity` | Normalized entropy of pooled positive channel counts | Batter-to-self, batter-to-other and independent-runner-to-self, once per play/channel; running participation census | 69 / 0 / 780 | M2: complete channels and independent episodes. Pool counts across the range; do not average daily entropy. |
| Two-Strike Extension Rank / `recovery-quality` | Mean percentile of nonterminal delivered pitches after the first two-strike state | Complete ordered operative counts; delivered pitch identities; terminal event; two-strike applicability; full season reference | 0 / 0 / - | M1/M5/M8: complete histories and reference. Terminal pitch and automatic count awards do not inflate extension. |
| Recorded Defensive Acts / `recorded-defensive-acts` | Mean distinct recorded-act count per verified recorded play in which the player acted | Complete selected-act census; supported field/throw/catch/tag identities, actual agents, roles and membership; contact coverage | Not measured in baseline | M6/D4: publish the new recorded population and player means. Unrecorded physical acts remain unknown; missing recorded facts still withhold affected records. |
| Recorded Defenders Involved / `recorded-defender-breadth` | Mean distinct recorded-agent count over those recorded participating plays | Same recorded inventory, counting agents rather than acts | Not measured in baseline | M6/D4: publish supported recorded-agent means with observation counts and contact coverage. No sample is not zero. |
| Scoring History Length / `run-construction-depth` | Mean state-changing episodes per run scored by the player | Counted-run census; complete personal history and exact episode membership including scoring | 564 / 244 / 114 | M4: complete remaining scoring histories. Held-base episodes add zero; unknown contributor need not block depth. |
| Run Contributors / `run-construction-breadth` | Mean distinct offensive contributors per run scored by the player | Complete scoring histories plus supported attribution of each advancing episode to actual contributors | 202 / 21 / 476 | M2/M4: complete contact/award/independent-running attribution. Include scorer's own contribution; repeated person counts once. |
| Replay Overturn Rate / `adjudication-volatility` | Reversed divided by explicitly resolved reviews affecting the player | Complete resolved-review census; actual affected player; mechanism; original/operative decision and disposition | 0 / 0 / - | M7/M9: connect existing reducers to prepared SQL/player readers and complete census. Keep mechanisms separate. |
| Outcomes Changed by Review / `review-dependence-rate` | Review-dependent outcomes divided by all legally review-eligible decisions | Never-reviewed decisions too; affected player; legal availability at initiation; mechanism and actual final-outcome dependence | 0 / 0 / - | M7/M9: complete denominator and missing prepared integration. A review happening does not establish dependence. |
| PAQ with Tie-Breakers / `paq-2.1` | Mean lexicographic PA percentile: contribution, then extension, then defensive act count | Same-PA TFS/recovery/defense; known two-strike and defensive applicability; separate complete season reference | 0 / 0 / - | M1/M3/M5/M6/M8/M9: finish inputs/reference and combined publication. Unknown applicability is not inapplicability; this cannot block ordinary PAQ. |

The concrete serving defects are independent of any remaining RDF gaps:

- Both review IDs are absent from the prepared-player producer set;
  `player_ranges.query` returns `REVIEW_PLAYER_POPULATION`. Existing review
  reducers need build-time projection and range-reader integration.
- Empty Game Damage's two rows with unknown PA/batting-game participation make
  the query builder reject the whole leaderboard. Preserve their exclusion and
  expose supported qualified rows. This requires no changed qualification rule.
- The combined family's latest recorded failure is "PA boundary admission
  changed" (December 3, 16:57 UTC). Its older publication is retained pending
  retry. Diagnose the owning handoff; do not equate this failure with absent RDF.

Source requirements remain shared work, not nineteen individual repair queues.
Accepted A2/A3/D3 and H6-H10 scopes cover targeted cases; a candidate inventory
is not a census of facts still absent. In particular, binary H10B credit does
not resolve numeric hit/error distance. Unsupported strategy cannot be inferred
from simultaneous strikeout/caught-stealing observations. Current owner evidence
must distinguish absent facts, stale proof, consumer omission and an unpublished
derived product before selecting the repair layer.

#### Player inclusion and arithmetic that must be preserved

All metrics have **no leaderboard appearance minimum** under the
[December 5 decision](archive/design-records/all-player-leaderboards-2026-12-05/README.md).
This includes rates, averages, counts, recorded and retained strict defensive
products, review mechanisms, running components and legacy displays. A supported
one-observation score is listed with its count. The
[ranking configuration](web/leaderboard-qualification.json) and
[query builder](web/query-builder/metric-suite-query-builder.js) implement the
rule; they must not replace missing denominators or inapplicable values with zero.

Keep exact fractions until display and equal-score percentile ties equal. Pool
numerators/denominators or sums/counts over the selected range; never average
daily rates or rounded averages. Contribution Mix is the accepted exception:
compute entropy from pooled channel counts, using approximate logarithms.
Percentile references remain season/cutoff populations independent of display
dates. A complete product with no applicable scored observations is a valid empty
leaderboard; an unknown applicable observation is not a zero or a reason to
silently discard a game.

#### Other existing calculations and products

These are included so the inventory does not omit existing work. They are not
additional members of the nineteen-card completion target, and this catalog
does not authorize new cards, definitions or source acquisition.

| Existing product | Everything it needs | Current boundary / remaining obligation |
| --- | --- | --- |
| Strict Defensive Acts (`resolution-depth`) and Defenders Involved (`defender-breadth`) | Complete actual play/act/agent population under the original definitions | Preserved outside the public nineteen after D4. December 4 baseline: 0 scored/listed, 1,486 excluded for each. D4 does not complete these populations or change PAQ-2.1. |
| Roles Played (`role-realization-breadth`) | Distinct Batter, Baserunner, Pitcher and Fielder roles actually realized in each player-game; act-to-role-to-bearer evidence | Twentieth catalog calculation, intentionally backend-only. Do not count roster assignments or generic parent roles or add a user-facing role card. |
| Independent advancement, damage and net contribution | Complete distinct running episodes, participants, original/terminal states, attribution and shared-out ownership; gain weights first-to-second 1/3, second-to-third 1/2, third-to-home 1; damage is destruction plus teammate erosion; net is gain minus damage | Calculations support existing metrics; no separate public-card/prepared-player integration. Terminal-out paths retain no positive advance. Zero-PA runners remain eligible without an appearance minimum. |
| PAQ/Reach distribution summaries | Complete underlying PA scores/history counts, exact aggregates, median, quartiles and distribution or multi-history rate | Reuse the same observations. Do not average rounded daily summaries or introduce another source requirement. |
| Legacy PAQ-1 and Good At Bat | Official result, explicit PA/batter, pitch/swing/contact/foul counts and situational runner evidence; preserve the legacy versioned formula and threshold | Existing Explorer product; not PAQ-2. Its historical assumptions are not replacement definitions for the nineteen metrics. |
| Legacy Empty Game Explorer and damage analyses | Eligible player-games, accepted legacy classifications, team/pitcher grouping, ordered games for streaks and versioned damage inputs | Existing counts/ratios/streak views; legacy damage/start-state behavior is separate from settled Empty Game Damage. Do not silently relabel or merge them. |
| Jimmy reference scorecard | Published sheet cells/provenance, BAT/MOV/RUN and AV; reproduce `100 * sum(BAT + MOV + RUN) / sum(AV)` with `AV = 6 + 4*n1 + 3*n2 + 2*n3` and source allocation | Reference tool exists for 10 players/35 AV entries. Preserve attribution and faithful example output; this is not season population. |
| Automated Jimmy season collection | Faithful rules for FC/errors, MOV versus RUN, AV state/timing, later running/substitutions/zero-PA runners and auxiliary 7+/quality-out/two-strike-foul measures | Rules remain incompletely established in accessible material. Keep original metrics independent; do not substitute TFS, fixed 17-times-PA or another site's conventions. See [Jimmy scorecard](serving/JIMMY-SCORECARD.md). |

The [legacy advanced catalog](sparql/advanced/advanced-query-catalog.json) also
contains the following query products. Their query implementations exist; this
inventory does not claim fresh full-season population or SQL admission for them.
Use their declared grains and supported observation coverage when maintaining
their existing routes.

| Legacy query product | Required inputs / particular condition |
| --- | --- |
| PAQ-1 / plate-appearance fingerprint | Versioned outcome, grind and situation inputs described above; components remain visible |
| Grinder Index | Explicit PA pitch, swing, contact and foul counts |
| Swing-to-result funnel | Correctly joined pitch, swing, contact, terminal contact, hit and out populations |
| Whiff/take profiles | Complete pitch-to-swing/contact coverage; absence in a partial graph cannot establish a take or whiff |
| Batter-pitcher matchups | Actual batter/pitcher identities on the relevant acts and PA outcomes; substitution boundaries |
| Productive non-hit PAs | Non-hit result plus supported other-runner safe advance/run association; do not claim official RBI or settled batting causation from association |
| Contact conversion | Terminal contact chain and explicit institutional result, without multiplied joins |
| Half-inning rally anatomy | Complete declared batting/runner-event population and half-inning membership |
| Game action density | Explicit event counts and valid game interval/duration; invalid clocks cannot become numeric rates |
| Scorer classification profiles | Actual official-scorer judgments, agents and judged processes |
| Umpire call profiles | Actual umpire pitch decisions; separate original calls and operative review outcomes |
| Review outcome profiles | Initial decision, optional challenge, review, operative decision and final result; unsupported families remain unclassified |
| Hit diversity | Four explicit hit-result classes and player identity over the selected scope |
| Base destination profiles | Supported base-touching participants, safe/scored destinations and successors |
| Steal-attempt efficiency | Complete declared attempt census and explicit outcomes; unresolved attempts stay exposed, not failures |
| Unproductive-contact games | Eligible contact-game inventory and complete reviewed positive-contribution coverage before asserting absence |
| Event-chain integrity | Event/result/adjudication links and generic-only terminal gaps; diagnostic findings, not a player metric |

Older blocked ideas in that catalog (win probability/leverage, numeric pitch or
spray location, broader official run accounting and exploratory exact-count
analytics) are not promised existing dashboard metrics. Their old gap labels
must be reconciled with current accepted patterns before any future extension;
this inventory creates no work to implement those ideas.

### Progress, estimates and continuation

Update the existing readiness record after a publication with the build/code
identity, populated/complete card totals, complete and qualified player counts,
remaining applicable exclusions and their owners, and live range/detail results.
Use those outcomes to close the relevant active-checklist boxes; keep dated
inventory snapshots identified as historical measurements. Submitted jobs,
passed unit tests, repair counts and nonzero leaderboards are intermediate
evidence only.

The earlier 18-30 hour estimate concerned queued repair processing, not full UI
delivery. Re-estimate from net remaining cases and the next published exclusion
counts; rechecks are not net progress. Do not attach a date to the full nineteen
until the remaining family defects and M7 integration work have been assessed.
One unsupported applicable observation keeps its metric and the overall goal
open, but must not stop independent supported products from publishing.

Proceed without another permission round on accepted SPARQL/SQL, operational
SHACL, proof consumption, incremental materialization and UI engineering. Reuse
named narrow RML approvals within their scope. New ontology terms, identity
policies or genuinely new semantic assumptions still require the user's named
decision; no new object properties. Preserve unrelated RDF, keep spring training,
exhibitions and WBC out of active work, and do not introduce a rebuild or a
raw-source-to-SQL shortcut. Publish completed engineering to `dev`, submit owning
NiFi work asynchronously and continue independent items.

## 2. Keep operation incremental and recoverable

The [September 24 skeptical review](serving/ARCHITECTURE-REVIEW.md) records the
repaired request-time RDF fallback, cross-product fallback and missing/corrupt
dashboard publication recovery. Its remaining engineering concerns are shared
report/dashboard imports and calculation fingerprints that invalidate more
game work than the changed metric requires. These are engineering boundaries,
not requests for new source ingestion or semantic review.

- Diagnose recorded source or serving failures from terminal evidence, repair
  their cause and use the owning bounded retry. Do not monitor healthy runs.
- Tune the existing current/repair/historical queue priorities and bounded
  workers from recorded timings and memory limits. Source SHACL already reuses
  one Jena load per game while retaining each profile's report.
- Keep dashboard, full-report, authority SQL, repository evidence and RDF recovery
  independent. Preserve the published product when its replacement fails.
- Complete the remaining recovery acceptance work in
  [production readiness](infra/PRODUCTION-READINESS.md) and
  [RDF recovery](infra/RDF-RECOVERY.md): real backup/export/restore evidence,
  recovery objectives and the remaining host/configuration recovery scope.
- Keep acquisition at 05:00 Eastern and the user-authorized 15-minute batch
  checker. NiFi owns the bounded repair timers; their recorded queue state,
  rather than an old roadmap snapshot, determines whether they have work.

The configured NiFi-port migration fix, shared provisioning helpers, authority
lock recovery and report checkpointing are implemented. Their old roadmap
entries are not open implementation tasks. See the
[operational delivery record](infra/OPERATIONS-IMPROVEMENTS.md).

## 3. Extend legacy Explorer SQL only when useful

The legacy Explorer is separate from `/metrics`. Its contract still admits
PAQ-1/Good At Bat and supporting options to SQL; other families retain their
existing SPARQL routes pending family-specific result equivalence.

- Complete a family's row, filter, aggregation and date-scope equivalence before
  admitting that family to SQL. Existing shared grains and all 56 static DSQ
  tables are implemented candidates, not universal route admission.
- Add fact-to-fact bridge modules only for a concrete supported question and
  prove its equivalence through the existing owner.
- Preserve RDF/SQL timing evidence at matching corpus fingerprints.
- Keep official date/game-type provenance explicit. Accepted season-phase RDF
  is already available as a fallback and consistency check; a wholly RDF-only
  historical classification still needs coverage/equivalence evidence.

## 4. Review source and ontology gaps independently

Use the single [proposal catalog](proposals/README.md) for remaining MLB field
coverage, temporal role histories and future-source decisions. Operationally
successful ingestion does not establish complete API mapping. Existing-field
coverage debt stays in its source lane; do not reacquire or remap a season
because a metric exposes one omitted case.

The ontologist owns classes, axioms, identity policies and genuinely new modeling
assumptions. New object properties are prohibited. Existing ontology curation
debt remains recorded in [governance](governance/README.md), including unresolved
structural findings; documentation cleanup does not settle those decisions.

Statcast's rejected implementation remains retired. Fresh field inventories and
review-only geometry/process-profile designs need explicit acceptance before a
new detachable module is implemented. Weather and travel/rest remain later,
separate source families.

## Working and publishing

Use `dev`, fetch before publishing, and commit and push completed in-scope work
under [AGENTS.md](../AGENTS.md). Git was reauthorized on September 8. Never push
directly to `main`, rewrite published history or restore GitHub validation
without explicit authorization.

Use only the smallest useful developer check for changed behavior. Documentation
changes require diff review and `git diff --check`. NiFi's separate Repository
Evidence observer owns aggregate validation. Continue independent authorized
work when a semantic gap blocks one source assertion; do not make the entire
project wait on it.

### October 12: F9, M1 and P1 accepted

F9, M1 and P1 were approved together. F9 now implements the four generic
selector corrections; five focused retained-input checks pass for the five
missing strikes in four games. The existing NiFi counted-foul owner retries
failed selections under the new context and uses the four exact retained
witnesses without reacquisition. Compatible successful evidence keeps its
original producer. Promotion and dashboard publication remain NiFi work.
M1 and P1 are implemented as described below.

P1 is implemented in count admission and Recovery calculation. Strictly
increasing starts and ends admit the retained 822755/11 overlap; equal starts,
equal ends, nested intervals and inverted intervals remain withheld. Twelve
count tests and two provenance tests pass. Prior successful counts retain their
producer only when their retained endpoints satisfy P1. NiFi refreshes affected
negative evidence from existing RDF and retained inputs.

M1 separates credited forward distance from physical final position in the
existing TFS SPARQL kernel. Error-only steps add no positive credit to numeric
progress, Reach, Help, Contribution Mix or Run Contributors. Terminal outs still
remove prior progress; actual end states still determine erosion. Scoring
History Length keeps error segments. Five focused M1 cases and the existing
contribution/arithmetic regressions pass. The progress suite exposed a stale
fixture that included an unrelated known contact run while asserting no batter
credit; isolating its intended running-only case resolves that test without
changing accepted behavior. Two retained SQL cases (822945/61 and 824744/58)
correctly yield zero Reach and no positive channel from their error-only steps.
NiFi rebuilds the affected derived families.
