# Analytical serving layer

This directory defines BaseballO's rebuildable SQL serving contract. SQLite was
selected for the first release because it ships with the installed Python
runtime, has no server lifecycle, and supports immutable versioned files. DuckDB
is not installed on the deployment host; the versioned contract keeps a later
engine change possible if columnar workloads demonstrate a benefit.

The analytical fact rows are derived from persistent authoritative RDF. The
database is operationally persistent but is never a source of truth.

The **19-card metric dashboard** has its own evidence, exact result and
admission tables in `metric-suite-schema.sql`. Its current status is maintained
in [METRIC-READINESS.md](METRIC-READINESS.md), with component ownership in
[METRIC-SUITE-IMPLEMENTATION.md](METRIC-SUITE-IMPLEMENTATION.md). The PAQ-1,
DSQ and legacy Explorer route-admission rules below describe a separate
versioned surface. Neither surface's build success establishes complete
supported player results for the other.

The NiFi **Dashboard SQL** group runs `materialize-dashboard.py` independently
of the full DSQ/Explorer builder. It reads the existing promoted graphs using
the metric evidence query and existing admission adapters. Under the
[October 9 decision](../archive/design-records/dashboard-offense-defense-isolation/README.md),
its default `--family auto` handles one independently publishable family per tick:
offense, defense, combined (PAQ-2.1), or other (reviews and role breadth). All
share the existing working database, query cache and resource lease. Each family
has its own game checkpoints, selected metric calculations, player preparation,
reference products and immutable publication. An offensive build never invokes
defensive calculators or loads defensive admission. Actual runner outcomes
remain offensive dependencies. This job performs no API acquisition, RML, or RDF
writes.

One writer handles the selected family sequentially. Unchanged RDF answers are
shared, including exact compatible SQL evidence from the prior combined builder;
the first family migration prepares derived results without rebuilding RDF.
Completed game transactions survive interruption. Round-robin selection prevents
one busy or failing family from starving the others. Each changed notification
allows three attempts per family; source-lock contention and pending roster
checks do not consume calculation retries. `--family defense` (or another named
family) permits an explicit bounded retry through the same NiFi-owned component.

On the local laptop, NiFi's launch budget serializes new dashboard, report and
targeted-repair workers through the existing resource lease. Dashboard requests
have priority; a request expires after two minutes unless its timer renews it.
Busy or memory-constrained jobs return immediately for a later NiFi tick.
Already-running builds finish normally, source acquisition remains enabled,
and serving continues to read the last published SQL throughout.

The first dashboard-only build prepares its metric tables once, reusing cached
SPARQL answers where graph content matches. Subsequent runs compare each game's
RDF hash, dimensions, validated admissions and calculation fingerprint before
deciding whether to read or calculate it again. Calculation changes invalidate
affected products; report-only changes do not invalidate game checkpoints.

The builder captures a validated promotion inventory. Each graph read holds the
existing source-owned game lock and verifies its captured promotion before and
after reading; unfinished graph transactions are deferred. Unchanged SQL remains
bound to its original RDF and proof hashes. Subsequent promotions cannot
invalidate unrelated completed products: the next NiFi tick catches them up.
The publication records its captured source time and policy.

If a newly added game is awaiting its independent roster check, a family retains
its prior usable publication and candidate checkpoints until that check finishes.
Other families continue independently. The prior publication's paired reader
keeps an older calculation release usable during an incremental upgrade. Existing
admission artifact hash caching remains in use; missing or changed proof artifacts
still invalidate their own proofs.

After preparing that captured inventory and checking SQL integrity, NiFi
publishes that family's prepared tables under `serving/dashboard/builds/` and
atomically updates its entry in `serving/dashboard-current.json`'s `families`
object. The top-level descriptor follows offense when available. Every family
entry pins its own data and reader release. The UI combines prepared results,
shows each family's capture/publication time, and labels retained results when an
update fails. A broken family read produces only that family's unavailable cards.
An older family with a different selected game inventory remains unavailable for
that selection; it cannot silently shorten the requested range. Shared-snapshot
publications remain readable during the migration. The working database is never
served. `--max-games` uses an isolated development workspace and cannot publish.

The Dashboard SQL owner also prepares the default full-season card response in
`serving/dashboard/season-overview.sqlite` from the published family databases.
The HTTP reader uses it when the family pointer, database file identities and
presentation version match. A publication change or damaged overview falls back
to the existing paired SQL reader. Details and custom ranges use that reader
directly. The owner refreshes the overview under its existing resource lease.

All metrics now have no leaderboard appearance minimums under the
[December 5 decision](../archive/design-records/all-player-leaderboards-2026-12-05/README.md).
Ranking consumes prepared scores and their observation counts; it does not need
a second roster/schedule read to apply a participation threshold. Each metric
still uses its own immutable publication and full applicable population.

Reference refreshes invalidate the selected percentile and its internal ranks.
In particular, PAQ-2.1 also refreshes `paq21-recovery`; retaining that internal
cohort could otherwise give an old tie-break rank to a changed observation.
This does not invalidate independent offensive reference products.

Provision with `serving/dashboard-nifi/provision.ps1 -Start`. Its one-minute
tick checks for changed promotion/schedule evidence and exits immediately when
unchanged. Per-game locks and resumable checkpoints allow progress during repairs;
the default does not require a global quiet period. The timer connection permits
one waiting tick. Internal result/retry connections permit ten items so a queued
result cannot deadlock the retry cycle through one-item backpressure on every
edge. Family failures are recorded without failing/requeuing the whole dashboard;
the next timer tick schedules another family before its bounded retry. Runtime
progress is in `serving/dashboard/progress.json`, `progress-<family>.json`, and
`family-attempts.json`. Full report builds and source lanes are not
stopped or reconfigured by this provisioner.

The required design executes SPARQL and accepted metric calculations in NiFi
before publication, stores prepared results in SQL, and serves the interface
through indexed SQL reads and lightweight range aggregation. Graph-query
timeouts and expensive metric processing must stay off the page-load path.

Metric suite 2.1 stores indexed participation and analytical observations,
prepared game products, player labels and historical season reference ranks.
NiFi owns expensive graph queries, game calculations and reference preparation.
The selected-period reader checks population membership and completeness,
selects prepared ranks and performs lightweight pooled arithmetic in SQL-backed
code. This implementation does not establish that all 19 player populations
are complete; use [metric readiness](METRIC-READINESS.md) for that status. See the
[SQL building-block contract](METRIC-SUITE-IMPLEMENTATION.md#sql-building-blocks-and-final-arithmetic)
for table grains, integrity checks and diagnostic coverage. Further request-path
simplification belongs in SQL serving; it does not require source remapping.

`materialize-serving-layer.py`
queries bounded authoritative game graphs, validates promotion evidence, live
graph-pair identity, SQLite integrity, foreign keys, and retained binding
hashes. It also round-trips every directly materialized source row through
SQLite and requires exact source/stored row counts and streaming row-sequence
hashes before recording evidence-schema version 2. It records timing evidence
and only then atomically replaces the local
`serving/current.json` pointer. Those checks establish integrity, not
end-to-end SPARQL-to-SQL result equivalence. A failed build leaves the prior
pointer unchanged.

NiFi builds reuse exact SELECT answers for unchanged validated graph pairs
and calculated metric products for identical evidence and current validated
proofs. They stop at implementation checkpoints when their inputs change. The
[build reuse contract](BUILD-REUSE.md) describes cache identity, corruption
recovery, progress evidence, and the unchanged final promotion checks.

Reference authority facts use a separate immutable SQLite product and pointer
under `%LOCALAPPDATA%\BaseballO\state\serving\authority`. Immutable promoted-
graph events identify the exact source graph and promotion evidence. The
authority materializer executes only query specifications that declare that
source as a dependency, replaces a corrected graph's complete SQL partition,
validates every retained RDF binding hash, and atomically promotes
`authority/current.json`. It never changes the game serving pointer.

For the legacy report product, the materializer retains at most three database
files: the candidate, the prior current build, and the newest remaining
rollback build. Compact evidence is retained. Use `--retain-builds` to raise
the limit, never below two.
Dashboard retention separately preserves every active family snapshot and two
rollback snapshots. A defensive update cannot delete the active offensive file.

`game_dimension.game_set` uses retained compact acquisition/schedule evidence
and the accepted RDF season-phase classification. The builders can use the RDF
classification as a fallback and reject contradictions with provenance; an
accepted graph pattern already exists. Do not infer the partition from team
IDs, dates, labels, or absence. Complete historical RDF-only coverage and
equivalence still need evidence before dropping the provenance dependency.
Fixture membership remains a separate corpus-provenance concern.

Contract 5 materializes shared grains for every routine Explorer family and
the complete approved static DSQ surface: 17 reviewed Advanced questions plus
39 non-option canned questions. [`dsq-materializations.json`](dsq-materializations.json)
is the exact machine-readable inventory. Each question has its own physical
`dsq_*` SQLite table, its own query hash, reducer contract, projected-variable
manifest, binding count, graph index, and dimension indexes. Rows retain exact
SPARQL JSON terms and the authoritative game graph from which they came, so a
question can be filtered, rebuilt, or equivalence-tested without traversing
the full RDF corpus in front of the user. The older `advanced_result_fact`
table remains temporarily as a compatibility copy for the existing Advanced
candidate reader.

The authoritative SPARQL file remains the semantic identity of every DSQ.
Fourteen canned DSQs currently execute through the indexed query selected by
`operational-query-routing.json`; each has preserved equivalence evidence and
the same projected-variable contract. The remaining 42 execute against the
authoritative graph. Both the semantic query and selected execution query are
hash-pinned in `dsq_query_manifest` and the immutable build evidence.

Materialization is not
route admission. The rollout gate admits the shared reusable grains and exposes
only Plate Appearance Quality/Good At Bat as the visible SQL-backed vertical
slice. Advanced Questions, Simple Explorer families, Empty Games, and Derived
remain pending until each has reviewed end-to-end SPARQL-to-SQL equivalence.
Option lookup is admitted only as support for the PAQ/Good At Bat slice.
Every DSQ runs against one authoritative game graph at a time; its exact
bindings are retained with graph scope and hashes. SQL applies date, game,
season, venue, team, and declared result filters, then uses the versioned
[`advanced-query-reducers.json`](advanced-query-reducers.json) contract to
recombine additive results and preserve the reviewed ordering. This is a
reusable per-game analytical grain, not a cache of rendered pages.

The 12 option lookups are not DSQs. They remain derived from the shared SQL
dimensions and facts, rather than receiving redundant per-question result
tables.

New additive DSQs should use the guarded
[`sparql/query-modules/`](../sparql/query-modules/) contract. It compiles
reviewable indexed-RDF queries from accepted fact grains and records the SQL
merge rule alongside the question. NiFi executes those queries in disjoint
game batches; SQLite sums the sufficient statistics and derives corpus-wide
rates only after all partitions are combined. The first compiler version does
not admit cross-fact joins or averages, so those require an explicit reviewed
module/reducer extension rather than ad hoc query text.

Reusable authority dimensions use the separate
[`authority/catalog.json`](../sparql/query-modules/authority/catalog.json).
Those nodes read only independently promoted source graphs and return complete
evidence grains: for example, a Person name includes the Name ICE, while a
height includes the Height quality, Measurement ICE, value, and unit. They are
materialized separately from event aggregates and keyed by `authorityGraph`.
When an authority graph changes, SQL replaces that graph's partition rather
than treating corrected evidence as an append. Presentation rules such as
choosing one display name belong in SQL/UI views and do not erase the retained
name evidence.

Plate Appearance Quality additionally has a typed plate-appearance table for
its two admitted UI views. Candidate data for Simple Explore can aggregate
batting-result, pitch, runner-event, game, and assignment grains. Candidate data
for Empty Games and Build a Metric can share a completeness-gated player-game
grain, while damage analysis can join separate failed-PA evidence. Those
candidate capabilities exist for backfill and equivalence work; they do not
admit those Explorer families to SQL serving.

The batting, pitching, and assignment extractors use reviewed-compatible
query-index facts for identities and containment whose RDF query pairs were
proven equivalent, then join only
the authoritative context omitted by index contract 1, such as offensive team
or detailed MLB pitch-call code. The measured mixed runner plan was slower, so
baserunning remains an authoritative batch extraction. A missing or stale index
causes the candidate to fail instead of silently materializing partial facts.
That RDF-layer evidence does not by itself prove the later SQL reduction or UI
result equivalent.

That shared plate-appearance grain supports two routine views without another
Fuseki traversal: individual plate appearances and player-level average PAQ.
The latter groups the same reviewed rows by batter, reports a three-decimal
average plus band counts, and can be sorted in the Explorer by player or score.
The Python read adapter emits ASCII-safe JSON escapes at the process boundary
so Node reconstructs Unicode player names consistently on Windows; names remain
Unicode in RDF, SQLite, and the browser.

PAQ-1.0 is defined by [`plate-appearance-quality-v1.json`](plate-appearance-quality-v1.json).
It produces one `.000`–`1.000` rating per plate appearance from MLB outcome,
the existing bounded grind evidence, and situational evidence. The rating
contract, query, schema, materializer, mapping, and read
adapter hashes are all recorded in each immutable build. Each published build
uses its captured code release; changes to that release make it invalid, while
working-tree edits do not invalidate the published pair. See
[immutable serving releases](BUILD-REUSE.md#immutable-code-and-database-releases).

PAQ-1.0 remains available for reproducibility. Its historical grind and
game-context concerns are documented in
[`../web/OFFENSIVE-ANALYTICS-REDESIGN.md`](../web/OFFENSIVE-ANALYTICS-REDESIGN.md).
The new dashboard follows the settled [metric contracts](METRIC-SUITE.md).
An immutable build proves which formula ran; it does not prove that a disputed
analytical definition is correct.

## Rebuild and backfill

Here, a serving rebuild means regenerating derived SQL from existing promoted
RDF. It does not mean reacquiring API data, rerunning RML, or replacing source
graphs. Metric/query/schema changes belong in the serving layer. A specific
missing graph fact is documented separately and any authorized source addition
stays targeted. Stale validation evidence alone does not establish a need to
regenerate RDF. See the [operating policy](../../AGENTS.md#incremental-work-and-minimal-manual-validation).

NiFi owns rebuild and backfill orchestration. A rebuild request enters the
promotion-driven serving lane only after its declared authoritative/index graph
pairs have matching promotion evidence. NiFi then invokes the checked-in
materializer, validates the immutable candidate, records benchmark and failure
evidence, and atomically promotes the pointer. The materializer is a pipeline
component, not the normal human-facing workflow.

For focused developer diagnosis only, `materialize-serving-layer.py --max-games
1 --no-promote` exercises one game without changing the serving pointer. It
does not replace the NiFi lifecycle or authorize a production backfill.
Promotion does not create an equivalence claim.

`serving/nifi/provision.ps1` owns incremental authority-event materialization
and explicit full SQL rebuilds from existing authority RDF. It does not rebuild
the source RDF. A submission is not evidence of promotion;
terminal evidence and `authority/current.json` determine whether an authority
serving build became current.

`serving/dsq-nifi/provision.ps1 -RunFullBackfill` submits a full 56-DSQ game
backfill once and returns immediately. Normal post-ingest refresh remains in
the MLB Game pending-batch lane. The dedicated group exists so backfill and
failure handling can be changed without touching a source connector or the
authority-serving group.

## Family equivalence and admission

The explicitly submitted `Serving Equivalence` NiFi group owns the existing
pre-admission comparison; Codex does not run it as an attended manual suite.
Use it for the affected route's admission, not as a new prerequisite for every
metric or presentation edit. It starts
a token-protected loopback Explorer child process, sends the same request
through a forced authoritative path and an isolated candidate-SQL path, then
requires the exact projected variables, RDF terms,
row multiset, row sequence, corpus fingerprint, and immutable SQL build ID to
match. Evidence is written under
`%LOCALAPPDATA%\BaseballO\state\serving\equivalence`.

The candidate adapter can bypass only a route's pending status. It retains the
normal serving pointer, artifact-hash, database-hash, SQLite integrity, query
allowlist, and input validation. The proof never edits `serving/contract.json`
and therefore cannot admit itself. After a family has passing reviewed
evidence, its route status can be changed deliberately and the existing
black-box `verify-explorer-serving.py` suite can prove the admitted UI path.
Submitting a family proof does not establish equivalence. Only its terminal
immutable evidence can support a later, deliberate route-admission change.

## Failure, staleness, and rollback

- Candidate databases are never edited after validation. A failed candidate
  cannot replace `current.json`, so the last validated build remains live.
- The read adapter checks the contract, PAQ rating specification, full reviewed
  query set, reducer contract, schema, materializer, mapping, and validator
  hashes. A mismatch makes the build unavailable and the Explorer uses
  authoritative SPARQL.
- End-to-end SPARQL-to-SQL equivalence is not yet claimed for the current
  materializer beyond the admitted PAQ/Good At Bat slice. Each pending Explorer
  family remains on its authoritative SPARQL path until a reviewed equivalence
  capture supports changing that family's route status. Populating its shared
  SQL grains is not sufficient evidence for admission.
- NiFi preserves failed command output under its corpus-orchestration
  quarantine. Fix the version-controlled cause and build a new candidate; do
  not repair a database in place.
- Rollback means atomically restoring `current.json` metadata for a retained
  validated immutable database and its evidence. Verify all recorded hashes
  first. Until the documented game-set gap is closed, builds outside the
  retention window require authoritative RDF plus retained game-set evidence.

Runtime databases and build evidence live under
`%LOCALAPPDATA%\BaseballO\state\serving`, outside the Git repository. Compact
reviewed benchmark summaries live under `benchmarks/serving-layer/`.
