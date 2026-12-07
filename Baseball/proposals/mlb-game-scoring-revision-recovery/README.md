# SR1R: one current witness for the approved scoring correction

Draft for explicit approval. SR1B already accepts the separate scoring process
and predecessor-decision chain for **game 824785, PA 47**. Its execution is
retained-only. The exact revised response was retired after another successful
addition, so SR1B cannot currently check the revised facts.

## Decision requested

Authorize the existing MLB-game NiFi recovery owner to obtain **one current
response for game 824785**, solely to evaluate the accepted SR1B transition at
PA 47. Record the immutable request before acquisition, retain the actual new
bytes and SHA-256, and allow at most two recorded network attempts for this
single request. A valid retained response ends acquisition; code, proof or
promotion changes must not reset that budget. Do not reacquire other games or
run whole-game RML. This is a new observation, never a claim to have recovered
the retired bytes.

Use the existing endpoint `https://statsapi.mlb.com/api/v1.1/game/824785/feed/live`
through the existing source owner. Preserve the original acquisition and
retirement receipts. The new request must name SR1R, the current promotion,
PA 47 and its original checked batting/runner/contact identities. If an exact
retained witness is found before dispatch, use it and skip acquisition.

The response is usable only if the already accepted generic SR1B selector
reconciles the original `single` with `field_error`, the same batter and
physical contact identity, unchanged runner identities/movements/outcomes,
and zero RBI. Unsupported changes, missing fields, conflicting identities or
another classification remain withheld with their actual reason. A returned
response is not itself proof of this transition.

After accepted selection, run only SR1B's source-owned correction maps and
SHACL through the existing additive transaction. Preserve all original graph
assertions and source evidence. Retain the new selected census, source hash,
request and conformance receipts; retire transient bytes only after the
successful exact promotion. Existing affected derived products may then
refresh through their owners. Independent work continues if this case fails.

## Why a new decision is necessary

[A2R/A3R](../../archive/design-records/mlb-game-contact-membership-completion/README.md#a3r-separate-bounded-missing-input-recovery-choice)
forbids another fetch after a valid response and receipt exist. Its owner,
`sources/mlb-game/pipeline/offensive-input-recovery.py`, also refuses
reacquisition after verified retirement. Neither that completed request nor
[SR1B](../../archive/design-records/mlb-game-revised-scoring-process/README.md)
authorizes a second current observation for this correction.

Existing evidence, relative to the runtime state root:

| Evidence | Exact recorded value |
| --- | --- |
| Original admitted batting census | `9a75f3ddf16ed9f21eb20f9a7ca7d10a2f88dbbcaa79cb731548abd270352cb3` |
| Retired revised response | `96807725c84fb108099e4da34d1b5026aa93caa11c61c18435d4325ba3b4e0cc` |
| Original acquisition receipt | `pipeline/quarantine/mlb-game/824785/targeted-offensive-witness-0dff4ae982d466b5d0b0/acquisition.json`; SHA `6e78f4624aefa733bd37449bca3a2e834c4192398edece0f2095d79bacc0c2b3` |
| Retirement receipt | Same directory, `retirement.json`; binds the exact source/acquisition hashes to promotion `52ef01efbb394570b5adf1f7fba5516d` |
| Successful promotion bound by retirement | `pipeline/evidence/nifi/game-promotion/824785/52ef01efbb394570b5adf1f7fba5516d.json`; SHA `0e719d20fec96a37e408698f12312d7ae838fc590a200e31a456171df4a31aae` |

The original request was A2R/A3R, acquired December 4, 2026. Its PA 70 addition
does not repair PA 47. Bounded retained-file checks found no exact revised
response or complete revised PA-47 census; proposal prose cannot replace it.

## Questions and field selection

1. Does the actual new response still support the accepted Single-to-Error
   transition for the exact original PA, batter, contact and movements? Only
   existing source selection and SHACL may establish that answer.
2. Does it preserve the original account and separately identify the corrected
   process, judgment, decision and source record? The accepted SR1B maps must
   do so without invented agent, time or containment.
3. Does recovery terminate after a valid response or its bounded failures?
   The existing owner must retain its immutable request and attempt evidence.

| Field or fact | Disposition |
| --- | --- |
| Game, PA, batter, contact and runner identifiers | Identity/join-only; reconcile against existing checked referents |
| Event type, revised description and zero RBI | Existing MLB fields; accepted SR1B mapping coverage, no new meaning |
| Runner endpoints and outcomes | Already supplied; preserve exact existing referents and facts |
| Original decision and source record | Existing authoritative evidence; immutable predecessor input |
| Current response bytes, acquisition time and hashes | Genuinely additional source observation/provenance, not correction-event time |
| Correcting agent, event time/place or unsupported classification | Unresolved; no assertion or fallback inference |

## Unchanged source-independent pattern

This is the already accepted SR1B pattern, not a new ontology or identity
decision. No new classes or properties are proposed. The corrected process
has no asserted containment in the original PA/game.

```mermaid
flowchart LR
  Original[Original Single Process] -->|BFO_0000117 has occurrent part| OldJudgment[Original Hit Judgment Act]
  OldJudgment -->|ont00001986 has output| OldDecision[Original Hit Decision ICE]
  OldDecision -->|ont00001808 is about| Original
  Corrected[Corrected Error Process] -->|BFO_0000117 has occurrent part| NewJudgment[Error Judgment Act]
  NewJudgment -->|ont00001921 has input| OldDecision
  NewJudgment -->|ont00001921 has input| Rule[Error Rule]
  NewJudgment -->|ont00001986 has output| NewDecision[Error Decision ICE]
  NewDecision -->|ont00001808 is about| Corrected
  Record[Revised Baseball Event Record] -->|ont00001808 is about| Corrected
  Record -->|ont00001808 is about| NewJudgment
  Record -->|ont00001808 is about| NewDecision
```

Without SR1R approval, leave the source owner at `waiting-for-retained-source`
and continue independent supported metrics. No acquisition has been submitted
by this draft.
