# December 14 source and query-index repairs

Draft for Carter Beau Benson's decision. The request covers two protected source-context corrections and one derived query-index contract change. Each uses an existing accepted graph pattern. The three cases can be decided independently.

## 1. Missing pickoff target in H11

**When a later review has no identifiable target, can an earlier score qualify through H11?** Withhold the candidate from H11 and finish preparing the other histories. H11 already requires an explicit association with a later event.

In an in-memory copy of retained game 823814, remove PA 29 event 3's `actionPlayId` and PA 29 event 2's `playId`. The current selector matches the two missing values and raises `KeyError` while building the whole game's context. The proposed edit requires a present target identifier before resolving the earlier pitch or pickoff. The original fixture with its explicit, unique later pickoff still supports the PA 25 scoring history. Both identifiers are existing join fields. The regression would exercise the full personal-history entry point and compare the unaffected histories. [H11 evidence and diagram](../../archive/design-records/mlb-game-completed-history-dependency-isolation/README.md)

## 2. Empty observations in the RV2 source census

**What evidence supports a complete account with zero ABS challenges?** The existing completeness checks must pass and there must be an observed pitch. A resolved ordinary pitch with an explicit false ABS flag supports zero reviews. A selected completed review also establishes pitch observation. Two empty arrays or exclusively explicit no-pitch records provide no observed pitch for this purpose.

The RV2 fixture currently reports `populationComplete=true` for each row below. These results came from in-memory variations of its source arrays.

| Home and away arrays together | Observed events | Selected reviews | Proposed completeness |
| --- | ---: | ---: | --- |
| Empty | 0 | 0 | Incomplete |
| One explicit no-pitch record | 1 | 0 | Incomplete |
| One ordinary pitch with an explicit false ABS flag | 1 | 0 | Complete |
| Original completed challenge | 1 | 1 | Complete |

Use the existing event type, pitch ID and review fields in the source census. Preserve its unresolved and conflicting observations. The proposal concerns evidence for the completed ABS review population only. [RV2 fixture](../../sources/mlb-abs-review/schema/one-record.synthetic.json) · [RV2 decision and diagram](../../archive/design-records/mlb-abs-review-evidence/README.md)

## 3. Operative PA results and hits under SR1B

**Which facts should Explorer and the decision-support queries count for a play corrected from a single to an error?** Use the accepted, unambiguous scoring-decision chain. For the 824785/47 fixture the PA has one operative error result and zero hits. Preserve the original single, its judgment and its record in the authoritative graph. An ordinary single without a correction continues to yield one single and one hit. Use the metric reader's existing refusal conditions for a conflicting branch or cycle. [SR1B decision and diagram](../../archive/design-records/mlb-game-revised-scoring-process/README.md) · [Metric regression](../../tests/test_scoring_correction_serving.py)

Publish the changed PA-result and hit constructs under a distinct query-index contract. Both use only accepted facts from the MLB Game graph. Bind the actual component hashes in the contract, and its canonical hash in routing and the decision-support query (DSQ) module catalog. The existing v3 contract is `a026966466c96d75c7fa058a37fe8467f00f2b243fc2f103ecc1f33bb8fddfc2`. Its PA-result pin begins `67b64518`, while the current component begins `17762e24` after the sacrifice-fly double-play change. Retain that accepted classification and test it in the new contract. Preserve prior snapshots, manifests and their producer identities. Reuse an older output only where its contract and game-specific evidence establish equivalent result and hit facts. A corrected or unverified game needs fresh derived evidence before that output can serve the new contract. [Existing contract](../../sparql/query-index/semantic-contract.json) · [Routing](../../sparql/query-index/operational-query-routing.json) · [DSQ catalog](../../sparql/query-modules/catalog.json)

## Requested authorization

1. Update the H11 owner in `scripts/pipeline/prepare-rml-context.py` and the exact history-owner and runtime fingerprints required for this change.
2. Update the RV2 owner in `sources/mlb-abs-review/mapping/prepare-context.py` and its exact runtime fingerprint.
3. Update `sparql/query-index/components/20-plate-appearance-results.rq`, `sparql/query-index/components/30-hits.rq`, their semantic contract, routing and DSQ catalog pins, and the readers needed to enforce the reviewed compatibility rule. Verify corrected and ordinary cases at the derived index and metric interfaces.

After an explicit decision, record and publish the accepted scope before its executable changes or pin refresh. The scope is limited to these three repairs and their focused checks. Existing acquisitions, authoritative RDF, and the separate SR1R request for a current game 824785 response retain their existing dispositions. [SR1R](../mlb-game-scoring-revision-recovery/README.md)
