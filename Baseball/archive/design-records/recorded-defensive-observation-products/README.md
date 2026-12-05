# D4: recorded defensive observations for the two public cards

Status: accepted by Carter Beau Benson on December 5, 2026, before implementation.
See [the decision](user-decision.md). The existing strict defensive metrics remain
unchanged. The reviewed product choice below is retained. The existing
[D1 world-side shape](source-independent-mermaid.md) is reproduced unchanged;
this decision adds no RDF pattern.

## Why this needs a decision

The [accepted act-count definition](../defensive-act-count-2026-09-30/README.md)
requires complete acts and agents in each applicable play. The
[complete-player policy](../player-metric-presentation-2026-09-15/complete-player-ranges-2026-09-28.md)
does not permit replacing a player's full record with their known plays.
Counting only the recorded performances is therefore a different observation
population, not a correction already authorized by those decisions.

The December 5 retained inspection of game 823244 found 85 contact events:
17 complete catches, 12 groundouts with three supported acts each, and 56
contacts without selected defensive acts. Its existing D1 proof conforms for
53 selected acts across 29 plays; it does not establish that those plays contain
every actual defensive performance. The groundouts' terminal touch remains
unresolved. Ordinary fouls are among the contacts without described acts.

## Proposed public products

If approved, the two public defensive cards would display **Recorded Defensive
Acts** and **Recorded Defenders Involved**. They would use separately identified
analytical products; existing `resolution-depth` and `defender-breadth` results
and definitions would remain available unchanged. Do not silently return the
new observations under a strict metric's identity.

For each selected-range contact play, collect its explicitly supported,
already promoted Fielding Attempt, Catch Attempt, Throw and Tag Attempt
individuals and their actual agents. Use the existing accepted identities,
persistent roles and play membership. A catch also typed as fielding counts
once; distinct repeated performances count separately. Strict order is not
required.

| Product | Play value | Player's selected-range value |
| --- | --- | --- |
| Recorded Defensive Acts | Number of distinct recorded supported acts | Sum of these play values divided by the number of recorded plays in which that player is an actual agent |
| Recorded Defenders Involved | Number of distinct recorded supported agents | Sum of these play values divided by that same player's recorded participating-play count |

A qualifying groundout with fielding, throwing and catching would contribute
three recorded acts, even if another actual act is not documented. It does not
assert that only three acts happened. A person participating in two acts in one
play receives that play once in their average, consistent with the accepted
[player presentation](../player-metric-presentation-2026-09-15/user-decision.md).

Only verified selected-act evidence is eligible. The current source/graph
checks must still reconcile the recorded act inventory, identities, agents,
roles and membership. A known missing or conflicting recorded act cannot be
dropped to improve coverage. Such defects still withhold affected player
records. An incomplete inventory of **actual** performances is the proposed
scope change; it does not waive the integrity of recorded facts.

## Qualification and visible coverage

Keep the existing minimum formula: `max(3, ceil(G / 10))` participating plays,
where `G` is complete applicable team-game exposure in the selected range.
The observation counted toward that minimum is explicitly a recorded
participating play under this proposal. Do not introduce a PA minimum or lower
the threshold to fill five places.

Show each player's observation count and label the averages as recorded
observations. Show selected-range contact coverage separately: contacts with
eligible recorded acts, contacts without them, and contacts withheld because
their recorded evidence is defective. That is contact coverage, not a claim
that all actual acts or agents have been observed. Never assign an unobserved
contact to particular players merely because they are on the roster.

No recorded participating plays means **no observed sample**, not a zero score.
Below-minimum players can remain visible in details as unqualified. The chosen
date range remains intact; no fallback to a smaller period is allowed.

Narrative coverage varies by play type. These averages describe documented
plays in which a player participated; they do not establish defensive skill,
complete workload or an unbiased sample of all defensive actions. Completing
this recorded-data product does not close the strict metrics' outstanding
full-population requirement.

## PAQ-2.1 and implementation scope

**Recommended:** keep PAQ-2.1's current strict defensive tie-breaker and reference
population unchanged. Do not feed recorded-act counts into that dimension,
substitute zero, or treat unknown defense as inapplicable. Changing PAQ-2.1 to
use a recorded-observation dimension would require a separate explicit decision.

| Existing input or product | Proposed disposition |
| --- | --- |
| Promoted defensive acts, agents, roles and play membership | Reuse accepted facts and existing selected-act conformance evidence |
| Contact inventory, game dates and roster/team exposure | Reuse existing RDF-derived evidence for scope and coverage |
| Unrecorded acts, agents or chronology | Remain unknown; no inference, zero filling or credit-to-act conversion |
| Strict defensive products and PAQ-2.1 | Preserve their definitions, identities and completeness requirements |
| Recorded aggregates and public card selection | Prepare through existing SPARQL/SQL/NiFi owners only after acceptance |

This proposal adds no ontology term, object property, source acquisition, RML
mapping, source-validation waiver or new pipeline lane. It authorizes no RDF
rebuild. It changes the public analytical population and its presentation only.

## Complete choice for review

| Choice | Result and tradeoff |
| --- | --- |
| Adopt the two recorded-observation cards, preserving strict products and PAQ-2.1 | Usable averages from verified existing acts, with explicit sample and coverage limits; they answer a narrower question than complete defensive-action averages |
| Retain only the current strict cards | Preserve the original public question; rankings remain unavailable wherever complete applicable acts or agents are unresolved |

The proposed acceptance would cover both recorded formulas, their participating
play population, the unchanged minimum formula applied to those observations,
coverage disclosure, separate product identities, and the strict PAQ-2.1
boundary together. No part is accepted by publication of this draft.
