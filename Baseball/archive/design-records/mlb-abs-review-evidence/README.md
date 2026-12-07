# RV2: explicit ABS review evidence

Status: **accepted December 6, 2026**. The detachable source product and explicit
cross-source event-identity rule were approved; see [user-decision.md](user-decision.md).
The decision is published before implementation. Research reads preceded this
record; no acquisition, mapping execution or promotion is performed by it.

## Decision requested

Approve using MLB's public Savant gamefeed's explicit ABS challenge observations
to identify the ball/strike mechanism of existing reviews. Begin with the
five witnessed reviews in game **822773**, then let NiFi incrementally complete
the same supported pattern for already promoted **2026 regular-season games**.
Reuse the existing metric definitions and canonical MLB-game review identities
through the exact post-promotion correspondence below. No new ontology classes,
properties, RDF replacement, other-season ingestion or whole-game remapping is
proposed.

This would supply the missing mechanism and player evidence for the **ABS side
of Review Overturns**. It does not declare the traditional side complete or
complete Review Dependence's population of legally eligible, never-reviewed
decisions. No appearance minimum is imposed; actual metric applicability and
complete selected-range participation remain distinct requirements.

## Competency questions and answers proposed

1. **What establishes ABS?** An explicitly true `is_abs_challenge` with its
   completed `abs_challenge` record. A final Ball, `MJ`, a named challenger, or
   a false/missing ABS flag alone does not establish this mechanism.
2. **Who performed the challenge, and who was affected?** Keep the explicit
   challenging player separate from the actual batter at that exact pitch.
   The source's batter/catcher/pitcher category supports the challenge agent's
   participation; it does not make that person the reviewing adjudicator.
3. **Which existing review does the observation concern?** Only the unique
   review of that exact game and pitch whose completed disposition, operative
   call and affected batter agree. Section "Identity" makes this a proposed
   cross-source identity decision, rather than an undeclared alias.
4. **What may be absent?** Missing flags, unfinished observations, conflicting
   identity/content and unavailable inputs remain unresolved. Absence of an
   ABS flag does not classify a traditional review or prove no review occurred.
5. **What constitutes a deliverable?** The prepared player/game/mechanism
   numerators and denominators from supported completed ABS reviews, with
   their source population and exclusions visible. A source fixture or graph
   count is an intermediate result, not completion of either review card.

## Official evidence

[Savant gamefeed for 822773](https://baseballsavant.mlb.com/gf?game_pk=822773)
was read once for a bounded research comparison. Its response has SHA-256
`62283c46075f16326a928c1036517970c7abcf3ce99b8bb2f036e5c53a564e80`
and 2,869,955 bytes. The `team_home` and `team_away` arrays contain 324 distinct
pitch IDs and five explicit ABS observations. The five selected IDs all match
the retained MLB-game witness; its older full pitch inventory has 323 IDs, so
the old witness is not claimed to be the current complete response.
[source-evidence.json](source-evidence.json) contains only the selected fields,
their source digest and exact join checks; it is not a rewritten raw response.

| Retained PA / event | Affected batter | Challenger | Completed disposition |
| --- | --- | --- | --- |
| 15 / 5 | Carter Jensen, 695600 | Brandon Valenzuela, 678218, catcher | Overturned |
| 28 / 3 | Isaac Collins, 686555 | Brandon Valenzuela, 678218, catcher | Affirmed |
| 40 / 0 | Myles Straw, 664702 | Myles Straw, 664702, batter | Overturned |
| 61 / 4 | Alejandro Kirk, 672386 | Carter Jensen, 695600, catcher | Affirmed |
| 71 / 0 | Jesus Sanchez, 660821 | Jesus Sanchez, 660821, batter | Overturned |

MLB's [2026 ABS announcement](https://img.mlbstatic.com/opprops-images/image/upload/opprops/jgdgj1bak2bgiskwpdnm.pdf)
establishes the challenge procedure and the permitted player initiators.
The source flag supplies the particular mechanism; the regulation supplies its
meaning. This package does not infer a review agent or an exact review time
from the pitch time, and does not add an original-call subclass to RV1.

The evidence excerpt also names each existing canonical review, original
judgment/input decision, operative decision, disposition and review record.
Their defining triples were checked against the retained authoritative graph
with SHA-256
`6918ec8deca858717fc3220ccdce045ee219f4264147bb071bef36f9b85e4441`.
PA 15 uses the existing PA-level review identity; the other four use the
existing pitch-level M2/RV1 identities. No identity is inferred from a naming
template alone. Completed dispositions are corroborated by the exact retained
`reviewDetails` records and the graph's disposition types.

## Field selection inventory

| Source field / fact | Selection | Use and boundary |
| --- | --- | --- |
| `game_pk`, `play_id` | Identity/join-only | Exact shared game and pitch identifiers, never date/name matching |
| `ab_number`, `pitch_number`, inning/half | Duplicate / corroborating | Check order and PA correspondence; do not replace authoritative MLB-game order |
| `batter`, `pitcher`, `catcher`, team IDs | Already supplied | Corroborate persons and the affected batter; do not create new person authorities |
| Final `call`, `description`, count | Already supplied | Agreement check with the operative counted judgment; no competing count history |
| `is_abs_challenge=true` | Genuinely additional explicit mechanism evidence | Select the particular ABS review; no classification from `MJ` alone |
| `abs_challenge.is_in_progress`, `.is_overturned` | Already supplied disposition, additional corroboration | Require a completed coherent observation; preserve current source revision |
| `.challenging_player_id`, `.challenge_team_id` | Already supplied where retained | Separate challenge agency from affected-player attribution |
| `.challenging_player_type`, `.is_batter` | Additional explicit participation evidence | Reconcile the source's agent category and actual participants; no new Role universal |
| Root `hasAbs` | Additional game-level operational observation | Does not establish uninterrupted availability at every pitch |
| Pitch geometry, edge distances, model scores | Not selected | No new geometric model, strike-zone reconstruction or other statistics |
| Per-pitch challenges remaining / outage status | Unresolved in this inspected feed | Not invented from root `hasAbs` or final counters |

## Source-independent pattern

All classes and predicates below already exist. The proposed 2026 ABS
challenge-regulation individual is a **Baseball Rule**, not automatically an
`ABSEvaluationRule`; that narrower class also requires a modeled evaluation
surface, which is outside this package. Prescription does not supply the
Review Act's type: its evidenced reconsideration and institutional decision
do. The challenger is causally active in the challenge, not thereby in the
adjudication.

The proposed directive individual is
`https://baseballontology.org/data/source/mlb-abs-review/rule/2026-mlb-abs-challenge-regulation`.
It denotes the 2026 MLB ABS challenge procedure documented by the official
announcement, with this product limited to the already promoted 2026
regular-season games. The source mapping may assert prescription by that
exact directive only for an explicit completed `is_abs_challenge=true`
observation. The consumer matches that particular directive and its source
evidence; generic `BaseballRule` typing, challenger participation or a final
Ball/Strike is insufficient. This is not a geometric strike-evaluation rule
or a claim identifying the reviewing adjudicator.

```mermaid
flowchart LR
  Person[Person] -->|bearer of: BFO_0000053| Role[Persistent Player Role]
  Challenge[Player Challenge Act] -->|has agent: ont00001833| Person
  Challenge -->|realizes: BFO_0000055| Role
  Challenge -->|precedes: BFO_0000063| Review[Baseball Replay Review Act]
  Original[Reviewed On-Field Umpire Judgment Act] -->|precedes: BFO_0000063| Challenge
  Original -->|has output: ont00001986| Old[Reviewed On-Field Baseball Decision ICE]
  Review -->|has input: ont00001921| Old
  Review -->|has output: ont00001986| New[Baseball Replay Decision ICE]
  Review -->|has output: ont00001986| Disp[Existing Affirming or Overturning Disposition ICE]
  Review -->|is prescribed by: ont00001920| Rule[2026 ABS challenge regulation: Baseball Rule]
  Record[Baseball Replay Review Event Record] -->|is about: ont00001808| Review
  Record -->|is about: ont00001808| Pitch[Particular Pitch Act]
  Record -->|is about: ont00001808| Challenge
  Record -->|is about: ont00001808| Old
  Record -->|is about: ont00001808| New
  Record -->|is about: ont00001808| Disp
  Disp -->|is about: ont00001808| Old
  Disp -->|is about: ont00001808| New
```

The unknown original call remains generic, as in RV1. The operative decision's
supported final content is preserved. No counted Ball/Strike Process or Call
Act is created or replaced in the authoritative MLB-game graph. No presumed
review adjudicator, new timestamp or source-code-specific class is added.

## Identity: a decision in this package

The Savant feed does not carry BaseballO's Review Act IRI. Existing MLB-game
identities include legacy PA reviews and M2/RV1 operative judgment identities;
they cannot be replaced by a newly invented universal pitch-review IRI.

Proposed policy: the new source owns its observation record ICE and
source-local IRIs for the world-side referents shown in the diagram. The
challenge and review IRIs denote actual Acts and carry those accepted types;
the decision and disposition IRIs denote the actual institutional ICEs.
They are not untyped lookup tokens or observation records disguised as Acts.
The separate source record is about these entities. Game plus exact pitch ID
and component (original judgment, challenge, review, input decision, output
decision, disposition) identify the source-local referents. Persons, persistent
participation Roles, Games and Pitches reuse the reviewed shared identifiers.
Using a second source IRI does not assert a second physical performance;
whether the referent is the existing MLB-game event is established only by
the explicit co-reference criterion below.

The proposed reference stem is
`https://baseballontology.org/data/source/mlb-abs-review/game/{gamePk}/pitch/{playId}/`.
World references use the component suffix; the source record additionally
includes the raw response SHA-256, so a revised observation cannot overwrite
the identity of an earlier record. This source-specific reference policy and
the co-reference criterion are part of RV2's requested review. They are not
pre-existing canonical MLB-game identity rules.

Before minting these world-side IRIs, withhold any input that contains more
than one distinct challenge or review for the same pitch. This source does
not supply an accepted discriminator for a second event. Duplicate copies of
one coherent observation may share the key; conflicting copies or an
ambiguous source revision remain unresolved. A later observation may revise
the record about the same event, but may not silently replace contradictory
accepted content or be treated as a second review under the same key.

After each source independently promotes its own graph, a declared
multi-source SPARQL join may identify the source-local review reference with
the **one existing canonical MLB-game review** only when:

- game and pitch IDs agree exactly, and the existing review record identifies
  that pitch;
- completed disposition and final operative Ball/Strike content agree;
- the particular pitch's actual batter agrees, separately from challenger;
- neither source contains a competing review of the same decision or a newer
  contradictory revision.

The existing MLB-game Review Act remains the metric identity. The source-local
reference and both source hashes remain in derived provenance. This is an
explicitly proposed event co-reference criterion; it does **not** authorize
`owl:sameAs`, automatic RDF merging, changed existing IRIs, or identity from a
matching PA alone. Multiple matching decisions stay unresolved. The derived
row selects the existing canonical review IRI once and retains the matching
source-local IRI as provenance; it never counts both IRIs as two reviews.

The first fixture must establish that this proposed identity pattern can be
expressed with the accepted terms and current identities. If it cannot, stop
that case and report the exact identity gap; do not substitute a boolean label
or an untyped identifier for the Review Act/Rule pattern.

## Detachable product and bounded execution

Following acceptance, `mlb-abs-review` would own the declared public Savant
gamefeed input, its source contract, context, RML, source-specific SHACL,
named graph product and source-isolated NiFi processing. No placeholder module
or executable artifact is created by this review. Both sources remain usable
independently. RML and source SHACL do not read or constrain another source;
the exact identity/content join occurs only after independent promotion.

Start with the already inspected 822773 input as a one-game fixture. If its
selected graph and post-promotion join pass, the same acceptance would permit
NiFi's bounded incremental acquisition and processing for matching already
promoted 2026 regular-season games through the selected season cutoff. Retain
input hashes/manifests; retire successful transient input under normal source
policy. No MLB-game API reacquisition or RDF rebuild follows from RV2. Failed,
missing or contradictory records retain their localized exclusions.

The source-owned observation census must account for all returned candidate
reviews, including unsupported rows. It must not turn query success or a
root `hasAbs=true` flag into population completeness. Reuse existing owning
SHACL and materialization mechanisms; no new global validation framework.

Consumers are the multi-source review evidence query, existing review reducer,
prepared player/game/mechanism rows, and the `other` SQL family's review cards.
The accepted denominator for Review Overturns is its completed review population;
the affected batter is used for ABS display, never the catcher by default.
No appearance minimums apply. Independent metrics are not dependent on this
new source's availability.

## Explicit remaining gaps

**Review Dependence:** MLB's official [opportunity definition](https://baseballsavant.mlb.com/abs-metrics-documentation)
requires an adverse called pitch, remaining challenge and operational
availability, excluding position-player pitching. The inspected gamefeed
does not expose each never-reviewed pitch's complete eligibility state.
The leaderboard's aggregate opportunity totals do not establish those exact
decision identities. RV2 does not adopt aggregates as a replacement denominator.

**Traditional replay:** the [official replay table](https://baseballsavant.mlb.com/replay)
has completed review categories and dispositions. It does not enumerate every
never-reviewed legal decision or supply unique affected-runner attribution in
the inspected rendering. These source and mapping gaps remain separate; a
false ABS flag is not a traditional-mechanism assertion.

Suggested approval question:

> Approve RV2's explicit MLB ABS evidence product and exact cross-source review
> identity rule, starting with game 822773 and then NiFi's bounded incremental
> completion of existing 2026 regular-season games? This preserves existing
> RDF and metric definitions, adds no classes or properties, and supplies the
> ABS side of Review Overturns. Traditional classification and Review
> Dependence's never-reviewed eligibility remain separate unresolved work.
