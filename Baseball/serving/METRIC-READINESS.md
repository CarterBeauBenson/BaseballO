# Nineteen public metrics: current readiness

**The dashboard is not fully populated.** Eighteen public metrics have conditional
player producers, including the newly implemented ABS side of Review Overturns.
Its source population is not yet published; Review Dependence still lacks its
complete legal-eligibility population. Twenty-two
calculation kernels exist, including the retained strict defensive products and
backend-only Role Realization Breadth.

The [December 5 leaderboard decision](../archive/design-records/all-player-leaderboards-2026-12-05/README.md)
removes appearance minimums from **all metrics**. Every supported player score
is listed with its observation count. Missing, inapplicable and undefined
results remain distinct from zero. Dated player counts and threshold references
below describe their measured publications under the policy then in effect;
they are not the current ranking rule or a fresh population measurement.

D4 was accepted December 5: the public defensive cards now use the separately
identified **Recorded Defensive Acts** and **Recorded Defenders Involved**
products. They disclose participating-play counts, contact
coverage and sample counts. The strict products and PAQ-2.1 are unchanged.
Their December 6 recorded-product publication lists 35 players on each card;
neither recorded population is complete. See the measured snapshot below.

The [October 12 full RML cross-metric audit](RML-CROSS-METRIC-AUDIT.md) covers
565 triple maps across all seven source modules and their relationship to the
nineteen metrics. It distinguishes mapped facts, retained admissions and
unfinished consumers, including a reproduced Empty Games error-credit defect.
Its original serving baseline predates EG6 publication; the measured follow-through
below distinguishes that baseline from subsequent publications.

The [active delivery roadmap](../ROADMAP.md#active-execution-checklist)
orders the current bulk source repair and all nineteen cards through their
query, prepared SQL and UI work. Its accountability table tracks delivery; the dated records
below describe measured publications rather than the current repair queue.

The October 4 scope decision retires spring training, exhibitions and WBC work.
New serving builds select the remaining MLB games from existing promoted RDF;
the 486 retained spring/exhibition games no longer enter build dependencies.
Their data and historical diagnoses remain stored. This scope reduction does
not establish completeness for the remaining metric populations.

The October 9 offense/defense isolation change separates build failures and
publication freshness. It does not change the measured counts below. NiFi's
`serving/dashboard/progress-<family>.json` records each family's execution;
`serving/dashboard-current.json` contains the independently published snapshots.
The UI reads those prepared snapshots and labels retained results explicitly.

The December 6 SR1B/RV2/H11/F6H implementation does not change the measured
population below by itself. SR1B retains an explicit missing-witness hold for
824785/47; no source bytes are reconstructed or reacquired. H11/F6H are bounded
additive NiFi work. RV2 keeps both source hashes and canonical/source-local review
identities in prepared SQL provenance. A conflicting later source observation
withholds its affected game instead of silently serving the older complete
account. Traditional replay and legal unreviewed-decision eligibility are not
inferred from ABS flags or completed challenge counts.

Implementation [17b04bd1](https://github.com/CarterBeauBenson/BaseballO/commit/17b04bd1)
is published. The existing history/attribution and Dashboard SQL NiFi owners
are running and valid. The new MLB ABS Review group submitted fixture 822773;
its RML processor was active in the launch snapshot, and its bounded dispatcher
was waiting for the configured memory allowance. This is execution evidence,
not a claim that the new source or resulting player population has completed.
The scoring owner recorded `waiting-for-retained-source`, zero attempts, for
824785. [SR1R](../proposals/mlb-game-scoring-revision-recovery/README.md) remains
an unapproved one-response recovery request. Optional deferred work is unchanged.

A later December 6 HTTP recheck, while this approved batch was still being
implemented, reported Offensive Reach **491**, Hidden Help **525**, and Empty
Game Damage **12** players. Empty Games remained **662**, complete; overall
readiness remained **13 populated / 1 complete / 19 cards**. These changes
belong to already-running NiFi work, not the not-yet-published SR1B/RV2/H11/F6H
implementation. The table below retains its earlier build-specific snapshot.

## December 14 published SQL and dashboard availability

The published family databases contained player results for **13 of 19 public
cards** across 2,429 regular-season games. **Empty Games** was the sole complete
population, with 662 ranked players and zero unresolved exclusions. Myles Straw
led with 53 Empty Games in 128 eligible games. Plate Appearance Contribution
listed four players. The offense build was
`20261206T214630Z-dashboard-offense-9fe73503`. Defense build
`20261209T031256Z-dashboard-defense-d7388b43` listed 15 players on each
recorded-defense card, down from 35 in the December 6 comparison below.

Two default full-season HTTP requests returned 503. The second failed after
31 seconds. The SQL reader completed the same full-season request directly in
13.2 seconds. The card and detail views still need an end-to-end check after
the serving repair.

The December 7 history promotions added all six approved histories across four
games. The published offense database predates them and still records
`COMPLETE_SCORING_HISTORIES` exclusions on both run-construction metrics for
all six game/player pairs. The later offense and combined build records list
41 pending participation checks. The ABS fixture's source census recorded five
reviews from 324 observations. Its cross-source correspondence report was still
pending at review. Machine-local evidence is under `serving/dashboard-current.json`,
`serving/dashboard/progress-<family>.json` and `pipeline/control/` in the
configured state root. [Next work](../ROADMAP.md#december-14-work-order)

### December 14 dashboard recovery

The Explorer supervisor had launched Node and its SQL worker at below-normal
priority. The verified Explorer now runs at normal priority. A headless Chrome
check opened the default season and rendered all 19 cards, with 13 populated
and one complete across 2,429 games. Empty Games displayed five leaders.
Opening the detail returned HTTP 200 in 2.385 seconds. Every one of the 662
displayed names, scores and eligible-game counts matched offense SQL build
`20261206T214630Z-dashboard-offense-9fe73503`, including 14 supported zeros.
Myles Straw led with 53 in 128 eligible games.

The first render took **10.915 seconds** and a warm reload took **4.363
seconds**. Both used the existing paired SQL reader. The new full-season
overview uses the same ranking code and binds its SQL row to the active family
publications and presentation. Its initial handoff deferred because the shared
worker lease was occupied. The five- and two-second targets remain open.

The defense repair reproduced the prior sums and sample sizes for 16 of the
20 missing players on both cards from retained inputs. Tyler Locklear's
reconstructed results were 130 recorded acts and 90 recorded defenders across
50 participating plays. Seven games with failed defensive conformance still
exclude four players. The live publication at this check listed 15 on each
card. For ABS fixture 822773 the corrected query matched all five accepted
pitch and review identities in promoted RDF, three overturned and two affirmed.
Season review coverage still awaits the NiFi fixture release and bounded work.

## December 6: thirteen populated cards, one complete population

The next contribution calculation fixes an EG3 dependency error: a supported
uncaught-third-strike entry has known zero batting credit even though its
numeric independent-running weight remains undefined. The shared input builder
now preserves that zero and the actual safe end state, with the ordinary
PA-start comparison state; it does not assign a runner weight or manufacture
an immediate-consequence boundary. Complete PA and resolution admissions still
apply. Two focused regressions pass. In retained game 822839, PA 60 scores zero;
player 691016's game results become Contribution 1/48, Reach 2/4 and Help 0/3.
Contribution Mix remains incomplete. These are retained-input readbacks, not
new live leaderboard counts; NiFi publication remains outstanding.

The live full-season dashboard reports 2,429 regular-season games, **13 of 19
populated cards and one complete population**. Offense publication
`20261206T175246Z-dashboard-offense-8501b567` uses release `da2adfd5` and was
published at 13:41 Eastern. Defense publication
`20261206T185303Z-dashboard-defense-617e5fbc` was published at 14:28 Eastern.
These are measured results, not an assurance that the other populations are
complete.

| Populated leaderboard | Listed players | Population complete |
| --- | ---: | --- |
| Plate Appearance Contribution | 4 | No |
| Offensive Reach | 456 | No |
| Hidden Help | 489 | No |
| Runner Out Rate | 3 | No |
| Runner Loss per PA | 3 | No |
| Scoring Opportunity Lost | 9 | No |
| Empty Games | 662 | Yes |
| Empty Game Damage | 11 | No |
| Contribution Mix | 96 | No |
| Recorded Defensive Acts | 35 | No |
| Recorded Defenders Involved | 35 | No |
| Scoring History Length | 564 | No |
| Run Contributors | 324 | No |

The Empty Games detail API independently returns the same 662 ranked players,
with zero incomplete exclusions across 1,486 rostered players; players without
an eligible batting game have no applicable count. It executes from prepared
SQL, includes supported zero counts and applies no appearance minimum. The
latest measured detail response took 2.18 seconds, with 898 ms in the reader;
the earlier observation was 5.29 seconds. These are individual measurements,
not a controlled benchmark or proof of the first-load/warm performance targets.

The paired detail reader previously decoded the entire 11.6 MB prepared family
payload for one card. The updated reader projects only the requested metric in
SQL before decoding, retaining the existing publication/input checks and all
metadata. A focused prepared-range regression passes for both direct and
family-routed detail requests. The later live measurement above uses that
reader. The full dashboard still took 7.50 seconds, including 5.18 seconds in
its reader. A bounded profile identifies repeated loading of the same paired
readers and display-label reads as the next measured costs.

The request reader now loads each identical immutable release once per request,
while each family database retains its own checks. Player names use exact
indexed player/graph pairs and SQL grouping instead of a full-season label scan.
The label producer and its fingerprints remain unchanged. Against the same
publications, bounded reader profiling fell from 6.05 to 3.48 seconds; the full
response matches apart from elapsed time. Three focused checks pass. This is
a serving improvement, not a change to player population or metric values.

The follow-up HTTP check still used the old outer reader: the existing reader
deployment rejected a refresh whenever unrelated source or calculation files
also changed. Its handoff now retains the verified published release and
replaces only the same three declared reader files in an immutable copy.
The manifest records both the retained base and reader release; data producers,
family pointers, SQL files and publication identities stay unchanged. Three
focused deployment checks pass, including actual dispatch, writer-lock deferral,
idempotence and tamper refusal. The owning bounded deployment must complete
before claiming the profiling improvement as live HTTP performance.
One bounded handoff of committed `0e84cbd5` deferred under the active SQL writer
lock. It preserved every data/family pointer and did not interrupt the build.
The live outer reader therefore remains unchanged until the existing NiFi
launcher can complete the next handoff; its last HTTP measurement was 7.73
seconds. Empty Games detail remained complete at 662 players and zero excluded
players, taking 2.14 seconds.

Several offensive populations regressed from the December 5 snapshot, including
Contribution (47 to 3). This is an open delivery defect, not a qualification
change. PAQ, situation-adjusted PAQ, two-strike extension, both review cards and
PAQ with tie-breakers remain unavailable. Four lack complete season references;
the review cards still lack their complete player/mechanism populations and
prepared integration.

The admission owner had a reproduced scheduling defect: player participation
could finish before B2 supplied its retained boundary census, and an ordinary
late-ready census did not trigger the missing per-PA child check. Games 822678
and 822680 previously retained 71 admitted PA checks each, but their newer
parents had no child. The owner now dispatches the existing PA check when that
exact input becomes available and prioritizes these handoffs in its existing
queue. Existing child checks keep their original retry rules. No semantic
producer fingerprint, SHACL, RML or RDF changes are involved. The published
snapshot contains 412 potential handoffs (60 with the current parent producer);
these are candidates for checking, not 412 promised admissions. Three focused
owner/queue checks passed. Restoration remains pending NiFi and SQL publication.

The reference audit found that all 183 cutoffs after opening day stop at the
batting census: 85 published regular-season game admissions remain incomplete.
This is a published-evidence count, not a count of bad RDF games. The earliest,
824865, already has an admitted B1 result for the exact promoted graph. Its
reader had missed that result after a dependency fingerprint changed. The
retained-batting owner now reuses an original admitted Jena result only when the
current reconstructed census matches (apart from its producer fingerprint),
the current SHACL bytes match exactly, and the existing input/artifact checks
pass. Original evidence and producer identity remain intact. The 824865
readback succeeds; four focused reuse/refusal checks pass. Other withheld
games and complete reference publication still need their owning work.

RV1's existing NiFi worker has completed 156 game receipts with no failed
receipts: 9,570 additions and 638 authorized agency removals. Another 58 inventory
entries lack usable retained inputs within RV1's no-acquisition scope. These
repair counts do not establish complete review rates. NiFi is processing the
next offensive publication independently.

The later December 6 combined publication consumes the B1 reuse fix and reduces
its incomplete batting admissions from 85 to 34. The offensive snapshot still
predates those reader repairs, so its blank reference cards do not yet measure
their effect. Its next measured player counts are Contribution 4, Reach 456,
Hidden Help 489, Runner Out Rate/Loss 3 each, Opportunity Lost 9 and Empty Game
Damage 11; Empty Games remains complete at 662. These small changes do not
close the offensive regression.

The current defensive snapshot has 436 nonconforming selected inventories and
112 missing/stale checks. Existing reports identify absent mapped performances,
not merely uncertainty about every physical defensive act. Game 823081's
report identifies 30 missing selected acts. The existing D1 worker had not
reached that retained input while cycling through earlier completed inputs.
Discovery now gives published failing witnesses priority: 53 referenced retained
responses are available. It verifies their source identities before selection,
preserves ordinary scope exclusions and leaves completed witnesses behind on
later ticks. Two focused discovery regressions pass. This is a queue correction
within the accepted D1 repair scope, not a new source or a completed population.

Recovery's next source-check failure, 823486, was also an evidence handoff:
the original admitted count result could not traverse the already-accepted
intermediate producer chain. The reader now composes those exact recorded
edges under their pinned contexts. It preserves the original proof and
producer, positive-only restrictions and ordered pitch-endpoint check; it
rejects unknown contexts/producers, changed inputs and negative old results.
The retained 823486 readback is admitted and three focused checks pass. This
repairs a consumer dependency; the full-season reference remains unpublished.

Counted-foul discovery also read only the original promotion's count report,
so it could miss actionable omissions found by the later existing-graph check.
The worker now prefers that owner's compatible checked report and includes the
refresh receipt in its discovery identity. It preserves current positive or
unreconciled outcomes instead of falling back to an older missing-class report.
Selected work retains the exact checked input and cannot fetch replacements
when those bytes change. Game 823812's retained report now selects five missing
counted-foul patterns (PAs 0, 58, 75, 78 and 80). Three focused worker checks
pass; no manual repair ran, and the complete Recovery population remains open.

The history owner also recreated completed requests after unrelated pitch/review
context edits. The 823483 and 824031 request pairs differed only in that full
file hash. Requests now name the accepted history-selector baseline after the
existing transitive-dependency check; actual execution hashes and original
receipts remain unchanged. Four focused checks pass. Already reset records may
need one ordinary rediscovery, but this does not authorize another mapping or
make an unresolved history complete.

The retained offensive publication localizes Scoring History Length exclusions
to 13 games: two called-rain games retain incomplete global run censuses, and
11 have 18 counted runs without selected personal histories. Three inspected
history jobs already completed with no absent selected keys; their existing
selectors withhold the relevant halves for missing terminal anchors or an
unsupported error event. They are not unexecuted mapping jobs. H6B's accepted
clock-only isolation does not cover those different selection conditions.
The [accepted H11 decision](../archive/design-records/mlb-game-completed-history-dependency-isolation/README.md)
now specifies three supported earlier scoring lifetimes and records why the
other eight games remain outside that proposed selection. H11 was accepted December 6; its generic selector and exact retained inventory
are implemented, with additive execution owned by NiFi.
The separate [accepted F6H decision](../archive/design-records/mlb-game-f6-personal-history-reuse/README.md)
identifies an existing accepted recognizer that can support three more scoring
histories in 823172: its interference-error event already passes F6, but that
recognizer is not used by the personal-history effect check. This new selection use was accepted December 6 and is implemented with its
three-map retained inventory. The other seven classified cases remain separate.

Opening-day 823244 likewise has its exact independently retained input
(`6495b5be410bab4ca353b9f8df6b04b4487490971a8ef2e542d4bd52d2254cac`).
Its earlier B2 result is not safe to treat as current because later approved
replacement/placement handling changed its constraints. The existing owner can
check the current graph from that input, then finish the per-PA dependency.
The queue now prioritizes these explicit missing/stale boundary and count
placeholders rather than leaving them behind its general maintenance sweep.
It does not retry completed source refusals merely because a card is empty.
Eight queue checks pass. This changes dispatch only, not source or SHACL meaning.

## December 5: eleven populated leaderboards after removing minimums

Decision `84f8e4f2` and implementation `d22217b4` remove participation minimums
from every metric. After restarting only the Explorer, the live dashboard reads
the same prepared publications over 2,429 regular-season games and reports
eleven populated cards, eight unavailable cards and zero complete populations.
There are zero participation-minimum exclusions. No RDF or SQL rebuild ran.

| Populated leaderboard | Listed players |
| --- | ---: |
| Plate Appearance Contribution | 47 |
| Offensive Reach | 489 |
| Hidden Help | 521 |
| Runner Out Rate | 45 |
| Runner Loss per PA | 45 |
| Scoring Opportunity Lost | 69 |
| Empty Games | 655 |
| Empty Game Damage | 139 |
| Contribution Mix | 82 |
| Scoring History Length | 564 |
| Run Contributors | 249 |

Contribution's five preview players match its 47-player detail ranking. Its
first listed player has one observation, confirming the former sample cutoff
is gone. Observation counts and descending scores remain visible. The eight
unavailable cards and unresolved coverage still need their prepared inputs;
removing minimums does not manufacture their values.

## December 5, before minimum removal: seven populated leaderboards

The live default dashboard and Empty Game Damage detail now read offense build
`20261205T124821Z-dashboard-offense-9ac7bb9c`, published at 13:15:59 UTC.
The selected full season contains all 2,429 regular-season games. Seven cards
have ranked players; twelve do not yet have supported qualified populations.
No public metric currently has a complete population in this publication.

| Populated leaderboard | Ranked players |
| --- | ---: |
| Empty Games | 655 |
| Offensive Reach | 223 |
| Hidden Help | 248 |
| Empty Game Damage | 10 |
| Contribution Mix | 1 |
| Scoring History Length | 244 |
| Run Contributors | 40 |

The `cf9bd40d` reader repair prevents one unknown qualification row from hiding
all ten supported Empty Game Damage qualifiers. Its 40% minimum is unchanged;
128 other scored players fall below that minimum. There are still 509 excluded
metric records plus the one unknown qualification record. Both live API routes
return the same ten-player board, with names and descending exact scores.
Empty Games has no appearance minimum and still excludes seven players from
two games pending their owning repairs and a subsequent publication.

## December 3: resumed delivery, with Offensive Reach first

At the December 3 check, the full-season API served the retained October 13
offense publication: 2,429 regular-season games, 662 Empty Games players and
11,757 Empty Games, with no population exclusions. Offensive Reach has 210
scored players, 23 qualified players and 452 excluded players. It is unfinished.
The qualification rule remains a PA in at least 40% of selected team games;
Empty Games has no participation minimum.

The [active delivery work](../ROADMAP.md#offensive-reach-delivery-work-december-3)
tracks reader corrections, approved K2/A2/K3/Q4L source additions, official-PA
checks and the SQL publication repair. Those changes do not establish a new
population until NiFi publishes it. Its existing owner is processing the work;
the prior complete Empty Games result remains available during that process.
Q4L preserves verified existing Batter Act identities while filling the bounded
count-award participation gap. Its retained identity evidence survives later
admission checks. SQL now yields a blocked offense build until its source or
admission inputs change; neither change establishes a new served population.

The separate [Jimmy reference scorecard](JIMMY-SCORECARD.md) is available at
`http://127.0.0.1:4173/jimmy-scorecard`: ten named players and 35 entered source
rows, with attributed calculations and source-cell explanations. It reproduces
the published example, not an automated season population. The user chose to
keep Jimmy's definitions faithful while finishing BaseballO's existing metrics;
unverified Jimmy scoring rules remain documented rather than guessed.

## October 13 at 12:47 UTC: 40% batting-game qualification is live

The [approved participation rule](../archive/design-records/batting-game-qualification-2026-10-13/README.md)
now requires an official PA in at least 40% of selected team games, rounded up.
The live reader applies it to existing prepared SQL in
`20261013T121635Z-dashboard-offense-329b8617`; this did not rerun RML or rebuild RDF.
The full-season selection remains January 1 through September 27, 2026.

| Metric | Scored players | Ranked under 40% rule | Ranked under former PA-total rule |
| --- | ---: | ---: | ---: |
| Offensive Reach | 210 | 23 | 3 |
| Help Without Advancing | 273 | 60 | 11 |
| Plate Appearance Contribution | 51 | 0 | 0 |
| Runner Out Rate | 50 | 0 | 0 |
| Runner Loss per PA | 50 | 0 | 0 |
| Empty Games | 662 | 662 | 662 |

Empty Games remains complete with no participation minimum. The rate populations
remain incomplete: existing score/official-credit gaps still exclude players,
independently of the participation rule. A changed minimum is not a coverage fix.
The UI displays batting games, required games, and PA totals with each ranked
batting player. Wade Meckler's Offensive Reach row, for example, shows 94 batting
games, a minimum of 65, and 337 PAs.

A separate live custom-range request for September 21–27 ranks 152 players for
Plate Appearance Contribution, 327 for Offensive Reach, 341 for Help Without
Advancing, and 158 for Runner Out Rate; Empty Games includes 420 players. These
are selected-period results, not single-day or incomplete-season substitutes.
The qualification, ranking and display tests pass, as does the prepared-reference
reader check for all four reference-based metrics. NiFi owns future derived
publications; this record does not claim the remaining nineteen-card work is done.

## October 13 at 02:30 UTC: Empty Games restored; rate work resumed

The live API serves `20261013T021109Z-dashboard-offense-47f6d2ba` with
**662 Empty Games players, a complete population, and no player-summary gaps**.
The two-game participation refresh has published successfully.

The same publication contains these complete selected-range player results,
**before leaderboard participation minimums**:

| Metric | Scored players | Population complete |
| --- | ---: | --- |
| Offensive Reach | 207 | No |
| Help Without Advancing | 270 | No |
| Runner Out Rate | 54 | No |
| Runner Loss per PA | 54 | No |
| Plate Appearance Contribution | 55 | No |
| Scoring Opportunity Lost | 80 | No |

The shared exact-PA exclusions affect 135 players (151 player-games across
121 games). Progress exclusions span 899 games; the retained progress diagnostic
contains 1,170 attribution gaps, 113 coalescence gaps and eight ambiguous-batter
gaps. These categories overlap and are not player counts. Bounded live-graph
inspection confirms that some missing award/consequence links are actual graph
gaps, rather than omitted SPARQL bindings. Empty Games' positive-eligibility
witness cannot replace an exact PA denominator for these rates.

The rate reader now retains zero existing-runner loss when the complete
start/resolution census establishes an existing runner stayed safe, even if
the batter was out and safe-progress ownership remains unknown. Previously its
zero shortcut required no outs at all. This changes only the derived runner-out
observations, not positive credit, eligibility, RML or RDF. Eighteen focused
contribution tests and the final player-projection regression pass; a bounded
check also exercises three retained games. NiFi owns publication of the change;
the table above is the measured baseline, not a forecast of the new population.

Continue with metric-specific reader repairs and recorded denominator gaps.
Pool selected-range sums and applicable observations, retain automatic
qualification, and do not shrink denominators to the passing subset of games.

## October 13 at 01:03 UTC: Empty Games participation handoff regression

Publication `20261013T004338Z-dashboard-offense-2e6c2a01` reduced Empty Games
from 662 to **608 ranked players**. Its `OFFENSIVE_ELIGIBILITY` gaps affect
107 rostered players in games **824125 and 824385**, including 54 previously
ranked hitters. The descending sort and appearance minimum did not remove them.
The builder captured repaired games before their independent player checks
finished; the checks refreshed at 01:04 UTC, after publication.

The family builder now preserves the previous publication when official-PA
eligibility checks are pending, even when the roster itself is verified. The
reader labels that publication as retained. Completion of a pending player check
gives offense one refresh attempt before normal family rotation resumes. This
changes scheduling and publication only; existing RDF and eligibility meanings
are unchanged. The focused family tests cover population retention, subsequent
restoration, prepared-answer reuse, and bounded scheduling priority. The next
NiFi offense publication was subsequently measured at 02:30 UTC above.

## October 12 at 21:36 UTC: complete Empty Games publication

At this checkpoint the live dashboard served publication
`20261012T203817Z-dashboard-offense-61dcb86a`: **662/662 eligible hitters**,
**49,627 eligible player-games**, and all **2,429 regular-season games**.
There are **11,757 Empty Games**. All fourteen eligible hitters with zero
Empty Games remain in the ranking. The API reports `populationComplete: true`,
`playerRecordsComplete: true`, no player-summary gaps and 662 qualified rows;
gross counts have no appearance minimum. The selected period ends September 27.
The measured prepared-SQL response took 1,348 ms.

Across the full public dashboard, **six of nineteen cards have qualified rows;
only Empty Games has a complete population**. The other eighteen populations
remain incomplete; thirteen cards still have no qualified ranking. F9, M1 and
P1 are implemented and pushed after their separate acceptance records. Their
new effects are not claimed in this already running build. NiFi's counted-foul
repair and dashboard processors and the counted-foul timer are RUNNING, with
no processor validation errors. Repairs are waiting for the shared heavy lease
when another owner occupies it; existing published snapshots remain readable.

The following entries are dated history, not instructions to repeat finished
Empty Games repairs.

## October 12: EG6 implementation and reader follow-through

Publication `20261012T175930Z-dashboard-offense-2ef1923d`, promoted at 19:41 UTC,
contains all 2,429 selected regular-season games. Empty Games has **650 of 662
eligible hitters complete (98.2%)**, with twelve incomplete player-games across
twelve games. The final reader correction `f4e411b1` restores approved EG3
uncaught-strike running positives after EG6 scoring; all twelve games resolve
in the bounded projection from retained SQL evidence. That correction is pushed,
but **662/662 is not yet a measured publication**. NiFi owns the next build.

The erosion reader also retains a known component when final states and out
ownership are complete but safe progress ownership is unknown. Overall
contribution, unknown weights and unresolved comparison states remain withheld.

Follow-through at 18:36 UTC: the 825010 and 824622 targeted additions are
complete. The called-game scoped resolution evidence for 824295/824807 is
refreshed. The current Empty Games reader resolves every eligible hitter in
the bounded 824295 projection, including its previously held player. This is
not yet a full-season publication measurement. NiFi's progress record tracks
the active build; its captured release predates some later fixes.

Published consumer corrections now cover EG6 error-credit replacement,
actual contact/award actors, official Recovery PA credit, canonical compound
results, count-history termination, retained source-revision selection and
complete scoped PA references. Prepared SPARQL execution reduces repeated
formula parsing. Numeric out/erosion observations now avoid unrelated missing
positive-progress weights, and Contribution Mix uses the complete team offensive
census. These changes preserve unresolved weights and denominators. NiFi owns
the remaining calculation and publication; no RDF
rebuild or API reacquisition was started for these fixes. The
[audit follow-through](RML-CROSS-METRIC-AUDIT.md#implementation-follow-through-october-12)
records the component changes and their limits.

F9's five missing counted strikes, M1's numerical error-step policy and P1's
overlapping pitch intervals still await named decisions. None is needed to finish Empty Games. All nineteen
metrics remain open until the published applicable populations are complete.

[H5](../archive/design-records/mlb-game-history-repair-context-alignment/README.md)
was accepted and published separately in `01afdcdb`. The history worker now uses
that exact accepted context; its focused discovery and recovery checks pass.
Completed narrow repairs no longer hide a game's separate missing histories
from discovery. NiFi owns the resulting targeted additions. This is not a new
full-history or full-season completeness claim.

The attempted offense build `20261012T200241Z-dashboard-offense-03064240`
stopped before processing any games because the admission-version cache dropped
the historical census fingerprint arguments. `d3f510a9` preserves those arguments
and fixes the exception. Existing publications remain retained while NiFi retries.

The user accepted EG6A/B/C together in decision commit `cb62852c`, before
implementation. The source and serving owners now implement all three:

- An adjudicated error step supplies no new positive, including in contact;
  separate safe steps and eligible explicit RBI credit remain.
- Substituted turns credit the actual award recipient or contact batter.
- Generic selectors complete the approved placement/contact paths, noncontact
  advances, primary/secondary error associations, interference force chains,
  and sacrifice-fly double plays using existing identities and vocabulary.
- A called final game's independently reconciled complete resolutions may
  qualify for Empty Games alone. Missing inning totals remain missing, and
  totals-dependent products retain their withholding.

The existing EG1 owner discovers matching still-held cases and adds only missing
facts and required dependencies. The source profiles still check the graph.
Older successful work is not reopened solely because a fingerprint changed.
Ordinary unchanged game answers remain reusable with their original query
provenance; changed RDF and cases requiring new query facts are re-read.
NiFi owns the additions, proof refresh and prepared SQL publication. The latest
measurement is above; the dated publications below retain the earlier baselines.

## Earlier measured publication: October 12 offense build 173033Z

Publication `20261012T173033Z-dashboard-offense-884a63e7` contains all 2,429
selected regular-season games. Empty Games has **620 of 662 eligible hitters
complete (93.7%)**; 42 incomplete hitters cover 43 held player-games in five
games. It predates the completed targeted additions and latest player-reader
corrections described above. A local successful projection is not a replacement
for measuring their next full-season publication.

## Earlier measured publication: October 12 at 06:38 Eastern

Offense publication `20261012T102243Z-dashboard-offense-92574551` contains all
2,429 selected regular-season games. **631 of 662 eligible hitters are complete
(95.3%)**, with **31 incomplete hitters and 32 held player-games in 30 games**.
All five EG5 additions are promoted. Games 823331, 823664 and 823855 no longer
have an Empty Games exclusion; 823701 and 824992 retain the mixed-error
attribution boundary despite their completed scoring additions.
The live dashboard API independently returns 631 player results for the full
selected season, with 11,103 Empty Games over 46,734 eligible player-games in
that complete-player population. It correctly reports population completeness
as false; these are displayed prepared values, not projected repair gains.

NiFi's repair plan for this publication contains no unapplied approved
selection. Every remaining game is already represented in the prepared EG6
witness inventory; this publication introduces no new case family. EG6A/B/C
were accepted together on October 12 and are implemented above. This historical
publication predates their execution; its empty work list is not the new repair
queue. NiFi must publish the resulting player classifications before coverage
can be called complete.

## Earlier measured publication: October 11 at 22:44 Eastern

Offense publication `20261012T021601Z-dashboard-offense-dd6784f6` contains all
2,429 selected regular-season games. **628 of 662 eligible hitters are complete
(94.9%)**, with **34 incomplete hitters and 35 held player-games in 33 games**.
The four EG2 contact additions and 823136's forced-walk addition completed and
the corrected reader is published. Coverage is unchanged from the 21:29
publication, which gained 20 complete hitters over the preceding measurement.

The published EG5 repair recognizes the explicitly scored `f_error_dropped_ball`
through the existing Error Process/judgment/decision pattern. NiFi compares new
secondary-error and RBI selections against previous selected facts; a prior
successful receipt cannot hide an omitted supported credit. Retained inputs
identify additions in 823331, 823664, 823855 and 824992. The same owner also
selects 823701 after the EG5 selector preserves its explicitly distinct
secondary throwing error alongside the primary fielding error. An explicit credited
counted run now establishes binary RBI credit independently of reconstructing
the runner's earlier path. Numeric progress and unknown running remain separate.
Focused source, retry, binary-reader and existing proof-compatibility checks pass.
All five additions completed at 22:45-22:49 Eastern, adding 65 missing triples
with no recorded repair failure. Their offensive admissions are available.
The 22:44 publication captured its input before these additions; their dashboard
effects remain unmeasured until the next offensive publication.

The family scheduler now gives newly completed repairs from the current Empty
Games work list one offensive attempt ahead of normal rotation. That priority
is consumed even by a failed attempt; existing retry limits and independent
family publication remain. It does not interrupt an active build. This removes
the extra wait behind every older family after an approved repair completes.

The [EG6 package](../archive/design-records/mlb-game-empty-game-final-boundaries/README.md)
records the remaining shared semantic boundaries with all 33 retained game
witnesses. EG6A proposes the mixed-error binary credit rule; EG6B separates a
replaced batter's count participation from the replacement's positive result;
EG6C covers the remaining generic selections and a narrowly independent census
for the rain-shortened game. These choices are under review, not implemented.
Neither the coverage target nor successful source validation grants approval.

## Earlier measured publication: October 11 at 19:06 Eastern

Offense publication `20261011T222654Z-dashboard-offense-83be8fec` contains all
2,429 selected games, but has **608 complete hitters and 54 incomplete**, with
**56 held player-games across 51 games**. The reader extension introduced a
regression: its conservative attribution candidates replaced the existing
reducer's narrower uncertainty sets, reopening 15 previously resolved records.
It must refine those sets by intersection and preserve already established zero
batting credit and all-out exclusions. The correction and regression checks are
implemented. Against the affected games' retained SQL evidence it clears all 15
regressions; the completed 823565 EG4 addition clears one further record. The
resulting diagnostic remainder is 40 player-games, pending NiFi publication.

The terminal-out and actual-award-recipient improvements below are now in the
published reader. The separate EG4 targeted addition for 823565 is complete.
Neither the 40-record diagnostic remainder nor an expected player-count gain
is a live dashboard result until its prepared snapshot publishes.

The next EG2 repair corrects contact selection after a neutral pre-pitch pitching
change, a reconciled chain of pinch hitters with one actual batter, or an accepted
count-neutral advisory. The selector now returns all runner links for 822942/53,
823587/53, 824547/63 and 824960/12. NiFi's existing additive owner reopens a prior
receipt only for a still-excluded player and newly complete contact links from
hash-checked retained source. It supports both retained selection and compact
successful receipts. Completed links suppress another retry. These four source
checks are not yet measured dashboard gains; no game graph replacement is used.
The six unrelated census proof contracts retain exact implementation compatibility.

The repair owner also compares selected award facts instead of treating a prior
successful receipt as a complete selection. In 823136 it had retained PA 64 but
omitted PA 53; the unchanged award mapping now selects both the batter's walk and
the other runner's forced advance. Existing RDF lacks those award links. A
hash-checked retained response and a still-excluded approved player are required;
the newly retained award selection prevents repeated retries. This is targeted
completion through the existing owner, not a new mapping or source acquisition.

## Earlier measured publication: October 11 at 16:25 Eastern

Offense publication `20261011T201105Z-dashboard-offense-30b0c6c7`, promoted at October 11 20:25:15 UTC,
contains all 2,429 selected
2026 regular-season games. The complete eligible player count is now **614**;
**48 players remain incomplete**, with **51 unresolved player-games across
48 games**. This retains the 63-player improvement first published at 12:15 Eastern.
The population contains 662 distinct hitters; players who appeared for multiple
teams count once. Empty Games has no appearance minimum. These gains have not
completed the metric.

| Retained diagnostic family | Player-games | Distinct players | Games |
| --- | ---: | ---: | ---: |
| Progress attribution | 20 | 19 | 19 |
| Progress attribution plus path coalescence | 15 | 15 | 15 |
| Runner resolution census | 1 | 1 | 1 |
| Offensive eligibility | 1 | 1 | 1 |
| Independent-running attribution | 8 | 8 | 8 |
| Ambiguous batting contributor | 6 | 6 | 5 |

Each player-game occurs in exactly one row; player/game counts overlap across
families. These are retained analytical failures, not new semantic decisions.
Of the 455 originally approved EG1 candidate games, 407 now have no remaining
original exclusions and 48 remain held. Successful repair receipts do not
establish metric completion.

The preceding failures shared two implementation defects: 49 strict RML executions
read absent optional `contactPlay` fields, and 30 authoritative SHACL reports
rejected the accepted PA/RBI decision's two subjects. The correction selects
contact-record links only when the field exists and adds a precise EG4/EG5
decision branch requiring the matching scoring rule, Person, PA/run, judgment
and source record. Other decisions retain their existing constraints. Strict
RML and conformance regressions cover present/absent contact context and invalid
scoring pairs. NiFi completed 78 affected additions. The remaining old failed
receipt, game 823448, has no unresolved Empty Games record in this publication.
Successful unrelated repairs and existing RDF remain intact.

A further reader correction applies the accepted terminal-out rule even without
an error/RBI annotation, including completed batting rows with an unresolved
running channel. Against the retained RDF answers, this resolves six of the 51
held player-games. Missing history and unknown safe attribution stay unresolved;
neither receives invented credit. A separate retry-scanner correction skips
runner-only dependency fragments when selecting full-PA EG2 witnesses. Both
corrections have focused regression coverage and await NiFi publication; the
614/48 figures above do not include their expected gain.

For substituted turns, a further binary reader correction recognizes the actual
recipient of a supported home-to-first award. It collapses only exact repeated
resolution bindings caused by joining both actual batters; conflicting facts
remain unresolved. This does not transfer acts or statistical credit, and the
earlier batter's possible contribution remains unknown. A complete later-out
path still consumes the advance. The retained answers resolve three additional
player-games, bringing the pending reader gain to nine; 42 retained player-game
holds remain after that projection. These diagnostic counts are not published
dashboard results.

The remaining official-PA eligibility hold, 823565/667670, has a separate B1
defect: defensive switches before a zero-count pinch hitter in PA 59 blocked
the otherwise reconciled EG4 credit in PA 2. B1 now treats those no-pitch,
no-count-change, no-movement prefixes consistently with pitching changes.
The unchanged retained response reconciles every player/team PA total and
selects the existing EG4 credit. The bounded owner retries only a still-excluded
player whose previous attempt selected no credit and whose retained full response
now supports it. Existing unaffected admission results remain reusable; an old
negative batting check cannot certify this newly supported case. NiFi owns the
targeted addition and subsequent publication.

NiFi now maintains the whole grouped remainder and approved family work list
through its existing owners. Repeated source discovery is cached per publication
and implementation, and the existing bounded batch consumes the family. A further
shared reader correction preserves a fully reconciled contact positive despite
another runner's unknown path; it is included in the 13:26 publication. The EG2-EG5 meaning/source decisions below were accepted October 9;
no individual game approval is needed within those bounded scopes.

All four families have now published independently. A live full-season request
returned the offense snapshot above and the other families' own snapshots;
defensive completeness does not prevent these offensive results from loading.

EG2-EG5 were explicitly accepted in decision commit `39734f5` on October 9.
EG2's five generic selectors and the existing EG1 owner's scoped retries are
implemented, including preservation of the uncaught-strike placeholder record.
EG3 adds binary running entry to the prepared Empty Games projection without
changing numeric running weights or batting credit. Focused selector, runner
entry and targeted-owner checks pass. NiFi owns the additions and publication;
these are implementation results, not a reduction in the measured remainder.
EG4 and EG5 are now implemented in generic context selection, RML, owning SHACL,
SPARQL and prepared player products. Official PA decisions count one credited
person while both actual Batter Acts remain. Separate secondary errors give no
binary positive on an error-only advance; mixed contact remains explicit and
independently supported running survives. Reconciled RBI decisions can supply
an eligible batter's binary positive without a numeric advance or running credit.
The same EG1 owner reopens only matching still-incomplete selections and projects
only their changed admission obligations. Ordinary future ingestion uses the same
patterns. Focused source/RML/SHACL/SPARQL and prepared-reader regressions pass.
The measured 614/48 population includes these additions; NiFi publication
must demonstrate complete coverage before this milestone can close.

## Earlier measured publication: October 8 at 23:34 Eastern

Publication `20261009T031504Z-dashboard-d44e487fd373`, promoted October 9 at
03:34:30 UTC, contains all 2,429 selected 2026 regular-season games. Empty Games
has **444 complete eligible players and 218 incomplete players**. Its remaining
**263 player-game records** comprise 255 classification and eight eligibility
records. This is not zero and the metric is not finished. Repair receipts and
code commits are not substitutes for these published counts.

The following corrections are published to `dev`; later builds must carry
them into the displayed population before claiming their coverage gains:

- `5490a71`: include approved D2 type dependencies for all required resolutions
  in an already selected PA. Game 823412's previously failed addition completed
  at 03:35 UTC with two added triples and no removals.
- `fea7902`: retain compatible prior per-PA reconciliation scopes and enforce
  the already accepted interference-only Empty Game exclusion. The retained
  proofs admit 79/81 PAs in 824295 and 50/51 in 824807; the three unresolved PAs
  remain withheld. A producer change does not erase those supported scopes.
- `71562e1`: complete all-out substituted turns cannot manufacture positive
  contribution uncertainty. Official PA credit and other metrics stay separate.
- `769be83`: a known independent running positive survives a complete all-safe
  continuation with an unattributed step. Outs, incomplete paths and conflicting
  endpoints remain unresolved. No unknown step gains credit.
- `adb3e3e`: apply accepted Error/FC/interference batting exclusions to every
  candidate batter in a substituted turn; retain separate running uncertainty
  only for its actual runners. This assigns no official PA credit.

Focused reader and incremental migration checks passed. NiFi consumes the
existing graph/query products and refreshes affected derived results; these
reader fixes do not reacquire games or rebuild RDF. Keep an already running
immutable build intact; later changes enter its successor.

Named remaining reviews are [EG2](../archive/design-records/mlb-game-empty-game-remaining-selections/README.md)
(five existing-pattern source-selection extensions),
[EG3](../archive/design-records/empty-game-uncaught-strike-entry/README.md)
(binary first-base running entry),
[EG4](../archive/design-records/mlb-game-official-pa-credit/README.md)
(distinct official PA credit for substituted turns), and
[EG5](../archive/design-records/mlb-game-secondary-error-attribution/README.md)
(secondary error classification and separately credited scoring contribution).
All four were explicitly accepted on October 9. Implement the generic selectors,
existing-term credit patterns, scoped conformance checks and metric projections;
NiFi owns the bounded additions and derived refresh. Acceptance does not make
the remaining cases complete; published player counts remain the exit evidence.

## Earlier October 8 repair and publication handoff

Publication `20261008T225046Z-dashboard-44df5fc6d217`, promoted at 23:07 UTC,
contains all 2,429 selected regular-season games. Empty Games has 435 complete
eligible player results and 227 excluded players. There are 287 unresolved
player-games: 279 classification records and eight eligibility records. The
prior October 8 publication had 401 complete players and 344 unresolved records;
the October 6 baseline below had 281 and 879. These are published SQL counts.

The remaining eligibility identities are 822729/609280, 822854/695720,
823565/667670, 823671/702222, 823705/605170, 824374/676694, 824642/621020 and
824915/691373 (game/player). The first is an unsupported reviewed K1 compound
selection; the other seven involve actual substituted batting participation.
B1 explicitly excludes ambiguous statistical credit in substituted turns;
the actual participation acts must not be mistaken for official PA assignment.

A grouped diagnosis of retained selected PAs found 82 unresolved PAs containing
defensive-indifference advances, along with separate error, award, contact-path
and substituted-batter cases. These are overlapping diagnostic play groups,
not a forecast of how many players a repair will admit. Missing event
attribution is not a zero contribution or permission to bypass the graph.

The progress reader now preserves a supported single-resolution positive when
another identified runner's path is unresolved. When all possible safe progress
belongs to other runners' independently attributed acts, their unresolved
subsequent out cannot create possible positive batting credit. Game 823149,
PA 36, confirms that this removes Gelof from Butler's running uncertainty using
the retained RDF bindings. Twenty-three progress checks and the incremental
builder check pass. NiFi refreshes affected retained progress products; source
graphs and unrelated metric calculations are reused. Publication of this last
calculation correction is pending. A second scoped correction removes a runner
with only out/held-base observations from another player's unknown positive
progress. Game 824664, PA 82, exhibited that false dependency for player 608348.
Conflicting outcomes and actual safe steps still retain uncertainty. Three
focused checks cover that correction and incremental reuse of unrelated products.

The remaining source/meaning boundaries are explicit:

- [D2](../archive/design-records/mlb-game-defensive-indifference-running/README.md) and
  [W5](../archive/design-records/mlb-game-walk-after-reconciled-review/README.md) were
  approved together on October 8 and recorded in commit `6c0f74c` before implementation.
  Both generic selectors are implemented. EG1 reopens only matching, still-excluded
  approved player-games. Hash-checked retained execution contexts may diagnose
  a retry after raw retirement; actual mapping still uses a checked original
  response. D2 adds only an existing Steal Attempt type, and W5 preserves the
  existing walk-award pattern. No ontology terms, object properties or rebuild.
  At October 9 00:47 UTC, NiFi completed W5's ten-triple addition to 822714 with
  zero removals. This is promotion evidence, not a new dashboard population claim.
  D2's first attempts exposed the older runner census's explicit negative
  Steal Attempt expectation. The owning census now uses the exact approved D2
  selector; additive revalidation updates only those selected act expectations
  while preserving the previous census and source provenance. The existing
  worker retries failed cases on its new implementation fingerprint. Thirteen
  focused selector, mapper, SHACL, retry and compatibility checks pass.
  By 00:59 UTC, the corrected worker had completed D2 in 822769, 822793 and
  822894, adding one type triple per game with no current-version failures.
  W5 also completed in 822724 and 822809, adding five triples each. Eight older
  failed checkpoints still awaited the corrected worker's retry at that read.
  These six promotions must flow through admission and Dashboard SQL before
  claiming new displayed player totals. Implementation is published as `52b6882`.
- Three selected PAs (823247/21, 823426/91 and 824664/4) use `forced_balk`.
  BK1 explicitly excludes that code pending separate source selection review.
- Wild-pitch/passed-ball advances from HOME to first on uncaught third strikes
  already have structured graph attribution. The accepted independent-running
  weights start at first base; entry credit remains a distinct metric decision.
- The reviewed compound result in 822729/51 and substituted-turn eligibility
  above need their exact selection/official-credit boundaries resolved.
  Error continuations and missing contact/award links remain separate cases;
  none are silently treated as zero.

The [Empty Games execution plan](../ROADMAP.md#empty-games-complete-population-execution-plan)
now governs the primary work: publish the current snapshot, remove the exact
remaining eligibility and classification exclusions by shared cause, complete
authorized additions where needed, then publish and verify every eligible
player's selected-range count. Other metric families are independent of this
finish line. The earlier 18:44 UTC build completed and published at 21:39 UTC;
subsequent incremental publications now supersede the October 6 baseline.

The EG1 lane no longer runs unrelated admission maintenance before selecting
repairs. Its bounded shared-lock wait matches the other source workers.
Dashboard SQL can publish between repair batches even while an unrelated
exception keeps the temporary repair phase open; the legacy report remains
deferred. These scheduling changes passed eight focused checks.

Game 824897's failed addition exposed a validation projection omission: a
selected runner history continued into PA 67, outside the original selected
PA 64. The projection now includes the exact mapped contact dependencies and
preserves previous obligations. It does not add mappings or require unrelated
runners. Ten focused checks pass; NiFi owns the retry. Game 825065's admission
retry was also requeued after Fuseki recovery, with its original connection
failure checkpoint preserved.

At 18:50 UTC, NiFi build `20261008T184417Z-dashboard-190f433e6f77` had reached
input refresh. The live pointer still identified the October 6 publication
below. The four recorded counted-foul exceptions (823013, 823804, 824118,
824744) now have a prepared [F9 selector repair](../archive/design-records/mlb-game-counted-foul-edge-completion/README.md)
accepted and implemented October 12. Five retained-case checks pass; NiFi
uses those exact retained witnesses for additive repair without reacquisition.

The per-PA resolution reader now limits Q6's null inning total and incomplete
play diagnostics to their exact source locations when a hash-matching retained
response supplies that scope. In games 824295 and 824807 this allows 79 and 50
unaffected turns, respectively, to reach the existing runner-resolution SHACL.
PA 79/80 and PA 50 remain withheld. Whole-game completeness stays withheld.
A checked positive contribution can establish that an eligible player's game
was not empty. The player projection also accepts a complete set of admitted
PA resolution censuses for the player's entire team's offensive inventory when
the roster and turn inventory are verified. This includes interrupted turns
and teammates' turns in which the player might run. Opposing-team gaps no longer
block that negative classification; missing ownership, own-team censuses and
unresolved contribution attribution still do. This changes only the SQL
projection and reuses unaffected prepared products. Nine focused PA-reader
checks and the player-range regression suite pass. Unaffected prior proof receipts
remain reusable through the PA reader; the shared admission helper is unchanged
so completed runner-history inspections remain current. NiFi owns the two
affected checks and subsequent SQL refresh.
These are pending checks, not newly published player totals.

Game 822714 also exposed walk awards omitted after earlier reviews that the
existing runner reconciler already accepts. [W5](../archive/design-records/mlb-game-walk-after-reconciled-review/README.md)
was approved with D2; its generic selector and bounded matching EG1 retry are now
implemented as described above. This is separate from F9 and the SQL projection.

The live full-season API returned the existing October 6 publication in 6.28
seconds during the build (2.04 seconds inside the SQL reader). A request profile
also exposed repeated release hashing when NiFi's Python 3.10 and the web
reader's Python 3.13 shared their Windows file-identity receipt. The release
cache is now separated by interpreter, matching the database cache policy;
file inventory, identity and content checks remain intact. Three focused checks
cover reuse across runtimes and rejection of changed files. No instant-response
or new-population claim follows from this cache repair.

## October 6 adjudication repair

W4 now completes a walk from the accepted automatic Ball Judgment/Decision/Rule
selection. The real retained 822834 PA 31 input selects Kirk's first-base award
without a physical pitch. Thirteen award-selection checks and nine targeted
worker checks pass. Future games use the same generic selector; NiFi's active
EG1 worker can revisit the previously `already-present` matching retained case.
Its five-triple targeted addition promoted on October 6 at 19:54 UTC. The
resulting dashboard population is still pending publication.
The existing compatibility reader preserves unaffected proof outcomes across
this scoped code change, without converting an older failed boundary check
into a successful one. This does not claim the other publication regressions
or all metric populations are resolved.

## Repair progress: October 6, 20:26 Eastern

NiFi's `pipeline/control/mlb-game/repair-status.json` at
`2026-10-07T00:26:55.581428Z` records 2,448 active promoted games, 244 pending
EG1 inventory games, 596 completed foul repairs and one failed foul case
(823013, PA 62, unresolved compound review association). All 2,172 history
inspections are current and all 755 selected history cases complete. The two
postseason replays and 823631's foul addition have also promoted.

These receipts did not update the dashboard by themselves. The October 8
scheduling fix removes EG1's unrelated admission preflight and permits bounded
dashboard publication between repairs while the legacy report stays deferred.
Required evidence and unresolved statuses remain intact. A new measured
publication is still needed before claiming improved player coverage.

## Latest measured SQL publication: October 6, 09:35 Eastern

Build `20261006T131936Z-dashboard-3a57d581cccb` published at 13:35:57 UTC.
Empty Games has **879 unresolved regular-season player-games**: 503 eligibility
and 376 classification gaps. The October 8 read of this publication's selected
2026 season locates those rows in 374 games and excludes 533 distinct players.
The HTTP dashboard exposes 281 Empty Games players,
five populated cards and zero complete populations. This regressed from 723
exclusions and 293 Empty Games players in the prior reported publication.

The retained morning snapshots prove the handoff failure: games 823660 and
823448 lost 55 and 46 previously complete player-game records after targeted
additions, with `B1_PROOF_MISSING_OR_STALE` and no current individual proof.
Games 822751 and 822835 now have admitted batting evidence and 102 complete
player-game records in SQL, but the same failure occurred in later repairs.
The affected data was not deleted; graph-wide proof identities and incomplete
check scheduling caused the serving regressions.

The earlier batch handoff was insufficient: it could add facts to twenty games
then check only ten, spend its turn on older backlog, or stop after one productive
check stage. The worker now finishes the existing checks for each named repaired
game before starting another repair under the same lease. It services published
eligibility gaps before a new repair batch. Five focused queue checks and
PowerShell syntax validation passed; live population recovery remains pending.
This does not repair unresolved attribution. W4 was subsequently accepted on
October 6 for the automatic-ball adjudication repair.

At the accompanying runtime observation, EG1 recorded 51 successful additions,
114 already-present selections, six reader-resolved cases and zero failed
executions. The user's October 6 optional-work pause remains in effect; it does
not change required game SHACL or the daily acquisition schedule.

## Earlier SQL publication: October 5, 15:37 Eastern

Build `20261005T191707Z-dashboard-80a3042f158d` published at 19:37:54 UTC,
using code `999145c`. Empty Games still has **736 unresolved regular-season
player-games**: 371 lack complete classification, 201 lack established
offensive eligibility, and 164 retain the obsolete official-PA refusal.
These are metric exclusions, not missing schedule games or a player census.
All 2,429 regular-season games remain present.

The increase from 639 includes 97 previously complete player-games in 822751
and 822835. Their successful additions changed the graph version, leaving
independently repaired batting/player evidence tied to the prior promotion.
The original retained batting censuses and participation inventories still
exist and pass source selection. Their current-graph checks are pending;
no old graph-bound proof has been relabeled current.

The source owner now gives the existing admission queue a bounded turn before
releasing the EG1 batch's shared lease to SQL. Published missing eligibility
takes priority, and newly processed games can enter without waiting for a SQL
snapshot. An available whole-game batting check precedes individual fallback.
Five focused checks and PowerShell syntax validation passed. This fixes the
handoff order, not the population result; NiFi owns execution and publication.

At the accompanying observation, EG1 had processed 64 games: **19 successful
additions, 44 already-present selections, one resolved by the reader, and zero
failed executions**. All three earlier failures (822846, 822751 and 822835)
have promoted. Already-present selections do not certify complete attribution.

NiFi build `20261005T195415Z-dashboard-a73583334cb7` was running in
`input-refresh`. The published snapshot above does not yet include the SQL
repairs below or the later eligibility handoff correction. No completed
population is claimed.

### Follow-up repair execution

The 19:14 UTC publication (`20261005T185419Z-dashboard-cc3eb37be34b`) has
639 unresolved player-games: 376 classification, 99 offensive eligibility,
and 164 retained legacy PA-population refusals. Targeted additions for
822751 and 822835 subsequently promoted; 822846 has since promoted as well,
closing all three recorded execution failures. Their downstream publication
is separate from those receipts.

The legacy 164 rows exposed a SQL migration defect: their partition keys were
advanced without replacing the obsolete PA-denominator refusal. The player
producer now reprojects those exact partitions from retained SQL inputs.
An independent runner-positive calculation also keeps a verified advance when
only another runner's attribution is unknown; 824134 PA 54 supplies a retained
example for player 677951. The exact calculation upgrade refreshes affected
progress inputs from SQL evidence, without SPARQL re-extraction or RML.
The source owner now runs bounded serial repair/check batches to reduce
starvation by long serving builds. Six focused SQL/calculation regressions,
two admission-queue checks, and PowerShell syntax validation passed.
These changes still require NiFi publication; none declares the excluded
populations complete.

Game 822688 PA 67 remains a precise attribution gap: the response labels the
PA a sacrifice fly with one RBI, but labels all three safe runner movements
`error`. The existing contact selector admits the batter's out only. Do not
claim its already-present repair receipt supplies the missing runner credit,
or infer a new attribution link from the PA label alone under EG1.

A further SQL-only correction preserves a known contact advance through a
complete, entirely safe history with a separately supported steal and an
unattributed safe step (822997 PA 2). The unknown step receives no credit;
the known steal remains a runner contribution. Branches, outs, missing history
members and a segment assigned to both channels still fail. Four focused
progress/migration checks pass; affected SQL inputs refresh through the same
incremental upgrade.

The [W4 review](../archive/design-records/mlb-game-automatic-ball-walk-award/README.md)
prepares the separate source-selector repair for automatic ball four. Game
822834 PA 31 already passes the automatic-count selector but its walk award
is omitted because the award selector insists on a physical final pitch.
The user accepted W4 on October 6 through the existing adjudication pattern;
implementation and targeted publication remain separate from that decision.

## Earlier October 5 measurements

Build `20261005T132720Z-dashboard-17f4e3356233` published at 13:52:17 UTC,
paired with SQL code `e773235`. The full-season HTTP response still has **5/19
populated cards and 0 complete populations**. Ranked players: Offensive Reach
1, Help Without Advancing 5, Empty Games 291, Scoring History Length 196 and
Run Contributors 9. The other fourteen have no qualified rankings.

The published SQL now has 293 unknown player-game PA counts across 147 games
and 254 players, down from 1,160 in the earlier snapshot. The previous queue,
retained-census and individual-reference changes have reached this publication.
They improve coverage but do not finish the required metric populations.

The user's current priority is to finish **Empty Games for all eligible
players** before returning to the other eighteen metrics. This publication
has 407 player-games excluded for classification and another 293 for unknown
PA counts. There are 662 players with at least one known official PA, 774
with only known zero counts, and 50 whose season eligibility remains unknown.
These categories describe the published evidence, not a final eligible census.

The next scoped repair checks positive eligibility separately in the existing
player SHACL owner. One unambiguous, fully verified ordinary PA establishes
eligibility without certifying the full-game PA total. Counts still require
complete applicable progress for a negative classification; rate denominators
remain withheld when their totals are unknown. NiFi prioritizes the affected
existing player proofs and reprojects changed SQL partitions. Six focused
eligibility, isolation, reuse and queue checks pass; these are pending runtime
results, not a claim of additional populated players.

The deployed overview adapter removes repeated per-player graph lists after
ranking, while the detail endpoint retains them. Measured full-season response
size fell from 5.52 MB to 1.14 MB. One first request took 6.38 seconds and the
following warm request took 1.28 seconds; Empty Games detail took 1.11 seconds
and returned exactly the same 291 ranked rows. The first-request performance
target is still open.

The remaining Empty Game diagnosis distinguishes actual attribution gaps
from a reader error. Game 822748 already retains an admitted, compatible
runner-resolution check against its exact current RDF, using a separately
retained source response. The reader now preserves and accepts that distinct
source provenance instead of requiring it to be the RML input. Changed RDF,
unknown implementations, negative checks and altered artifacts still fail.
Its 20 withheld Empty Game records await the owning SQL publication; no RDF
or source validation is rerun for this correction.

Read-only checks of current RDF confirm missing award attribution in 822774
PA 45 (walk) and 824147 PA 60 (HBP), matching the retained SQL bindings. Those
are graph coverage gaps, not a query join failure. Similarly, separately
recorded balk attribution was accepted as BK1 on October 5. The overall classification
exclusions overlap: 330 player-games involve unknown progress attribution,
44 involve unresolved consequence coalescence, and 29 involve unknown running
attribution. Four games retain unresolved runner-boundary census failures.
Two retained examples have null strikeout records followed by WP/PB and an
additional error advance beyond first, outside the currently reviewed
two-record nonmovement selector. These facts prevent declaring the metric
complete and must not be replaced with inferred zeroes or result-label credit.

Build `20261005T141801Z-dashboard-b67ca16201fc` retains the same 700 exclusions and has not consumed
the new eligibility proofs. [EG1](../archive/design-records/mlb-game-empty-game-completion/README.md)
pins those player-games across 455 games as a bounded candidate scope for
existing-pattern additions, using retained inputs first and named-game
acquisition only where needed. It was accepted on October 5; approval is not an execution result.

The query repair separates an event's existing interval/instants from its
optional timestamp values and keeps strike evidence tied to the particular
pitch record. Four focused extraction/migration checks pass; unchanged games
reuse their calculated SQL while affected games use the existing NiFi SPARQL
stage. The implementation is included in the measured SQL runtime above; its
remaining population exclusions still need diagnosis. RML and
authoritative RDF are unchanged. Continue the remaining audit in the
[active plan](../ROADMAP.md#1-complete-the-nineteen-metrics-execution-plan).

The independent PA checker also no longer treats inning/team run-total
diagnostics as failed batting counts. It retains those diagnostics for the
scoring-run owner and still requires every applicable B1 SHACL result. Existing
report evidence supports correcting 52 player records in 824295; 824807 remains
withheld in that publication for its PA inventory/incomplete-turn failures. Two focused
scope/retry checks pass. This is pending NiFi execution/publication, not another
increase in the measured counts above.

Per-PA boundary checks now consume the current checked B2 census for the same
graph before falling back to original promotion evidence. A recorded example,
824218, was retaining an obsolete PA 5 review failure despite its newer checked
census. The source handoff and bounded negative-result retry are repaired;
the seventh-inning replacement/history issues remain, and NiFi must run the
unchanged PA SHACL before any resulting contribution rows can publish.

The 824807 inventory failure has now been traced to an administrative advisory
that RML correctly excluded but the old batting census counted as a PA. The
player checker reuses the original, hash-bound mapping selection: 50 PAs,
rather than 51. Only the exact advisory discrepancy is resolved, with original
records retained and unchanged player SHACL still required. This is another
pending scoped check, not a published increase in player coverage.

## Historical publication: October 4, 23:30 Eastern

The published build is `20261005T031625Z-dashboard-5c27e45118a5`, using
`e75455c`, published October 5 at 03:30:39 UTC. It contains 2,444 active games;
the default 2026 regular season has all 2,429 expected games, a complete
schedule and all 2,429 verified rosters. The full-season HTTP check returns
**5/19 populated cards and 0 complete populations**. Ranked players: Offensive
Reach 1, Help Without Advancing 3, Empty Games 204, Scoring History Length 196,
and Run Contributors 9. The other fourteen have no rankings. Empty Games has
no appearance minimum; its incomplete records remain excluded separately.

The authorized RML repair backlog is clear: 754 selected histories complete,
no pending inspections and no recorded repair issues. That status is scoped
to the recorded repairs, not complete metric evidence. The SQL handoff and
schedule-publication problems below are resolved in this build.

Read-only SQL diagnosis identifies 1,160 unknown player-game PA counts across
236 games and 629 players. Of those, 789 records across 15 games and 433 players
have no individual admission in this publication. Their older NiFi checkpoints
say `retained-rdf-unavailable`; this is not a finding that authoritative RDF or
MLB facts are absent. The other 371 rows retain specific substitution, result,
player-conformance, PA-inventory or source-reconciliation failures.

| Published whole-game admission | Admitted | Withheld |
| --- | ---: | ---: |
| Official batting population | 2,192 | 237 |
| Runner resolutions | 2,420 | 9 |
| Runner boundaries | 1,196 | 1,233 |
| Pitch/count histories | 857 | 1,572 |
| Scoring runs | 2,427 | 2 |
| Defensive population | 0 | 2,429 |

These requirements are independent; missing/stale proof flags must be diagnosed
separately from actual graph omissions. Individual admissions can support a
player despite an unrelated whole-game failure. The reference-player table has
only one early recovery cutoff, not the required full-season references. Both
review-player integrations are still unfinished.

The complete execution order, exact first fifteen games, component owners,
dependencies and nineteen-card completion criteria are in the
[active repair plan](../ROADMAP.md#1-complete-the-nineteen-metrics-execution-plan).
Its October 5 update starts with auditing and, where necessary, rewriting the
SPARQL extraction and calculation queries against current RDF and accepted
definitions. It then follows each family through prepared SQL, publication,
HTTP and the live card/detail flow. Existing query output is not presumed
correct, and a populated card alone does not close its audit. This is planned
work; the dated publication counts above have not been remeasured by that update.
Older dated entries below preserve previous observations and implementation
history; they are not current retry instructions or current population counts.

## October 5 execution, awaiting a new SQL publication

The admission queue now prioritizes the fifteen games missing individual player
proofs, with bounded retries. The retained single-batter adapter accepts the
post-T1 census producer used by the season's promotions, while retaining exact
source/manifest identities, result-type compatibility and current B1 SHACL.
The diagnosed censuses for games 822760 and 824921 can reach that check. Neither
this code repair nor a submitted check is a newly admitted population.

The SQL reference builder now supports complete individual B1 populations when
a whole-game batting check is withheld. All rostered players and the complete
PA inventory must pass, and their identities must match the RDF roster. The
affected contribution/recovery inputs are prepared from retained RDF bindings
in SQL. Count, boundary, resolution and defense requirements remain mandatory.
The published snapshot contains one immediate candidate, 824302; this change
alone does not complete the season reference. Existing game calculations are
reused across deployment, and changed reference inputs invalidate only their
affected player partitions.

The selected-date query now applies the date restriction through the existing
coverage index before loading player aggregates. A direct September 16-27 SQL
comparison returned identical results for 159 games in 1.46 seconds versus
7.23 seconds for the warmed prior query; the earlier cold read took 23.29 seconds.
These are direct SQL-reader measurements, not a new live HTTP or browser claim.

The concrete [BK1 mapping review](../archive/design-records/mlb-game-balk-runner-attribution/README.md)
addresses separately recorded balk advances and was accepted on October 5.
The implementation joins the operative balk action to its exact runner rows,
validates the same links in source SHACL, and exposes the running attribution
through SPARQL. EG1 uses the existing NiFi additive worker for still-excluded,
inventoried player-games. Focused selection, query and SQL reuse regressions
pass; this does not yet establish a fully populated live Empty Games metric.
Other recorded work includes the interrupted-turn `other_out` admission case
and the stale per-PA boundary-census handoff described in the
[active plan](../ROADMAP.md). Those are open, not fixed by the reference change.

At the 04:25 UTC runtime check, the existing legacy report SQL job still held
the shared memory slot, so admission maintenance and Dashboard SQL deferred.
It was advancing, not failed. No parallel heavy worker or RDF rebuild was
started to bypass that limit. NiFi owns the queued checks and next publication;
the five-card baseline above remains the last verified dashboard outcome.

## Historical October 4, 22:46 Eastern handoff check

NiFi's repair observer reports `recordedWorkClear=true`: all 754 selected
history cases are complete, with no outstanding inspections, recorded repair
issues or active RML quarantines. This closes the recorded authorized repair
backlog; it does not establish complete populations for all nineteen metrics.
Existing successful SHACL results remain usable. Changed facts receive their
own source-owned validation; there is no blanket RDF rebuild or SHACL rerun.

Two execution defects delayed the next SQL publication. Admission maintenance
now resumes its old deferred checks before the routine sweep, using unchanged
evidence producers. The serving launch budget also accepts PowerShell's
seven-digit fractional timestamps on the installed Python 3.10 runtime.
Its existing release condition remains a fresh, clear NiFi repair report.

The published dashboard is still `20261004T225057Z-dashboard-04f2bc7b7e80`,
published at 19:05 Eastern, with 2,444 active games. Its full-season HTTP response
contains all 2,429 regular-season games and verified rosters, but **0/19 cards**
because its schedule evidence is incomplete. NiFi produced the repaired
schedule snapshot at 19:10, after that publication. The next incremental SQL
publication must import that snapshot and the later game evidence; the check
must not be bypassed or the old publication described as current.

A separate September 16ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ27 HTTP check covers 159 games with a complete schedule
and all 159 rosters. It returns **11/19 populated cards**, including 119 Offensive
Reach players, 140 Help Without Advancing players, 396 Empty Games counts,
246 Scoring History Length players and 170 Run Contributors players. Player
names and range-dependent participation minimums are present. Empty Games has
no appearance minimum and includes zero counts; its detail endpoint also works.
These are selected-range results, not full-season completion. Eight cards still
lack season reference products, defensive populations or review-player
integration. Custom-range preparation took 22.4 seconds in this check, so
instant arbitrary-range response is not established either.

Next: NiFi publishes prepared SQL from the existing RDF and current evidence,
then verify the default full season and its detail results against that build.
Browser automation was unavailable during this check; HTTP verification does
not substitute for a completed visual interaction check.

## Earlier offense implementation notes (October 1)

The user narrowed active work to offense on October 1. Prioritize batting
qualification, Offensive Reach, Help Without Advancing, Empty Games,
contribution and run construction. Defensive completion is not a prerequisite
for these independent offensive results.

The existing Q7 repair now covers 78 specifically inventoried additional games,
with 190 complete nonempty runner histories recoverable from retained source
reconciliation. This uses the September 30 narrow repair authorization and
three unchanged RML maps; it changes no ontology, mapping selector or semantic
freeze and acquires no source responses. The [worker and exact scope](../sources/mlb-game/pipeline/TARGETED-HISTORY-ADDITION.md)
preserve the unresolved empty histories and incomplete halves. NiFi completed
the first game, 822680, at 17:06 UTC on October 1: one history and six missing
triples. That is a verified graph addition, not yet a published season metric
improvement. The remaining inventory executes asynchronously in the existing
MLB Game group.

The player projection also spread an ambiguous batter's uncertainty across the
entire game roster. It now keeps that uncertainty with all candidate batters and
runners identified by the retained RDF query rows. It assigns no batting credit;
missing participant bindings retain the previous fallback, and Empty Game
classification still requires the admitted runner census and the player's
official PA participation. A read-only comparison of 20 affected regular-season
games resolves 81 wrongly withheld Empty Game records, sufficient to complete
20 additional season player counts in that captured working snapshot. These are
calculated improvements, not yet verified live counts. NiFi updates the affected
player products from stored SQL evidence and reuses unaffected game products.
Four focused checks cover participant isolation, missing evidence, incremental
reuse, and exclusion of a genuinely incomplete selected-range player record.

One admission handoff defect is repaired: individual player checks previously
reused the original B1 source census even after the retained-batting stage had
reconciled its substitution errors. Where another player's graph failure still
withheld the whole game, those stale source errors continued excluding hitters.
The published snapshot has 18 such player-game exclusions with otherwise clean
individual graph checks. NiFi now feeds the existing reconciled census into
the unchanged player SHACL, records the source/proof hashes, and prioritizes
those games. It retains unrelated failures and reuses completed checks. This
changes neither RDF nor RML; the 18 are repair candidates, not a claim of newly
published or fully qualified season players.

Scoring History Length also confused multiple batter bindings in a substituted
PA with conflicting runner states. Depth now uses the supported runner origin
and endpoint, independently of batter attribution; Run Contributors retains its
attribution requirement. Read-only recalculation of the affected stored SQL
evidence resolves all six such scoring histories in games 823632, 823927,
824374 and 824642 (depths 4, 4, 4, 4, 4 and 2). NiFi's incremental SQL upgrade
recalculates only the affected depth results, then their player/range products.
It preserves other metrics and does not query or rebuild RDF. Live publication
must still be verified separately from those six calculated results.

## Earlier publication history (October 1 and September 30)

The October 1 16:34 UTC publication (`20261001T160907Z-dashboard-b3619893bfc3`)
confirmed that the corpus-change publication starvation was repaired. Its HTTP
check exposed a separate timing defect: games 823589 and 823648 had been read
before their post-addition roster checks finished, making all 19 cards
unavailable through `COMPLETE_PARTICIPATION`. Both current roster checks already
pass. The builder now rereads only initially missing roster admissions before
preparing player products and preserves an existing roster-complete publication
if a candidate would suppress the dashboard for that reason. This does not
admit missing evidence or rerun ingestion. Four focused checks cover late
admission arrival, retention and resume, captured-source publication and
independent player-proof updates.
The retained `20260930T162149Z-dashboard-5d417d3bf58b` snapshot was restored after
checking its immutable database and paired reader. The follow-up live HTTP
request again returns all 2,429 verified rosters and five populated cards:
Offensive Reach 1, Help Without Advancing 5, Empty Games 266, Scoring History
Length 17 and Run Contributors 1. The newer incremental build continues;
restoring service does not close the remaining metric coverage gaps.
The older in-flight `504cd7e` build published at 17:03 UTC with the same race
in different games, 823682 and 823668, before it contained the roster handoff
repair. Its pointer was likewise restored to the verified September 30 build.
The next build contains the repaired handoff and publication retention logic.

October 1 publication diagnosis: NiFi's 14:42 UTC and 15:14 UTC builds completed
all 2,917 stored game products and their season products, but both refused
publication because later graph promotions changed the global corpus hash.
The second build had 55 admission updates and five calculation updates. Thus
the old live pointer did not establish that these repairs had failed. The SQL
builder now fences each new graph read with the existing game writer lock,
rejects changed promotions and unfinished transactions at that read, and
publishes the validated captured inventory. Later promotions trigger the next
incremental update. No source validation, eligibility rule or metric completeness
requirement is removed. Five focused checks cover source drift, crash recovery,
incremental SQL reuse and mutual exclusion with the actual Windows NiFi lock.

October 1: the full-season HTTP response from
`20260930T162149Z-dashboard-5d417d3bf58b` has **5/19 populated cards**, restoring
Offensive Reach after the roster fix. All 2,429 regular-season games remain
present. Before today's presentation correction, Empty Games displayed 31
players although SQL contains 266 complete eligible player counts. The
[October 1 decision](../archive/design-records/count-leaderboard-minimums-2026-10-01/README.md)
removes appearance minimums from counts, including zero totals; rates and
averages retain their minimums. Dashboard cards and details share that rule.
After web deployment, both live endpoints return the same **266 Empty Games
players**, with `belowMinimum=0` and no PA or observation minimum. The remaining
446 incomplete player records are disclosed separately; 774 additional rostered
players have no eligible game observations, leaving 266 complete applicable
counts from the 1,486-player roster population.

The low population of rate leaderboards is primarily a coverage problem:
134 players already have at least 502 recorded PA, but 133 have one or more
incomplete Offensive Reach game records. Across all players, 476 have a
progress-evidence exclusion and 258 have an official-PA exclusion; these sets
overlap. These are missing-data exclusions, not failures to reach the PA minimum.

October 1 coverage diagnosis of the same published full-season SQL:

| Whole-game check | Admitted | Withheld or stale |
| --- | ---: | ---: |
| Official batting population | 2,281 | 148 |
| Runner resolutions | 2,421 | 8 |
| Pitch/count history | 413 | 2,016 |
| Runner boundaries | 506 | 1,923 |
| Scoring runs | 2,427 | 2 |
| Complete defensive population | 0 | 2,429 |

These are separate requirements, not one global resolved-game flag. In
particular, 1,540 boundary results and 2,391 defensive results report missing
or stale proofs; that does not establish absent MLB source evidence. Individual
PA/player checks can still support results where a whole-game check is withheld.
Offensive Reach's progress exclusions affect 1,227 regular-season games. The
stored diagnostics concentrate on unresolved contribution attribution and
incomplete same-play runner paths, rather than inadequate player participation.
A bounded 253-record RDF diagnostic found ordinary hit/award links missing
alongside error, balk and independent-advance cases; it was not a census and
must not be extrapolated into population totals or used as metric input.

The D1 additive worker crashed on legacy promotions without a previous
`defensiveAdmission` field. Commit `f821361` repairs that bookkeeping while
retaining current-census SHACL and every unrelated admission check. NiFi
subsequently completed games 822864 and 822918, adding 202 and 240 triples
respectively. These additions are not a claim of complete defensive populations
or newly published SQL results. The separate [counted-foul prefix fix](../archive/design-records/mlb-game-counted-foul-completion/prefix-repair-2026-10-01.md)
selects all four recorded missing strikes in the first blocked game, 822678,
and passes its focused checks, but its publication is pending the specific
hash-update approval requested after automatic approval review rejected it.

Historical September 30 check: **4/19 populated cards**, with all
2,429 regular-season games and their rosters present. Qualified players:
Help Without Advancing 4, Empty Games 23, Scoring History Length 17 and Run
Contributors 1. There are no complete league populations yet. The published
build is `20260930T132608Z-dashboard-df2d3cf08485`, using source commit `97d3e89`.

This is down from the 10:27 Eastern check's five cards. The earlier build
`20260929T231614Z-dashboard-ad4d4593c34f` had one qualified Offensive Reach
player, 678662. The new snapshot excludes that player because the K1 games
824301 and 824302 lacked refreshed individual PA checks at its input capture.
824301's current check already admits that player. In 824302, the newer repair
response had a different roster from the originally ingested source, so using
it as the whole roster witness excluded every player. The repair below restores
the original retained census as the witness, projecting only K1's accepted
compound-result expectation and rerunning existing SHACL. Publication of that
repair is still pending. The September 29 table is historical.

Published engineering repairs on September 30:

- Retained source censuses can drive the owning SHACL checks against existing
  promoted RDF after raw inputs and local exports are retired. Neither graph
  rebuilding nor source reacquisition is part of this refresh. Windows sidecar
  paths use one digest of both input identities to remain below MAX_PATH.
- **Defensive Acts** counts distinct supported acts, including overlap, and
  supplies PAQ-2.1's third comparison. The SQL migration recalculates these
  products from stored bindings while preserving unrelated game results.
- The accepted D1 named groundout pattern is implemented. NiFi completed its
  first additive repair, game 822693, with 208 new triples and no removed
  triples. The complete defensive population remains unresolved.
- Individually admitted PA runner resolutions now support that PA's
  contribution even when another resolution in the game is unresolved. The
  player projection updates affected SQL partitions without graph queries.
- K1 player checks now retain the original source roster and official PA
  census, with an explicitly recorded projection of the accepted compound
  result type. They do not substitute a later response's roster. Successful
  prior checks remain reusable; failed later-response roster checks receive
  a bounded refresh, prioritized before general runner-resolution maintenance.
- NiFi's [counted-foul repair](../sources/mlb-game/review/counted-foul-repair-2026-09-30.md)
  is enabled. It selects exact missing second-foul strikes from retained
  terminal reports and uses only five existing maps, starting with game 822678.
  Its focused RMLMapper test passed; deployment is not a live completion claim.

The two review integrations remain source-contract work. Rechecked against
[MLB's ABS definitions](https://baseballsavant.mlb.com/abs-metrics-documentation)
on September 30: legal challenge opportunities depend on an adverse called
pitch, available challenges and operational ABS, excluding position-player
pitching. Final counters alone cannot establish availability at every prior
decision. Existing pitch-subject extraction is therefore insufficient to admit
the complete separate review denominators; it is not evidence that the MLB
provider lacks those facts. Keep source and RDF coverage debt explicit.

Read-only selected-range checks on September 29, 2026:

| Surface | Recorded result |
| --- | --- |
| Published dashboard | `20260929T192606Z-dashboard-71b422a5da3e`, published September 29 at 16:02 Eastern, 2,917 games; paired release from `1d6a720` |
| Week selection (prior 11:16 publication) | September 21-27: all 90 expected regular-season games |
| Week player leaderboards (prior 11:16 publication) | **11/19 populated**, with names, selected-period aggregates, automatic minimums and disclosed exclusions; `ready=false` |
| Newly populated cards | Plate Appearance Contribution (20 qualified players), Runner Out Rate (19), Runner Loss per PA (19), Scoring Opportunity Lost (20) |
| Other populated cards | Offensive Reach (122), Help Without Advancing (122), Empty Games (142), Empty Game Damage (58, up from 6), Contribution Mix (2), Scoring History Length (163) and Run Contributors (130) |
| Expanded details | Scoring History Length has 163 named players for September 21-27, with Trea Turner and Jake Bauers among the leaders at an average of 4; 48 incomplete player records are explicitly excluded. The prior publication's full card/detail comparison matched all 163 rows. |
| Month selection | August 29-September 27: the live HTTP response succeeds in 7.86 seconds with **6/19 populated**. |
| Season selection | Prepared SQL covers all 2,429 expected regular-season games and verified rosters. The default full-season HTTP request now succeeds, initially in 8.23 seconds (1.72 seconds in the reader). **2/19 populated**: Empty Games (6 qualified players) and Scoring History Length (1). Loading works; the other 17 cards still lack qualified complete records. |
| Current detail and custom week checks | Full-season Scoring History Length detail succeeds in 2.60 seconds and matches Will Smith's dashboard value of 14/5. September 21-27 succeeds in 3.06 seconds with **11/19 populated**. |
| Season leader | Scoring History Length returns Will Smith at **14/5**, averaging 35 complete scoring histories; the automatic minimum is 33 runs. The dashboard and previously checked detail agree. |
| Latest full-season HTTP check | 4.48 seconds, all 2,429 expected games and verified rosters; **2/19 qualified cards**, `ready=false`. This publication predates the Help and Contribution Mix repairs and R1 additions. |
| Recent-game coverage | All 130 September 17-26 catch-up games are in SQL, including 823087 |

The prior full-season HTTP check returned 503 after 30 seconds. Its first pass
visited 1,656,447 metric rows, and its second pass read 523,359 aggregates,
including many zero-observation records. A player-by-all-games join amplified
that cost. The corrected range reader reduces coverage in SQL and uses one
membership-filtered aggregate scan. More importantly, NiFi now prepares each
season's default complete-range response before publication. Matching dashboard
and expanded-detail requests read that prepared result; arbitrary ranges retain
exact range aggregation. The cache is bound to the publication's input set and
exact reader/player code. It never fills unavailable metrics or alters minimums.
Focused checks preserve every metric's results and missing-game exclusions,
exercise dashboard/detail reuse without a range scan, reject stale publication
reuse, and preserve incremental game calculations. The 15:25 publication now
serves the default full-season response successfully from prepared SQL.

A manually selected March 25-September 27 range still hit the 30-second deadline
on that publication. Diagnosis found the production SQLite planner nesting all
7,773 eligible metric/player pairs under each of 2,429 games. The corrected
reader forces the existing player index first; its live read-only diagnostic
returned the same 10,055 aggregate rows in 8.66 seconds. Three focused comparisons
pass on the actual dashboard runtime. This custom-range correction awaits NiFi
reader deployment; the live default-season success does not certify it yet.
The next publisher also explicitly limits its integrity pragmas to the prepared
snapshot, avoiding an unintended scan of the attached working store. Neither
repair changes RML, RDF, metric meanings or qualification requirements.

The healthy SQL service and unavailable player populations are separate facts.
The current pointer is `state/serving/dashboard-current.json`; the independent
builder records progress in `state/serving/dashboard/progress.json`. Read those
owner records for a later state. Do not infer publication from a submitted job,
a source graph count or a successful component test.

The earlier 13:19 publication reused all 2,917 game calculations and refreshed
the affected player products. The seven previously
unverified rosters (824295, 823648, 823682, 823523, 824807, 823589 and 823668)
are now verified in published SQL. Several player/PA checks still fail; a complete
roster does not admit those players' metric records. Independent PA admission,
the compact snapshot, per-player damage isolation and the grouped reader are
live. Later reference-product changes still require their own NiFi publication;
do not infer their deployment from these results.

## Implemented repairs and retained component evidence

- Contribution Mix no longer excludes every player because one completed PA
  has an unresolved running episode. With an admitted full resolution census,
  uncertainty stays with that PA's batter and actual runners. Unknown identities
  retain the whole-roster fallback, and the affected people's channel counts
  remain withheld. Existing SQL contains 1,247 games with this broad exclusion.
  A read-only calculation for game 822679 repairs 52 player/game records,
  including Francisco Lindor's exact channel counts **[3, 1, 1]** and one
  independent running episode. This is a component result pending NiFi's next
  player projection, not a full-season qualification claim. Four focused
  regressions preserve affected-player exclusions, admission requirements,
  existing Help behavior and unchanged-partition reuse.

- The [R1 review](../archive/design-records/mlb-game-runner-pattern-completion/README.md)
  identifies 26 games and 2,023 candidate PAs whose existing SQL diagnostics
  show missing runner-pattern facts. Each game has a retained source input,
  pinned in the review inventory. R1 requests only absent facts from unchanged,
  already accepted runner mappings, with the existing RDF preserved. The user explicitly
  accepted R1 on September 29; this is not yet an executed repair or a new
  population count. W2 was
  limited to W1's intentional walks; it did not authorize these ordinary runner
  rows. K1's compound strikeout case remains a separate decision. SQL repairs
  over supported facts continue independently.
  The implemented source-owned R1 worker now reuses 27 unchanged maps and the
  existing additive transaction. Seven focused regressions pass; a read-only
  selection of the retained 823200 witness supplies 125 episodes and 19
  supported personal histories. NiFi must complete that first game before
  widening to the remaining 25. NiFi subsequently completed **10/26 games**,
  adding **11,588 triples**, with no failed terminal records at the check.
  The first game preserved all 37,640 base triples and added 1,420. The worker
  remains active; affected SQL publication is pending. These promotion counts
  do not change the last verified dashboard population reported above.

- Help Without Advancing no longer requires every other runner's contribution
  to be known when its binary answer is already certain. NiFi reuses the same
  progress reducer on complete per-runner segments, retaining B1 and full/scoped
  PA resolution admission. Known batter progress excludes that PA from Help's
  denominator; known teammate help with a known nonadvancing batter supplies a
  positive observation. Unknown eligibility remains withheld. This also permits
  certain non-empty classifications while leaving reach and TFS incomplete.
  The retained SQL case 823580 / PA 55 now gives Daulton Varsho a complete season
  Help average of **7/184** (14/368), with 526 official PAs and no missing Help
  games. Four focused checks cover the exact denominator, unresolved negatives,
  admission rejection, unchanged-partition reuse and publication round trips.
  The new player projection awaits NiFi; it does not yet change the live count
  of two qualified season cards. No source acquisition or RDF change is needed.

- The existing runner-resolution checks can now isolate individual PAs when a
  game's full census fails graph conformance. NiFi reads matching retained
  censuses and the existing game graph; the source-owned SHACL still checks
  every resolution, participant, outcome and endpoint in each admitted PA.
  The player projection uses this only for supported batting-progress averages
  and certain non-empty classification (including ineligibility for Empty Game
  Damage). Unknown PAs, TFS inputs and complete contribution channels remain
  separately constrained. Focused checks cover wrong runners, unexpected
  resolutions, empty/missing PAs, unknown source issues, exact player values,
  unchanged-partition reuse and incremental SQL publication without game
  recalculation. Runtime coverage must be read from NiFi's subsequent receipts
  and SQL publication; component checks are not populated-card counts.
  September 29 runtime receipts now admit 459 PAs across games 823712, 823805,
  824613, 823332, 823448 and 823087, leaving one failed PA in each game withheld.
  These are source-owned checks over unchanged RDF. The 13:19 SQL publication
  includes the earlier scoped receipts; the season still has only two qualified cards. Other games remain wholly withheld. For example,
  a read of game 822864's PA 0 confirmed its promoted Baserunning Act lacks
  the required agent assertion and its Runner Resolution Episode is absent.
  Its resolution has an existing runner participant; that does not supply the
  full admitted pattern. W1's PA 54 award repair alone would not supply these
  other missing facts. Game 824807 separately retains source reconciliation
  failures. Repeating SQL preparation cannot add either missing RDF assertions
  or missing source evidence, and none of these receipts certify all 19 cards.
- The September 29 11:56 Eastern publication (`20260929T151652Z-dashboard-fa3a211216a7`)
  still has **1/19** populated season cards. Its full-season HTTP request succeeds
  but took 29.19 seconds (26.22 in the adapter). That build reused all 2,917 game
  calculations and prepared 228 player partitions; it predates the fixes below.
  Publication alone consumed 17.4 minutes. The next reader snapshot now omits
  intermediate calculation tables retained in the working database and adds a
  covering completeness index. Aggregate JSON is read only for complete range
  records. Four focused comparisons preserve values, exclusions, all metric
  detail responses and compatibility with older snapshots. These publication
  and reader changes await NiFi deployment; no live speedup is claimed yet.
- The single-batter B1 repair now recognizes the exact pre-T1 context version.
  A September 29 census found 133 season games with replacement-only failures
  produced by that version. The omitted version previously prevented their
  retained evidence from reaching the existing graph/SHACL check. This is a
  repair candidate count, not 133 admissions or populated cards. Earlier
  completed repairs remain readable with their original status and fingerprint.
  Six focused checks pass, including the historical participation-code
  comparison, unchanged B1 shapes and rejection of conflicting evidence.
  NiFi owns the bounded checks and subsequent SQL publication.
- Full season is now the dashboard default, including invalid or retired URL
  presets; explicitly selected weeks, months and valid custom ranges remain
  supported. The served HTML and script match this change. Admission Evidence
  now orders missing latest-season rosters first, then unverified individual
  batting checks, then other season work. It uses the same admission constraints.
- Offensive Reach and Help Without Advancing no longer require runner-resolution
  evidence for a player with a verified zero-PA game. That game contributes zero
  observations, while unknown PA counts remain withheld. NiFi migrates only the
  affected prepared SQL rows when inputs match; no RDF query or game calculation
  is required. The last published season contains 993 affected records per metric
  across 31 games (529 distinct players). A read-only impact check found no new
  complete season batting records from this repair alone: other exclusions remain.
  This SQL correction awaits normal publication.
- The four percentile metrics now have NiFi-prepared exact player/game totals
  and counts for each complete historical reference. Range reads combine those
  products without decoding PA histories or recomputing ranks. Focused comparison
  against the existing reducers covers all four metrics, selected start dates,
  cutoffs and known ineligible observations. This does not admit missing reference
  populations; the new SQL product still awaits its normal NiFi publication.
- Player coverage displays verified game participation without inventing zero
  PA/run totals when the compact response does not include them. Populated cards
  with exclusions remain visible under Coverage gaps and explain those exclusions
  in their detail view. Known zero counts remain zero; missing counts stay absent.
- Empty Game Damage now isolates unrelated running uncertainty for games with
  independent PA admission and an admitted complete runner population. A focused
  regression retains a player's exact 1/4 damage while another runner's turn is
  unresolved; an own interrupted turn, unknown runner or missing census still
  withholds it. Unchanged game calculations and unaffected player products are
  reused. The published weekly leaderboard now has 58 qualified players.
- Publication checks SQL integrity on the prepared reader snapshot once,
  avoiding a second full scan of the larger working store. Progress records
  distinguish the final source check, snapshot copy and digest.
- Empty Game and Contribution Mix preparation now compares the official PA
  census within the independently admitted player population. Another batter's
  failed B1 check does not block that census. Possible running contributions
  from unresolved PAs still withhold any player they may affect.
- Publication excludes retained raw bindings and duplicated game-result blobs
  from the reader snapshot, preserving them in NiFi's existing working SQL.
  The component check preserves dashboard and expanded-detail responses.

- Independent C1/C2 checks now isolate a failed PA boundary while preserving
  its entire dependent half-inning history requirement. The SQL player producer
  uses admitted PAs through the existing exact contribution calculator. A focused
  regression recovers a player contribution while preserving every stored game
  calculation and making no RDF query. This is component evidence; live card
  coverage must be read from a subsequent published dashboard.

- The page defaults to the full latest loaded season and preserves explicitly
  selected week, month and valid custom date ranges;
  it no longer offers a latest-day preset or a single-day example as its entry
  point. The API continues accepting explicit one-day requests for compatibility.
- The analytical timestamp reader accepts Jena's shortened fractional seconds
  on Python 3.10. For example, `.55` and `.550` denote the same instant, but the
  previous parser rejected `.55`. The corrected reader recovers all 73 official
  PA count histories in retained SQL game 822841 using its existing admissions,
  including its three admitted zero-pitch walks. This is component evidence,
  not a claim that selected-period or season-wide leaderboards are populated.
- Database verification receipts are separated by Python runtime as well as
  immutable database digest. Windows reports different device/ctime values to
  NiFi's Python 3.10 and Explorer's Python 3.13. Sharing a receipt caused them
  to invalidate each other and rehash the 8.75 GB dashboard file. Each runtime
  retains all identity and digest checks; it verifies once and reuses its own
  receipt while that exact file is unchanged. Dashboard publication also tracks
  reader-code changes independently of metric calculation fingerprints.
- Exact compatible-proof reuse separates unrelated context-code changes from
  actual proof changes. It retains original statuses and fingerprints; prior
  withheld proofs are not promoted to admitted by compatibility alone.
- NiFi refreshed all four latest-day B1 failures (823004, 823655, 823979, 824140)
  from retained single-batter participation evidence through the unchanged B1
  SHACL. All 15 selected-day games now have usable official-PA admissions.
- [Q7](../archive/design-records/mlb-game-zero-episode-history-isolation/README.md)
  completed at 17:05 Eastern. Game 822846 gained four histories / 26 triples
  (promotion `c13a55c7232c413ead2f9376401530cd`); game 824467 gained three histories /
  23 triples (promotion `c01906024ee84e54bbf23e37d7c42410`). Both passed source SHACL
  and query-index equivalence and emitted promotion events. The two omitted
  scoring-history links are repaired. Zero-episode runners and other incomplete
  half-innings stay withheld. The temporary repair timer is stopped.
- Contribution reduction handles complete multi-segment paths with independent
  advances kept separate. All 86 official PAs in the retained game 823979
  component check calculate; exact arithmetic is reused across identical
  numerical cases without caching player identity or admission decisions.
- Binary batting progress and per-player Empty Game certainty no longer depend
  on unrelated unknown running ownership. The retained September 16 component
  check resolved progress in 7/15 games and Empty Games in 13/15 games. Those
  component counts precede Q7's graph additions and are not a new live SQL claim.
- Dashboard SQL retains reusable game products, prepared names and historical
  reference ranks. Admission-only bookkeeping preserves unchanged calculations;
  source drift retains committed work for the next NiFi tick.
- The September 28 complete-player range decision is
  [accepted](../archive/design-records/player-metric-presentation-2026-09-15/complete-player-ranges-2026-09-28.md).
  NiFi prepares exact player/game aggregates. A gap excludes the player's
  entire selected-range record for that metric; it does not shorten their
  period or average only their known plays. Cards disclose exclusions and
  retain the automatic participation minimums. Season percentiles still
  require their complete reference populations. The published SQL now includes
  these products; the dated results above distinguish the available week from
  the blocked month and season.
- Game 823087 promoted successfully at 11:16 Eastern on September 28 after
  the expected runner-record count was aligned with the existing RML selection.
  Its 114 raw rows include one null placeholder that the mapping does not select;
  the 113 selected records passed the existing checks. NiFi retried only this
  retained failed input. No mapping, ontology or corpus rebuild was needed.
- The retained B1 repair now recognizes the accepted Q7 context version.
  Its missing version entry previously prevented matching single-batter
  censuses from reaching the unchanged B1 SHACL. All ten recent matching games
  subsequently passed that validation in NiFi: 822760, 823165, 823411, 823733,
  824059, 824223, 824543, 824709, 824787 and 824948. Their source-owned admission
  records report `battingStatus=admitted`. Other failed censuses remain withheld;
  an applicable context version alone never establishes admission.
- Player-name extraction now binds only the selected graph in `VALUES` and
  discovers players from its label triples. The previous `(graph, UNDEF)`
  form returned zero names in deployed Jena; the corrected query returned 52
  names in game 822756. NiFi refreshes only the display product. The reader
  attaches names to player records using their selected game graphs, withholding
  conflicting names and avoiding repeated per-game labels in season responses.
  The published release above includes the corrected names.
- Player-range preparation is restricted to the dashboard's selectable
  regular-season and All-Star game sets. An unrelated exhibition roster with
  both club and national-team exposures had aborted the first full preparation
  at game 831427. Exhibition RDF and its existing derived game products are
  retained; those games do not participate in this dashboard's player products.
- The dashboard's pre-build quiet window no longer waits for admission
  maintenance to stop. Minute-by-minute retained B1 receipts had continually
  reset its 60-second timer after the failed build. Receipts still trigger input
  refreshes; only RDF promotion and independent schedule events reset that
  short wait. The October 1 repair above replaces the final global source-change
  veto with per-game read locks and captured-version publication.
- NiFi recorded a transient Windows access denial replacing `progress.json`
  on the next attempt. Atomic serving metadata writes now retry short-lived
  sharing errors while preserving the previous complete file. Persistent
  failures still stop the operation. The diagnostic file watcher was stopped.

The complete earlier diagnosis and dated build history are retained in the
[September 23 history](../archive/operational-history/2026-09-23/METRIC-READINESS.md).
The [operational delivery record](../infra/OPERATIONS-IMPROVEMENTS.md) describes
worker ownership; [build reuse](BUILD-REUSE.md) describes invalidation.

## Remaining work after the September 29 selected-range check

The 15:00 Eastern live full-season request still timed out after 30 seconds;
the 14:03 SQL publication remained current. Its replacement was refreshing
inputs. The source snapshot alone took 597 seconds. A bounded inventory profile
found most sampled time in file opens, and the in-process hash cache reopened
even unchanged artifacts, discarded all entries when full, and did not survive
the next NiFi invocation. The SQL owner now retains those byte hashes with the
existing file-identity checks and bounded individual eviction. Focused tests
cover reuse, replacement, deletion, invalid caches and concurrent promotion.
This is a build-time optimization awaiting deployment, not evidence of a new
publication, faster live response or additional populated cards.

The admission worker's fallback previously depended on a retired local RDF
export even when a retained quarantined response and the promoted graph were
available. Its independent six-profile graph check was reached only as part of
the individual batting check. These are now separate execution paths: the
existing profiles can read the existing graph without repeating the batting
check, acquisition, RML or promotion. A September 29 diagnosis found 38 deferred
games with retained raw witnesses; this is a repair-candidate count, not 38
admissions. A spot check confirmed unchecked count/boundary/defense profiles in
822753 and 823302, while 822918 already had explicit withheld independent checks
that must not be retried as missing evidence. Focused regressions preserve
withheld outcomes, the separate source identities and the final promotion check.
NiFi exercised this path for 822753 at 14:44 Eastern: count, boundary and defense
remain explicitly withheld by their existing constraints. The retired export
no longer prevents that diagnosis; it did not supply missing facts. SQL consumes
the resulting receipts on its next update.

The same worker also prematurely treated a successful single stage as completion
of the entire game. A `refreshed` result now continues on the next bounded tick,
allowing batting, independent profile and individual-PA checks to finish in
dependency order. Completed checks are reused. The two-failure retry allowance
counts actual failures rather than memory deferrals or successful stages, and
resets for a newer promotion. Focused regressions exercise the complete handoff,
final quiescence, memory deferral and retry limits without running ingestion.

1. The four retained September 17 retries for 822848, 822854, 822936 and 823338
   completed and are in the 05:35 publication. Do not queue them again. All four
   have admitted run censuses; 822936 also has admitted B1. The other three
   retain their precise within-turn replacement issues.
2. The September 29 repair separates existing B1/E1 roster checks and individual
   B1 player checks from whole-game admissions. NiFi's existing Admission Evidence
   worker prioritizes missing rosters and unverified individual batting checks
   across the full latest season, ahead of already checked games. It reads
   retained censuses or quarantined inputs and validates the **existing graph**.
   A later source response retains a distinct validation hash; it never becomes
   the promotion's original input. Original admissions stay unchanged.
   Dashboard SQL updates only affected player projections; unchanged game
   evidence, kernels and player aggregates are reused. A focused integration
   regression rejects any attempt to re-extract RDF or rerun game calculations.
   The first runtime check for 822864 verified its roster, PA inventory and all
   53 rostered players. Its receipt initially exceeded Windows MAX_PATH; the
   output filename is now shortened. This is component evidence, not a claim
   that all 28 games or a new selected-season leaderboard have published.
   For retained raw witnesses, that same bounded graph read also runs the six
   unchanged source admission profiles in one Jena session. Each records the
   original graph/input identity separately from the validation export and
   response. The existing-graph B1 check for 822864 is admitted; its run and
   runner-resolution checks fail graph conformance, and its count/boundary
   checks still identify actual gaps (including PA 54's nonpitch count event).
   Missing old proof files and absent current graph facts are distinct outcomes.
3. Continue contribution/Empty Game attribution diagnosis. The retained component
   check left player 681508 in game 822846 (PA 37) and player 670770 in game 824467
   (PA 65) uncertain. Reassess the updated promoted facts before proposing another
   source addition.
4. Resolve the count, PA-boundary, defensive and review populations below.
   These independent gaps do not authorize a corpus rebuild. Percentile cards
   still need the complete reference season; the sole saved Recovery reference
   has only 34 observations at an early cutoff and cannot rank the full season.

The full-season priority diagnosis of the 11:16 publication found 274 games with
withheld whole-game B1: 95 already had individual player checks, one had a failed
PA inventory, and 178 had no individual check in that published SQL. Of those
178, 108 reported missing or stale B1 proof; the rest include actual graph,
replacement, result and PA-count issues. These are publication-time counts, not
a claim that NiFi has not subsequently checked them. The source-owned worker
continues independently, and prepared SQL catches up at its next publication.

The user's September 29 instruction explicitly prohibits rebuilding the database.
This repair does not acquire API responses, run RML, replace game graphs, clear
SQL or recalculate unchanged games. The existing SQL owner updates the retained
working database and publishes its normal immutable snapshot. Updating a derived
player record does not authorize a source rebuild.

Individual batting admission does not certify another metric's missing facts.
Contribution still needs the affected runner boundaries and ownership; defensive
averages need the full relevant act/agent population. Defensive Acts counts
distinct acts, including overlap; it does not require chronological order.
The existing D1 contract admits selected performances, not all performances on
every contact play. Review player rates still need a reconciled mechanism,
affected-player census and (for dependence) eligible unreviewed outcomes. The
retained diagnostic review inventory is not that graph contract. These gaps
cannot be closed by converting unknowns to zero or by using a smaller percentile
reference. Any required RDF addition must be separately scoped to the missing
facts and reviewed under the existing RML/identity rules.

### Specific remaining batting, count and review evidence

The September 21-27 B1 conformance failures for games 823327 / PA 46,
823489 / PA 6, 824301 / PA 40, 824302 / PA 17 and 824866 / PA 42 share one
precise mismatch: the retained source census expects `StrikeoutProcess` for
`strikeout_double_play`, while the promoted result is typed only as
`BaseballInstitutionalProcess`. The existing B1 reports reject the result
membership and affected player's PA count. This is mapping coverage debt;
there is source evidence. It is not repaired by inventing a statistical PA
in SQL or typing a composite whole from one of its parts. Other interrupted
turns in those games remain distinct from official completed PAs.

The accepted [K1 repair](../archive/design-records/mlb-game-strikeout-double-play/README.md)
proposes the existing Double Play classification of the combined result with
its two existing Out Processes as process parts. The 823327 / PA 46 graph
already contains both out identities. K1 requests only the five named source
responses and selected additive RML facts because those raw inputs are retired.
The September 30 narrow-repair approval and targeted-acquisition answer authorize
implementation. The K1 selector, one-map RML delta, existing-referent SHACL,
five-game NiFi worker and corrected B1 Double Play expectation are implemented.
Four focused scope/identity checks and two retained-proof compatibility checks
pass. Unrelated completed evidence retains its original outcomes and producer
identities. Live graph additions and subsequent dashboard population are separate
delivery steps; these checks alone do not populate a card.

These retained pitch-count censuses reconcile without source issues. Their
Jena reports identify absent counted-foul Strike Processes:

| Game / PA | Pitch ID | Retained mapping-selection reason |
| --- | --- | --- |
| 822680 / 63 | `a98ede81-c34b-323d-a4bf-c1979d65bcdb` | `SUBSTITUTION_IN_PREFIX` |
| 822763 / 21 | `e1662ba6-37c2-3a1a-8f0d-263c00618234` | `UNEXPLAINED_COUNTER_TRANSITION` |
| 824140 / 0 | `b0dc5b87-ff42-3aab-978a-1f0ca7158498` | `UNEXPLAINED_COUNTER_TRANSITION` |
| 824140 / 58 | `8959d67e-434d-377b-a830-d61ff751ea7b` | `SUBSTITUTION_IN_PREFIX` |

M3/M4 admits specific positively reconciled prefixes. Resolve these exact cases
before any targeted addition; an unexplained transition is not covered merely
by the presence of a foul record. Boundary admissions separately depend on
supported PA-start states, clocks, replacements and review effects. Q7 does
not admit whole half-inning boundary populations.

The [W1 selection package](../archive/design-records/mlb-game-zero-pitch-walk-prefix/README.md)
was explicitly accepted and pushed on September 29 before implementation.
The shared selector now accepts a verified count-neutral pinch-runner replacement
or mound visit before the four VB records. Game 822864 / PA 54 selects the batter's
one award joined to actual terminal index 5. A reconciled replacement witness
can be used while its zero-episode incoming personal history remains withheld.
Unknown prefixes, movement, count changes and unreconciled replacements fail.

NiFi's source-owned `Add Approved W1 Awards` worker runs the seven existing
award maps and four dependency maps accepted in W2, limited to the same selected
PA/runner/resolution identities. It posts missing triples into the existing game graph. It validates
the award's existing referents, preserves the base graph, and rebuilds only that
game's derived query index under the existing recoverable transaction. The
reviewed game runs first; bounded retained-input inventory then finds other W1
cases. No API acquisition, pitches, judgments, histories or whole-game RML rerun
is involved. Exact prior proof versions remain usable with their original
outcomes, graph/source hashes and validation artifacts. A new promotion requires
new checks. W1's initial attempt identified eight missing dependency triples.
The [W2 dependency package](../archive/design-records/mlb-game-w1-award-dependencies/README.md)
was explicitly accepted and pushed separately before implementation. On September
29 at **14:23 Eastern**, NiFi completed run `072c4ee30da64ee3aa04f9d0ab824798` for
game 822864 / PA 54 / runner row 0. Both selected-award and scoped authoritative
SHACL reports conform. It added exactly **23 triples: 15 award facts and eight
dependencies**, preserving all 27,823 base triples. The resulting graph has
27,846 triples and its refreshed query index has 7,757. The owning worker emitted
the promoted-game event for SQL; no subsequent SQL or leaderboard improvement
is claimed yet. Eight focused worker/selector checks passed. The retained
response supports the facts; this was mapping coverage debt. The failed staging
manifest is kept distinct from the original promoted graph/index identities.
The worker now scopes unchanged authoritative constraints to the selected facts;
it does not declare unrelated old counted-foul or stasis failures repaired.

The retained review inventory is diagnostic. It does not establish a complete
eligible never-reviewed denominator, decision-time challenge availability or
all affected-player/mechanism populations. September 23 research sources remain
[MLB ABS metric documentation](https://baseballsavant.mlb.com/abs-metrics-documentation)
and the [MLB ABS dashboard](https://baseballsavant.mlb.com/abs). The complete
ordered defensive-act inventory also remains unresolved; the first-fielder
`hit_location` in the [Statcast documentation](https://baseballsavant.mlb.com/csv-docs)
does not establish every fielding, throwing, catching and tagging act. These
are exact graph/population gaps, not claims that the provider has no evidence.

## How to check the actual release

Open `/metrics` for the selected date range. The cards and dashboard summary
count supported player scores without appearance minimums. The
`POST /api/metrics/dashboard` response also includes `dashboardReadiness`:

- `populatedLeaderboards`: cards with supported player rows;
- `completePopulations`: cards whose required populations are complete,
  including every separate review mechanism;
- `emptyLeaderboards`: complete populations with no applicable scored players;
- `unavailableLeaderboards`: cards without complete player results;
- `ready`: all 19 cards populated and all required populations complete;
- `cards`: each metric's row count, population state and remaining gap codes.

`GET /health/ready` keeps reporting **service** readiness and includes the same
coverage report for its explicit one-day service probe. The dashboard itself
defaults to the full latest loaded season and preserves the user's range. A healthy service may have
an unready dashboard. A complete period with no applicable player observations
is distinct from missing evidence; neither is an invented zero score.

## Remaining work by metric

| Public metric | Player producer | Remaining work before complete live results |
| --- | --- | --- |
| Plate Appearance Contribution | Implemented conditionally | Complete attributed PA inputs and selected schedules; supported independent prefixes stay separate |
| Plate Appearance Quality | Implemented conditionally | Every reference-season contribution input and independent schedule through cutoff |
| Situation-Adjusted PAQ | Implemented conditionally | Same complete season, admitted immediate base/out states and at least two reference observations per applicable state |
| Offensive Reach | Implemented conditionally | Complete selected schedules, B1, runner census, supported attribution and contact continuations |
| Help Without Advancing | Implemented conditionally | Same complete progress population; pooled applicable PA denominator |
| Runner Out Rate | Implemented conditionally | Complete runner-on-base eligibility and attributed existing-runner outs; independent changes cannot be charged to the batter |
| Runner Loss per PA | Implemented conditionally | Same complete eligibility and outcome ownership; exact direct-loss weights retained |
| Scoring Opportunity Lost | Implemented conditionally | Complete admitted PA boundaries and attributed outs; actual ends and third-out stranding retained |
| Empty Games | Implemented conditionally | Certain classification for every eligible player-game; retain all official PAs and the game count |
| Empty Game Damage | Implemented conditionally | Complete Empty Game classification and negative PA contributions; successful independent steals are assigned to their runner across PAs. Separate independent damaging episodes, unknown running ownership and interrupted turns remain gated |
| Contribution Mix | Implemented conditionally | Complete positive play/channel inventory and supported independent-running attribution |
| Two-Strike Extension Rank | Implemented conditionally | Complete pitch/count and B1 admissions for every reference-season game, plus independent schedules through the cutoff |
| Recorded Defensive Acts | Implemented; publication pending | Verified recorded act/agent inventory and roster proof; recorded contact coverage disclosed; no inferred missing acts |
| Recorded Defenders Involved | Implemented; publication pending | Same recorded inventory, counting each distinct recorded agent once per participating play |
| Scoring History Length | Implemented conditionally | Every counted scoring history, source run/roster proof and selected schedule |
| Run Contributors | Implemented conditionally | Same complete scoring histories with supported contribution ownership |
| Replay Overturn Rate | Unfinished as a player producer | Pitch-review affected-player extraction and SQL retention implemented; other subjects, mechanisms and complete population remain |
| Outcomes Changed by Review | Unfinished | Complete eligible never-reviewed decisions, decision-time legal availability, operative outcomes, affected players and separate mechanisms |
| PAQ with Tie-Breakers | Implemented; defensive population gated | Admitted contribution, two-strike and defensive inputs; complete separate season references and selected participation |

The approved display remains a selected-period player average, except Empty
Games, which is a game count. The December 5 decision removes all leaderboard
appearance minimums, superseding October 13's batting-game rule and the other
activity thresholds. Metric denominators, Empty Game eligibility, complete
selected-range records and separate review mechanisms remain unchanged.

## Verified component evidence

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| [Schedule qualification](../benchmarks/metrics/schedule-qualification-2026-09-17/README.md) | All 258 requested dates and 2,788 occurrences reconcile with the unchanged response; postponed makeup dates no longer invalidate the range | Complete promoted game set, player inputs or live dashboard population |
| [SQL building blocks](../benchmarks/metrics/sql-building-blocks-2026-09-16/README.md) | Exact equality of all 20 responses over one promoted game; indexed projections round-trip and reduce reader work | Full-season performance, current source admission completeness or live leaderboard population |
| [Count-history completion](../benchmarks/metrics/count-history-completion-2026-09-16/README.md) | All 81 official PAs in game 823585 pass source SHACL, batting/count admission, canonical Jena extraction and exact SQL; virtual intentional walks and reconciled foul/replacement prefixes are handled | Complete live date range or reference season |
| [Runner placement and third outs](../benchmarks/metrics/runner-placement-completion-2026-09-16/README.md) | All 15 August 25 fixtures reconcile 415 personal histories; two full-game proofs retain all 15 scoring histories in SQL | All contribution ownership or immediate PA-state cases |
| [Contribution proof](../benchmarks/metrics/contribution-mixed-plays-2026-09-15/result.json) and [progress adapters](../benchmarks/metrics/authorized-metric-fixes-2026-09-15/README.md) | All 79 PA contributions in game 566279 resolve; isolated player means survive SQL | Complete season rankings; two comparison states remain unresolved |
| [D1 defensive proof](../benchmarks/metrics/d1-defensive-mapping-2026-09-16/README.md) | 20 supported acts and all 107 contact plays reach SQL; 13 simple-catch plays have complete act evidence | Complete defensive populations or unsupported action order |
| [Review subject extraction](../benchmarks/metrics/runner-records-review-subjects-2026-09-16/README.md) | Two real affected batters survive graph extraction and SQL | Complete review mechanisms, eligible never-reviewed decisions or player rates |

D1 and M3/M4 were accepted before implementation in `e4166c1`; C3 was accepted
in `06cc732`. Their decisions remain in `archive/design-records/`. Existing
mapping debt must not be described as absent provider evidence. The accepted
source profiles, attribution policies and participation minima remain enforced.

## Delivery order

The result to deliver is prepared SQL answers served quickly to the interface.
NiFi owns graph queries, metric calculations, reference preparation, retries
and publication. The dashboard reads SQL and performs selected-range pooling
and participation checks; it does not reconstruct graphs on page load.

1. Consume the completed fixes through the existing SQL owner and inspect the
   published qualified-player report.
2. Fix supported analytical defects and document exact remaining graph gaps.
   Implement only authorized, targeted source additions, preserving other RDF.
3. Verify actual named-player rows and expanded details for all 19 metrics.

The September 17 source-batch permission is historical and does not authorize
another season rebuild. Neither stale proof fingerprints nor a serving-code
change justifies reacquisition or RML execution. Use the
[minimal-check policy](../../AGENTS.md#incremental-work-and-minimal-manual-validation),
[implementation guide](METRIC-SUITE-IMPLEMENTATION.md) and [roadmap](../ROADMAP.md).
NiFi's asynchronous Repository Evidence observer is separate from product readiness.

### October 12: approved F9, P1 and M1 implementations

The counted-foul selectors now cover the five F9 strikes in four retained games.
P1 permits strictly increasing pitch starts and ends despite interval overlap;
the retained 822755/11 count now reconciles. Tied/nested/inverted intervals remain
unsupported. M1 now removes error-only distance from positive offensive credit
while preserving actual end-state erosion and physical scoring histories.
These are implemented fixes, not certification of complete serving populations.
NiFi owns the affected graph additions, evidence refresh and derived builds.
The offense build observed at 21:36 UTC had processed all 2,455 games and entered
publication; the published pointer still identified the prior 650/662 result
at that inspection. No population gain is inferred from a passing test.
