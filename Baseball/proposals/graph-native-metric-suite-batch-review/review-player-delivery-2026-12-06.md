# Review cards: remaining delivery boundary

Status: draft evidence and decision note, December 6, 2026. No new semantic
approval, ingester acquisition, mapping execution or metric implementation is
recorded here. Bounded public research reads are identified below. This note
belongs to the existing open metric package; it does
not create a second proposal for the same unresolved review populations.

## Already decided

The [September 15 decision](../../archive/design-records/metric-completion-decisions-2026-09-15/user-decision.md)
already requires affected-player attribution, separate traditional and
ball/strike mechanisms, and decision-time legal review availability. The
denominator for Review Dependence includes eligible decisions never reviewed.
The user's December 5 removal of all appearance minimums overrides the older
minimums; actual metric applicability remains required. None of those questions
needs to be asked again.

[RV1](../../archive/design-records/mlb-game-reviewed-pitch-completion/README.md)
adds explicitly completed overturned pitch reviews while preserving unknown
original content. It does not identify the mechanism, declare every called
pitch legally challengeable, or supply missing review-eligible decisions.

## Exact source and graph requirements

| Requirement | Existing evidence | Classification and remaining work |
| --- | --- | --- |
| Resolved review and overturn/affirm disposition | Existing review input/output/disposition RDF, including M2 and RV1 | Already supplied for selected mapped observations; query and arithmetic exist. Reconcile distinct source observations to exact mapped review identities before claiming a complete source population. |
| Particular reviewed pitch | Review event record `is about` the particular Pitch Act | Identity/join-only. Existing query reads this for legacy and M2/RV1 reviews. A final PA result is not a substitute for its earlier reviewed pitch. |
| Affected batter | Exact reviewed pitch's PA, one actual Batter Act and its Batter Role bearer | Already derivable for the supported single-batter pattern. Several batting stints remain unassigned without exact subject evidence. The challenger is not automatically the affected batter. |
| Affected runner or other person in a traditional review | Some review narratives and runner facts exist | Unresolved correspondence. Existing pitch attribution does not identify which of several runners a tag review affects. A PA-wide join would be an invented assignment. |
| Traditional versus ball/strike mechanism | Provider `reviewType`, challenge person/team, narratives; some generic Challenge/PlayerChallenge Acts | Already supplied observations with an unresolved mechanism interpretation and graph representation. Generic actor class and final Ball/Strike content do not by themselves establish a rule/mechanism. No mechanism variable is emitted by `suite-evidence.rq`. |
| All legally eligible decisions, including never-reviewed ones | Delivered pitches and operative counted decisions; some traditional reviewable outcome facts | Category candidates are partly supplied; complete legal eligibility is not. No owning producer currently emits this census. Do not label every pitch or every out/safe judgment eligible. |
| Challenge availability at each decision | Retained `gameData.review`, `gameData.absChallenges`, review observations | Final counters are supplied; an ordered complete inventory and operational exceptions have not been established by the inspected artifact. This is not a claim that MLB lacks the data. |
| Actual operative outcome dependence | Review input, output and dispositions | Available for particular supported decision changes; a review occurring is not proof that an arbitrary later PA/run outcome depended on it. Preserve the chosen outcome identity. |
| Player/game/mechanism prepared results | Existing numeric reducer and ordinary SQL player/game infrastructure | Engineering remains after the above inputs are supported. The two review IDs are absent from `player_ranges.PREPARED`; the reader explicitly returns `REVIEW_PLAYER_POPULATION`. |

MLB defines an ABS opportunity through a called pitch, adverse call and
remaining challenge, with position-player pitching and technical outages
excluded. Those conditions explain why final counters alone do not certify
the denominator. [MLB ABS metrics documentation](https://baseballsavant.mlb.com/abs-metrics-documentation),
checked December 6, 2026.

A traditional HBP review can overturn to Ball.
[MLB's June 13, 2026 example](https://www.mlb.com/rays/video/hbp-overturned-after-replay-review).
Consequently, RV1's final Ball/Strike selection must remain mechanism-neutral.

## Concrete retained witness

The [822773 inventory](../../benchmarks/metrics/defensive-paq21-adapters-2026-09-16/review-inventory.json)
is bound to retained source SHA-256
`fa98482cc0ddb8760e77864cd7225ecac498ba8ee86b5a7bfcb8a1753483353d`.
It is diagnostic, not a population admission. Its six observations are not
relabeled as the later seven-observation source census documented in RV1.

| Source pointer | What it establishes | What it does not establish |
| --- | --- | --- |
| `/liveData/plays/allPlays/11/playEvents/2` | Completed, affirmed observation, final Foul, provider `MO`, pitch `c1415c68-c1f4-30b5-b950-81acdc526025` | Exact reviewed proposition, affected person and mechanism; it cannot silently disappear from a complete census. |
| `/liveData/plays/allPlays/15` | Explicit overturned pitch-result challenge; Brandon Valenzuela named as challenger; Carter Jensen is the actual batter | Challenger-as-affected-player or a complete season mechanism census. |
| `/liveData/plays/allPlays/40/playEvents/0` and `/71/playEvents/0` | Explicit completed overturns with operative Ball; RV1 handles the reviewed graph pattern | Original call subtype, automatic ABS classification or legal availability of other unreviewed decisions. |
| Later source PA 83, recorded in RV1 | Explicit umpire tag-review observation | Unique affected runner merely from PA membership; the review's participants must be distinguished. |

## Authorized engineering and its limit

The existing `review_player_evidence` reads supported subjects without claiming
population completeness. `summarize_review_players` already computes the two
accepted ratios separately by mechanism, checks observation membership and
uses complete participation. Its numeric behavior does not need a new metric
decision. RV1's repair worker remains the owner of approved retained-input
completions, independently of this note.

The next implementation must supply those real inputs through the existing
source/query owners, then persist player/game/mechanism numerators,
denominators, qualifications and localized exclusions in the existing `other`
family. A successful query, a source diagnostic, or an arbitrary map of
`complete_populations=true` cannot substitute for the missing input contract.
No placeholder producer or extra admission framework is proposed here.

## Official research now narrows the gap

The official [Savant gamefeed](https://baseballsavant.mlb.com/gf?game_pk=822773)
directly supplies `is_abs_challenge` and completed `abs_challenge` observations
with challenging player, category and team. The one-game sample gives five
explicit ABS reviews, each joined to an existing retained pitch ID with the
same final call and affected batter. Mechanism evidence is therefore publicly
available; it must not be described as missing from MLB merely because our
current source graph omits it. [RV2's concrete proposed source and identity
pattern](../../archive/design-records/mlb-abs-review-evidence/README.md) is separate from the existing
metric decision. RV2 was accepted December 6; its implementation follows the separately published decision.

The [official leaderboard](https://baseballsavant.mlb.com/leaderboard/abs-challenges)
also embeds player IDs, `n_total_sample`, attempts, overturns and corresponding
`_against` fields. The inspected regular-season sample had 653 player rows.
For its first player, `14 / 346` equals the supplied `rate_challenges`; the
against-side values are 18 and 794. Its CSV export omitted IDs and that
denominator, so the CSV alone is not the appropriate source. The
[dashboard definition](https://baseballsavant.mlb.com/abs) limits challenge
rate to adverse called pitches with available challenges, rather than all
called pitches. The separate opportunity documentation additionally excludes
technical failures and position-player pitching. These definitions align with
the chosen policy; exact field membership and usable per-game date scope still
need to be established before adopting aggregate totals.

The page's shipped script exposes a working [pitch-detail service](https://baseballsavant.mlb.com/leaderboard/services/abs/664702_2026?challengeType=batter&level=mlb&season%5B%5D=2026&gameType%5B%5D=R&minChal=0&minOppChal=0&id=664702&year=2026&groupBy=).
The exact client request succeeded after removing `dateStart` and `dateEnd`;
requests retaining those date parameters returned HTTP 500. The successful
Myles Straw response contains 65 distinct pitch IDs with game IDs and dates:
32 for-side rows (14 challenges plus 18 missed overturn opportunities) and
33 against-side rows (15 plus 18). The corresponding full-season leaderboard
has 262 and 453 legal opportunities, respectively. Thus these 65 detail rows
do not enumerate the complete 715-decision population. Dates permit filtering
this supported subset, not reconstructing the omitted eligible decisions.
A requested single-day leaderboard response also contained 69 candidate takes
for Straw and was not accepted as a valid one-day result. The date-interface
behavior remains unresolved; it is not evidence that MLB lacks the data.

The detail service additionally supplies `original_isStrike_ump`. For the
matched 822773 PA 40 pitch it explicitly reports an original strike, alongside
the overturned review and retained final Ball. This is direct original-call
evidence, but it is outside RV2's frozen field selection and does not authorize
changing the currently generic original decision. The successful detail
response SHA-256 is
`b128947405a8932849ae7ae56f5e55d6ff917c5080365fa56803df4a8e5a25cc`.
No bulk collection or executable source change was performed.

The [official replay database](https://baseballsavant.mlb.com/replay) embeds
`play_id`, date, team IDs, review category and overturn status behind its visible
table. The two KC/TOR observations on August 25 join exactly to retained MLB
events: affirmed outfield fair/foul review
`c1415c68-c1f4-30b5-b950-81acdc526025` at PA 11, and affirmed umpire tag review
`31d63bee-b632-3456-b321-5cf1390ddc21` at PA 83. Stable event correspondence is
therefore available without a date/name-only identity guess. The embedded
batter and pitcher names do not identify which runner's tag decision was
reviewed when several runners participated. Neither does this completed-review
table enumerate never-reviewed eligible decisions. No traditional mechanism
is inferred from a false ABS flag. The inspected page SHA-256 is
`4ce2c12009d81c360adbb8c19e6bcb07b59b4d7b587b10b97c653ab9d2131ed9`.

Review Dependence still needs the exact legal-decision population. The Savant
gamefeed supplies a game-level `hasAbs`, not a per-pitch outage/remaining-token
history in the inspected fields. Retained challenge events and the official
rules can determine remaining tokens when the event inventory is complete;
they cannot prove continuous technical availability. Traditional categories
also have fact-specific eligibility conditions beyond coarse result labels.
Keep these remaining fields explicit while implementing the supported ABS
review source. No metric-definition change, pooled mechanism, all-pitches
denominator or zero-outage assumption is proposed.
