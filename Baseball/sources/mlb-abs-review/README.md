# MLB ABS review source

RV2 owns the public Savant `gf?game_pk=` response, selected explicit completed
ABS reviews, and an independent source graph. Its accepted design is
[RV2](../../archive/design-records/mlb-abs-review-evidence/README.md).
It does not modify MLB-game RDF or supply traditional-review classification
or the legal eligibility of never-reviewed pitches.

`nifi/provision.ps1 -RunProof` provisions this source's ordinary acquisition,
context, RML, source SHACL, promotion, event and cleanup stages and submits
fixture game 822773. The source-owned bounded dispatcher waits for that
completed fixture and the accepted post-promotion correspondence query.
It then snapshots existing promoted 2026 regular-season game membership and
delivers one game at a time through the same source lane. A quarantined game
does not block other games or trigger reacquisition. The dispatcher never
executes source transformations itself.

Each successful promotion retains its census at
`pipeline/evidence/mlb-abs-review/<game>/<run>/source-census.json` and an exact
hash-bound pointer at `pipeline/control/mlb-abs-review/promotions/<game>.json`.
Graph identity includes the original response SHA-256, so revisions do not
overwrite earlier graphs. Successful input bytes retire after promotion and
event delivery. Inputs with unresolved rows remain in source-local quarantine;
their independently supported selected facts remain visible with incomplete
population coverage. No missing flag becomes `false` or `traditional`.

A conflicting later observation cannot replace the accepted current pointer.
Its source-owned conflict receipt names the exact attempted and prior source
hashes; the serving consumer withholds that game's review population. Only a
later coherent successful source attempt can resolve the conflict. The
dispatcher does not reacquire these games automatically.

The standalone multi-source query is
`sparql/metrics/review-abs-evidence.rq`. It retains unmatched source observations
and uses only exact canonical game/pitch/review, final-call, disposition and
actual-batter correspondence after independent source promotion. The existing
canonical MLB-game review is counted once. The catcher or pitcher who
challenged is not substituted for the affected batter.

NiFi runtime records are the execution status; this module README does not
claim that the fixture or season population is complete.
