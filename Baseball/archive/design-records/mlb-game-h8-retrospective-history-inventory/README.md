# H8R: four retained histories using the accepted H8 selection

Status: **accepted December 4, 2026**. The user explicitly answered
"Approve H8R targeted additions." This record precedes implementation;
acceptance is not execution or promotion evidence.

The accepted scope extends only H8's retrospective execution inventory to the four
history keys in [source-evidence.json](source-evidence.json), in games **823555
and 823897**, using their exact retained source hashes. The existing generic
selector already supports them. This changes no context selector, RML map,
ontology term, identity rule, clock policy or analytical meaning.

The [accepted H8B decision](../mlb-game-final-review-effect-completion/README.md)
recognizes an upheld first-base pickoff review with no movement, unchanged
counts and a supported stable event identity. H8 limited retrospective execution
to three named games; discovery correctly recorded these two other games as
`outside-named-history-repair-scope`. H8R extends that inventory, not the model.

| Game | Retained source SHA-256 | Supported review | Missing histories / existing episode memberships |
| --- | --- | --- | --- |
| 823555 | `e4a76965e3be691bb6ca114135c06ff95eb55609cc5ed129d5dbb30776e9bae7` | PA 1, event 1: completed upheld `MF`, base `1`, count 1-0 / zero outs, stable play ID, no matching movement | 1 / 1 |
| 823897 | `7071858af06a7687a311e9008607f36cf2e51e4af945ab16d2dc3feee08e8345` | PA 3, event 0: completed upheld `MF`, base `1`, count 0-0 / two outs, stable play ID, no matching movement | 3 / 5 |

| Game | Runner | Exact history key | Existing episode coordinates (PA/row) |
| --- | --- | --- | --- |
| 823555 | 621493 | `72bf017be41151d1295736ed2b142a344fc45c57cd99ab81ea9492ef4e67aec5` | 0/0 |
| 823897 | 665487 | `8e3ce73db3107588dc614b141f6f4830db4cfb02f5d314d3600c30547488a1f7` | 0/0, 1/0 |
| 823897 | 687957 | `95fabfc83b25f3e9ab55f3615561b88a45cac73bfa944073c2b69ed72bcd435b` | 1/1, 2/0 |
| 823897 | 592518 | `22106649b0efb3895df6521d7693fcfba0de63ab19fef027d25b7986e8c07d36` | 2/1 |

The retained source bytes, current promotion manifests and retained RDF were
hash-checked. The unchanged accepted context reconciles both sources and selects
all four histories. The retained authoritative RDF contains all six episodes,
their movement/resolution membership, and none of the four history/interval
subjects. The evidence file binds those observations to exact files and hashes.
This is a review-only source preview and graph comparison, not an RML run,
SHACL result, promotion or populated metric result.

Implementation may extend the existing history owner's bounded H8
inventory with these exact game/source/key entries and the H8R decision record.
NiFi may add only absent facts from `PersonalRunnerProcessMap`,
`PersonalRunnerIntervalMap` and `PersonalRunnerMembershipMap`, using its existing
locks, retained-source handling and source SHACL. These maps describe **26
candidate additions**: 20 structural triples and six episode memberships.
Recheck absence against the current promoted graph before adding; preserve
unrelated RDF, original episodes, identities, source bytes and proof provenance.
No acquisition, removal, whole-game replacement or corpus rebuild is authorized.

Source review fields, counts, IDs and runner rows are **already supplied**;
history keys and episode allocation are **deterministically derived** by the
accepted selector. There is no additional field or source. Original review calls,
review eligibility and review-dependent metric claims are outside this scope.
The existing [C1/C3 diagram](../mlb-game-runner-review-completion/source-independent-mermaid.md)
and [H8 pattern](../mlb-game-final-review-effect-completion/README.md#field-selection-and-existing-pattern)
remain unchanged: a personal Process occupies its Temporal Interval and has
the already represented Runner Resolution Episodes as parts. The pickoff
review supplies reconciliation evidence; H8R does not add it as a history part.

**Decision recorded:** H8R's four exact retained history additions and the
corresponding bounded execution-inventory update are accepted with these limits.
