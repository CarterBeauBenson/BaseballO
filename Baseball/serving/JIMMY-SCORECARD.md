# Jimmy's scorecard: reference calculation and delivery plan

The [local reference scorecard](http://127.0.0.1:4173/jimmy-scorecard)
reproduces the numerical entries in Jimmy O'Brien's published workbook. It
includes every named player in the selected source sheet, the substitute,
zero totals, exact fractions, and each entry's source cells. This is a usable
reference calculation, not a season leaderboard or a claim that the underlying
game has been independently reconciled.

## Source and attribution

- Primary source: [Jimmy 3 Things Scorecard](https://docs.google.com/spreadsheets/d/1lLaSNr0QLMFnHk5purOTr0GSOLM_rCDFCp3c-TbzdYI/edit).
- Explanation: [Jazz Chisholm Jr. could benefit from learning this statistic](https://www.youtube.com/watch?v=0JiQMywjFRA), Jimmy's Three Things.
- Examined [XLSX export](https://docs.google.com/spreadsheets/d/1lLaSNr0QLMFnHk5purOTr0GSOLM_rCDFCp3c-TbzdYI/export?format=xlsx)
  on December 3, 2026; SHA256
  `668ecdddb8cd986ad7d65edccd597f3235cd6c007710c9280f44eaf2f170a5bb`.
- Selected sheet: **WS Game 1 Home - New Numbers**, exactly as titled by the
  source. Its MLB game identity is unverified; the title is not a game join key.
- The workbook contains other variants. This reproduction uses the selected
  sheet's main player-summary formula, not its experimental fixed-denominator
  sidebar or another sheet's older weights.

BaseballO implements this reference and credits Jimmy's work. It does not claim
Jomboy affiliation or endorsement. [Ninety Feet](https://ninetyfeet.org/about/)
is a separate implementation; its BG+, Net BG and allocation conventions are
not imported as Jimmy's definitions. The historical Sisler inspiration remains
part of the research context, not a claim that these modern formulas have all
been verified against Sisler's original article.

## Verified arithmetic

The current sheet gives weighted points of **2, 1, 1, 2** for the successive
steps home to first, first to second, second to third, and third to home
(`AL2`, `AP2`, `AT2`, `AX2`). These are weighted points, not a literal count of
bases. From an origin to a destination, sum the weights of the crossed steps.
The arithmetic does not itself decide which player deserves those steps.

The available opportunity table is:

| Occupied bases | AV |
| --- | ---: |
| None | 6 |
| First | 10 |
| Second | 9 |
| Third | 8 |
| First and second | 13 |
| First and third | 12 |
| Second and third | 11 |
| Loaded | 15 |

Equivalently, AV is 6 for the batter plus 4 for a runner on first, 3 for a
runner on second, and 2 for a runner on third. The moment at which that base
state is measured still needs a general rule.

The three entered channels are **BAT**, **MOV**, and **RUN**. The source's
per-entry sum adds all three. Its main player percentage is:

```text
gained = sum(BAT) + sum(MOV) + sum(RUN)
available = sum(AV)
BG% = 100 * gained / available
```

Aggregate the integer numerator and denominator before dividing. Do not average
entry percentages. RUN is included in gained; this source does not add a
separate running-opportunity denominator. Counts for 7+, quality outs, and
two-strike fouls sit beside the percentage and are not added to its numerator.
Do not add an out penalty or league/park normalization to this formula.

The reference reader leaves an absent denominator unavailable. Blank source
channel cells remain visibly blank, although they contribute zero to the
worksheet's SUM. That is spreadsheet arithmetic only: a blank does not prove
that a real play had no contribution, and this behavior must not become a
missing-evidence rule in production scoring.

## Complete reproduction of the selected sheet

All ten named players and all 35 entries with AV are included. Columns 1–11
represent innings, not the player's numbered plate appearances. No season
qualification is applied to this source-example table.

| Player | BAT | MOV | RUN | Gained / available | BG% |
| --- | ---: | ---: | ---: | ---: | ---: |
| William Contreras | 6 | 2 | 0 | 8 / 26 | 30.7692% |
| Christian Yelich | 4 | 4 | 0 | 8 / 34 | 23.5294% |
| Cooper Pratt | 3 | 1 | 2 | 6 / 29 | 20.6897% |
| David Hamilton | 3 | 2 | 0 | 5 / 26 | 19.2308% |
| Jackson Chourio | 4 | 1 | 1 | 6 / 32 | 18.7500% |
| Brice Turang | 4 | 2 | 0 | 6 / 36 | 16.6667% |
| Sal Frelick | 2 | 0 | 1 | 3 / 22 | 13.6364% |
| Jake Bauers | 2 | 1 | 0 | 3 / 32 | 9.3750% |
| Garrett Mitchell | 0 | 0 | 0 | 0 / 40 | 0% |
| Gary Sanchez | 0 | 0 | 0 | 0 / 12 | 0% |
| All named players | 28 | 13 | 4 | 45 / 289 | 15.5709% |

Each individual summary matches the workbook. The footer there excludes
Chourio: `DL60` sums `DL10:DL59`, and the corresponding gained formula also
starts below his row 6. It displays 39/257. The reproduction totals all ten
players, 45/289, and explicitly discloses that correction.

Two additional draft defects are recorded for future implementation:

- Blank-template `DM6` divides the next player's `DL12/DK12`. The filled
  current-weight example correctly uses each player's own totals.
- Hamilton has QO marks at `P57` and `BN57`, while `DP54` counts the string PO
  and displays zero. No auxiliary QO total is published by this reference page.

## Worked entries and what they establish

| Source entry | Entered calculation | Supported conclusion |
| --- | --- | --- |
| Yelich, inning 1; triple at `H19` | AV10 (`F23`), BAT4 (`H23`), MOV4 (`J23`): 8/10 | The entered three-base batting progress has weight 4, and the moved-runner channel contributes to the same numerator. |
| Frelick, inning 2; single and steal | AV6 (`P53`), BAT2 (`R53`), RUN1 (`V53`): 3/6 | Running credit can accompany the hitter's batting entry. |
| Hamilton, inning 2; sacrifice bunt | AV10 (`P59`), BAT0, MOV1 (`T59`): 1/10 | Advancing another runner can earn points while the batter makes an out. |
| Hamilton, inning 5; double, then X9-5 | AV6 (`AT59`), BAT3 (`AV59`): 3/6 | This source retains the double's points despite the subsequent out. It does not establish every extra-base/out allocation rule. |
| Pratt, inning 8; FC 5-4 at `BZ43` | AV11 (`BX47`), BAT1 (`BZ47`), MOV1 (`CB47`): 2/11 | The entry is reproduced exactly. Neither BAT0 for every FC nor the normal first-base weight of 2 explains its BAT1. |

For comparison with our original contribution metric, assume a hypothetical
fully evidenced PA with empty bases and no independent events:

| Outcome | Jimmy weighted movement arithmetic | BaseballO Plate Appearance Contribution |
| --- | --- | --- |
| Single, batter stays at first | 2 gained / 6 available = 33.3333% | (1−0)/(4−0) = 1/4 |
| Home run | 6 / 6 = 100% | (4−0)/(4−0) = 1 |
| Ordinary strikeout | 0 / 6 = 0% | −1/(4−0) = −1/4 |

These hypothetical comparisons explain the difference in meaning. They do not
come from the live season or authorize changing either collection's rules.

## Remaining definition decisions

These are source-rule gaps, not assertions that the graph lacks the events:

| Gap | Evidence and exact decision needed |
| --- | --- |
| FC and error allocation | Explain Pratt's BAT1 and specify the general treatment of reaching/advancing on FC, primary and secondary errors, and any retained positive credit. |
| Splitting advancement | Determine how much extra advancement belongs to the batter's MOV versus the runner's RUN, including a later out. A named hit does not establish this split by itself. |
| AV timing | Specify PA-start or decisive-event state when a steal, pickoff, wild pitch, substitution, or other event intervenes. |
| Running attachment | Specify which batting entry, if any, receives later running, especially across substitutions and for players with no PA. |
| Supporting counts | Establish Quality Out, the intended 7+ and two-strike-foul counting units, and whether a complete QAB metric is intended. The worksheet's marker columns are insufficient to invent that composite. |

The main AV-based ratio is directly evidenced; the fixed 17×PA sidebar is an
experiment, not a reason to silently substitute a different denominator.
Our existing presentation policy remains settled: gross totals include every
applicable player; batting rate rankings require at least one PA in 40% of
selected team games, rounded up. A zero denominator cannot produce a rate.
Those display choices do not need to be asked again. The open running question
concerns attribution and attachment of the underlying points.
The user's adoption direction does not resolve unpublished rules. If BaseballO
chooses its own answer, label that version as an adaptation and keep it separate
from the faithfully sourced reference. Do not invent Jimmy's intent.

## Existing-graph implementation path

The reusable boundary is the neutral evidence already read by
`metric_suite.evidence_query`: `suite-evidence.rq`,
`runner-movement-evidence.rq`, and `runner-location-evidence.rq` under
`sparql/metrics/`. They provide participant identities, official PA credit,
movement endpoints, outcomes, acts and supported base-state facts.

Do not rescale TFS or use its `creditProgress`, `creditOut` or
`creditedDistance` choices as Jimmy's attribution. Those already embody
BaseballO's different definitions. Complete binary Empty Games results also
do not establish every exact movement amount.

After the remaining rule choices are settled, the existing Dashboard SQL owner
can read cached neutral RDF answers, calculate this collection separately, and
prepare per-player/game sums plus per-entry explanations. Publish those through
the existing immutable SQL mechanism. Date selections pool prepared numerators
and denominators; they must not run SPARQL or reconstruct plays on a request.
No new service, source ingestion, ontology vocabulary, or RDF rebuild is needed
for that engineering path. Any actual missing fact is assessed separately.

## Deliverables and finish lines

| Delivery | Observable finish line | Current state |
| --- | --- | --- |
| Reference scorecard | All named source players, all entered AV rows, exact sums, inspectable cells, disclosed source discrepancies, downloadable reproduction | Implemented at `/jimmy-scorecard`; 10 players and 35 entries. |
| Automated Jimmy collection | Settled allocation rules; every applicable player across the full selected season; totals and rates with declared qualification; date filtering; play-level explanations; complete population accounting | Not delivered. Source-rule decisions above remain unresolved. No new season calculation was submitted. |
| BaseballO originals | Every applicable player for each of the nineteen original metrics; existing definitions preserved | Empty Games was complete in the December 3 assessment. Eighteen other populations remain unfinished. |

Passing tests, fixing one case, launching NiFi, or producing a partial ranking
does not complete the automated collection. A finished source-example tool is
reported as that tool, never as a populated season metric. Delivery claims must
name the observable result and its actual scope.
