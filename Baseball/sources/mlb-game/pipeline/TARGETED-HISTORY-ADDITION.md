# Q7 targeted history repair

Current December 3 execution includes the explicitly accepted H6-H10 batch,
recorded before implementation in `a7a8d298`. The existing NiFi timer runs a
bounded serial drain under its shared resource lease and per-game locks.
`history-selection-candidates.json` pins the current context and exact H6/H7/H8
retrospective history keys and source hashes; future ingestion uses the generic
selectors. Called-game final-half source issues stay withheld while the
independently complete selected histories are checked.

H10A is the explicit exception to additive history writes. Before game 824327's
histories, `duplicate-runner-correction.py` uses three existing record maps and
the reviewed inventory to remove exactly 30 redundant statements and add five
record links. Both records survive. Its shared graph-pair transaction checks
the exact approved baseline and performs one atomic DELETE/INSERT; the current
runner-resolution and contact shapes check the correction while retaining
original proof provenance. Its bounded receipt lives at
`history-addition/824327-identity.json`. Exhausted correction attempts remain a
dependency for that game's history and offensive-addition work. Other games
continue independently. H10B grants only the reviewed binary Reach support;
numeric attribution remains withheld by the existing C2 owner.

The following paragraphs retain the earlier inventories and their outcomes.

The user accepted [Q7](../../../archive/design-records/mlb-game-zero-episode-history-isolation/README.md)
in commit `400f1ef2fb62`, before implementation. Future ingestion isolates an
empty personal history when it is the only issue in that half-inning. Complete
other histories retain their existing identities and episode membership. The
half-inning and zero-episode runner remain withheld.

`nifi/provision-history-addition.ps1` installs the bounded repair in the existing
MLB Game group. `pipeline/targeted-history-addition.ps1` takes the normal per-game
lock and invokes the Python component for the two approved game promotions.
After completion, timer ticks are no-ops. A failed implementation gets at most
two attempts; terminal results are under
`state/pipeline/control/mlb-game/history-addition/`.

The initial bounded repair completed for games 822846 and 824467 on September 23,
adding seven supported histories (49 triples). The temporary repair timer was
then stopped; the accepted context selection remains available to future
ingestion. Promotion IDs and downstream SQL status are recorded in
[metric readiness](../../../serving/METRIC-READINESS.md). Completion of these
two additions is not permission to replace other game graphs.

On October 1, the existing [September 30 narrow repair authorization](../../../archive/design-records/metric-repair-scope-2026-09-30/README.md)
was applied to 78 additional games in `history-completion-candidates.json`.
Their retained, hash-bound reconciliation inventories contain 190 complete
nonempty histories omitted before Q7's selector was implemented. The inventory
pins each existing promotion, source, manifest, half and selected history key.
The same three unchanged maps add those histories; no API acquisition or full
game mapping is involved. The empty histories and incomplete halves remain
withheld. Newer or conflicting base promotions stop the affected repair.

The existing worker now processes one pending inventoried game per tick, with
the normal game lock and two attempts per implementation. Its one-minute timer
does not alter the daily acquisition schedule. Completed games are no-ops.
For this completion inventory, unchanged authoritative shapes target the added
histories and their dependencies in the full union graph. All retained shapes
are rechecked: the updated exact history census must pass, previously passing
contracts must stay passing, and unrelated withheld contracts retain their
source status. NiFi owns publication and the downstream SQL refresh.

The component reads the retained reconciliation inventories; it acquires no
source response and does not rerun the game mapping. It executes only the
existing PersonalRunnerProcess, PersonalRunnerInterval and
PersonalRunnerMembership maps on the selected missing histories. The owning
history SHACL checks the full expected history membership in the existing graph
plus this delta. Other retained source shapes are rechecked against that union;
their source decisions and producer fingerprints remain unchanged. Missing
source completeness remains withheld. The repair receipt distinguishes the
new graph validation from the original source census.

The authoritative write is an additive Graph Store POST. A comparison checks
that the result is exactly the original graph plus the RML delta. Only these
games' derived query indexes are regenerated. The normal promotion event
notifies downstream materializers. Their prepared SQL remains the UI input.
RDFLib literal normalization is disabled during export so timestamp spelling,
fractional precision and other existing lexical forms stay unchanged.

The ordinary graph-pair transaction retains recovery snapshots until the
promotion marker is durable. A failed or interrupted uncommitted repair restores
the preceding graph pair; a committed repair emits any missing promotion event
on retry. Raw inputs, original source evidence and earlier immutable promotion
artifacts are preserved. The RML manifest explicitly identifies a retained
base plus targeted delta; its nested addition receipt carries the new context
and mapping execution hashes. Legacy mapping provenance describes the base,
not a fictitious full rerun.

On October 13, the five remaining discovered repairs (823064, 823394, 823546,
824654 and 824998) all failed the current runner-resolution census because
one existing defensive-indifference act per game lacked the accepted D2 type.
The history worker now includes `DefensiveIndifferenceAttemptOverlayMap` when
the unchanged accepted selector finds such acts in the repair's retained source.
It adds only the existing `StealAttemptAct` typing alongside the selected
histories and records those dependency rows in the addition receipt. The full
runner-resolution check remains enforced; no RML definition, SHACL contract,
ontology term, source bytes or unrelated RDF is changed. The worker fingerprint
reopens bounded attempts for failed cases while preserving completed cases.

The repair observer also follows the worker's effective request: a discovered
request replaces an older fixed-list selection for the same game. Its pending
or complete state is counted once, rather than comparing the new completion
receipt against the superseded selection and reporting false pending work.

All five retries completed on their first attempt with this fix and were
promoted by October 13 at 21:09 UTC: 20 histories, 155 added triples, and five
passing runner-resolution admissions. The 21:10 owner report contains zero
pending history repairs and zero history-addition failures. Selected-history
graph checks pass in all five games; existing whole-history population limits
remain visible for 823064, 823394 and 823546. This closes the five requested
repair failures, not every metric or every source population gap. The user
paused development at this handoff; see the [roadmap](../../../ROADMAP.md).
