# RV2 selected input contract

Declared input: `https://baseballsavant.mlb.com/gf?game_pk=<game>` for one
already promoted 2026 regular-season game. NiFi retains the unchanged bytes'
SHA-256. The complete `team_home` and `team_away` arrays are inspected.

The [accepted field inventory](../../../archive/design-records/mlb-abs-review-evidence/README.md#field-selection-inventory)
owns selection. The context uses root final status, date, team IDs and
`hasAbs`; row game/pitch/participant/team IDs, `type`, final `call`, explicit
`is_abs_challenge`; and the challenge's completed/reversed status, challenger
ID/category/team and `is_batter` consistency. No geometry, inferred original
call, remaining-challenges counter or never-reviewed eligibility is selected.

Exact duplicate observations share one event. Conflicting observations or
distinct same-pitch reviews stay unresolved before minting world references.
An explicit non-pitch row is outside pitch-review scope; a missing flag on
an actual pitch is unresolved. Explicit false is counted as a negative ABS
observation and is never used to assert traditional replay. A true observation
must contain a completed coherent challenge and supported final Ball/Strike.

The retained census accounts for all event observations, selected review IDs,
unresolved candidates, explicit negatives and non-pitch exclusions. A complete
source census is necessary but insufficient for metric completeness: the
post-promotion query must match every selected review uniquely. Original
decision content remains generic and reviewing adjudicator remains unnamed.

`one-record.synthetic.json` is hand-authored test data, not a provider response.
