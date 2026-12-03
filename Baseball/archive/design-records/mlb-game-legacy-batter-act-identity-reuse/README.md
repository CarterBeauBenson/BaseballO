# Q4L: preserve an existing Batter Act when completing its PA's participants

Status: **accepted**, December 3, 2026. The user explicitly answered
**Approve Q4L**. This decision is published separately before implementation.
No ontology terms or properties are introduced.

## Accepted decision

**Accepted Q4L:** preserve a previously promoted Batter Act's IRI when its exact
PA, person, persistent role and actual-action membership establish that it is
the same uninterrupted participation now described by the reconciled source.
Adding another actual batter must not rename or duplicate that existing act.
Authorize NiFi to complete this bounded family among **2026 regular-season
offensive exclusions**, using verified retained inputs and the exact matching
conditions below. **822918 / PA 48** is the worked witness: retain Crawford's
existing generic Batter Act and all its links; add only Robles's missing
participation and role dependencies, the accepted Q5 automatic-strike pattern,
and EG4N official-PA credit. Identical supported cases do not need another
per-game approval. Use the same identity rule for future independently
authorized targeted additions.

This is an **identity-policy clarification**. [Q4](../../../archive/design-records/substituted-batter-participation/README.md)
currently chooses a generic act IRI for one actual batter and person-suffixed
IRIs for multiple actual batters. Its current serialization therefore changes
Crawford's expected IRI when Robles's previously omitted participation is
recognized. The existing act has not become a different act. The proposal
preserves that identity rather than treating the added participant as a reason
to create another Crawford act.

## Evidence and the exact missing dependencies

[evidence.json](evidence.json) records exact hashes, runtime-relative paths and
selected existing triples. No excerpt is an ingestion input.

- Full retained source: `pipeline/quarantine/mlb-game/822918/ebb2346d63f34dc1bd590b52a352bded/input.json`,
  SHA-256 `c139ec36753fb8d41974ef3106f3d629e7abf2ed14d79cfa74252a4d35971756`.
- Current promotion: `pipeline/evidence/nifi/game-promotion/822918/706e447bc64a416a97d9d904b4f58eda.json`,
  SHA-256 `67a2726496d63a90611ed32db39aec2b3b7dbdde72b0ee9bbb3491981f8d7008`.
- Its retained authoritative RDF is `pipeline/evidence/mlb-game/822918/706e447bc64a416a97d9d904b4f58eda/authoritative-with-addition.nt`,
  SHA-256 `e71c0ec6bfb4a709c3ce88ed0aaf0a5e58557605db8b995830b445c7e155daa4`.
  That hash matches the promotion's retained RML manifest. This is an inspection
  of existing promotion evidence, not a new graph export or rebuild.

For brevity, `PA` below is
`https://baseballontology.org/data/game/822918/plate-appearance/48`.

| Fact | Existing graph | Proposed action |
| --- | --- | --- |
| `PA/batter-act`, Crawford 641487, his persistent Batter Role and PA membership | Present; type, participant, realization and containment agree | Preserve this exact act and every existing link |
| Crawford's swings at `336a9690-5345-310e-ba4d-5252902c8d09` and `d4d0838f-35d9-378d-aa9e-b4389a950485` | Both are parts of the existing generic act | Preserve; do not remap actions or pitches |
| `PA/batter-act/641487` | Absent | Do not create it |
| Robles 645302 Person and team Player Role | Present | Reuse |
| `PA/batter-act/645302` and Robles's persistent Batter Role | Absent | Add the supported act, role, role-stasis dependencies and PA containment through existing Q4 maps |
| Automatic strike with play ID `ba29a802-6edc-41ba-95cd-99ff5c48a55d` | Its process, judgment, decision and record pattern are absent | Add only the existing Q5 selection and supported dependencies; no Pitch Act |
| Official PA credit for Crawford | Absent; PA and credited Person already exist | Add the four existing OfficialPA maps after identity/dependency reconciliation |

The retained source establishes Robles's automatic strike at event 1, followed
by the actual-batter replacement at event 4 and Crawford's three delivered
pitches. The initial event-0 lineup replacement supplies no Canzone Batter Act.
[EG4N](../../../archive/design-records/mlb-game-initial-batter-credit-normalization/README.md)
already accepts that distinction and Crawford's official credit. Robles still
has zero official PAs; actual participation does not change that count.

**The four credit maps alone do not complete this repair.** B1 expects both
actual participants, and its exact act inventory also rejects a duplicate
Crawford act. The missing role/act and award pattern must be addressed within
the same targeted repair and its owning checks.

## Generic identity rule and refusal cases

1. Reuse the existing complete source reconciliation, operative-review,
   uninterrupted-participation and assigned-action selections. No identity is
   inferred solely from the final matchup, an official PA total or an IRI's text.
2. Bind the proposed reuse to the current promotion and the exact retained RDF
   witness. The candidate must be the unique existing Batter Act for this PA
   and person, realizing that person's existing Batter Role. PA containment,
   participant and role bearer must agree.
3. Its existing assigned swings/bunts must belong to this person's same
   uninterrupted participation under the complete retained source. Preserve
   those links and every existing pitch assignment. An empty action set alone
   does not prove participation; accepted source evidence must establish it.
4. Keep the candidate's exact IRI. For a supported participant with no existing
   act, use the existing Q4 person-specific identity. Record the reused identity
   in the source-owned repair evidence and use it consistently in scoped RML,
   B1 expectations and subsequent admission refreshes.
5. Refuse conflicting PA/person/role assertions, multiple competing act IRIs
   for one participation, ambiguous or repeated stints, unaccounted actions,
   conflicting source revisions, or an unverified promotion. Do not merge,
   delete, rename or invent an equivalence assertion to resolve a conflict.

Ordinary new-game serialization stays unchanged. Retrospective discovery is
limited to existing prepared 2026 regular-season offensive exclusions. Each
request must meet **all** of these conditions:

- One unique legacy Batter Act belongs to the terminal actual batter; its
  existing pitch/swing/bunt membership agrees with that person's reconciled
  uninterrupted participation.
- The additional actual batter has an explicit, supported Q5 automatic count
  award and **no delivered pitches**. The source reconciles exactly the
  accepted Q4/EG4/EG4N official-credit chain and independent official totals.
- No old child action conflicts or needs reassignment; no competing act or
  repeated actual-batter stint requires merging, renaming or deletion.
- The exact complete retained input is available and hash-matched, and the
  current promoted graph corroborates the reused identity. NiFi records the
  selected PA, people, event indexes, source/promotion hashes and exact maps
  in the existing owner's immutable request before execution.

Missing retained input, an additional batter with delivered pitches, conflicting
membership or any other nonmatching legacy-act case remains out of scope.
Discovery does not authorize API acquisition, a season remap or automatic
identity changes throughout the graph. The general identity rule may be reused
elsewhere only within an independently authorized execution scope.

## Source-independent pattern and field inventory

```mermaid
flowchart LR
  PA[Plate Appearance] -->|BFO has part| A[Existing later Batter Act, same identity]
  PA -->|BFO has part| B[Missing earlier Batter Act]
  A -->|BFO has participant| P[Later Person]
  B -->|BFO has participant| Q[Earlier Person]
  A -->|BFO realizes| R[Later person's persistent Batter Role]
  B -->|BFO realizes| S[Earlier person's persistent Batter Role]
  R -->|BFO inheres in| P
  S -->|BFO inheres in| Q
  X[Existing Swing Act] -->|BFO part of, preserved| A
  PA -->|BFO has part| C[Automatic Strike Process]
  C -->|BFO has part| J[Strike Judgment Act]
  J -->|CCO has output| D[Strike Decision ICE]
  D -->|CCO is about| C
  O[Official PA Decision ICE] -->|CCO is about| PA
  O -->|CCO is about| P
```

The full Q5 judgment/rule/record and EG4 scoring patterns remain as already
accepted; this diagram shows their relationship to the preserved act identity.

| Input | Classification | Use |
| --- | --- | --- |
| Existing act/PA/person/role and action membership | Already authoritative; identity/join-only | Select the same existing act; not a new source assertion |
| Complete retained substitution/event identities and count award | Already supplied; mapping coverage debt | Reuse Q4/Q5/EG4N source selection |
| Reused act IRI for a selected uninterrupted participant | Accepted Q4L identity policy | Override only cardinality-driven renaming of an established identity |
| PA credit and original individual/team totals | Already supplied/accepted | Existing scoring assignment and independent B1 constraints |
| New timestamps, unobserved actions or an unknown adjudicator | Unsupported/outside scope | Assert none |

## Feasible implementation boundary after acceptance

Extend the existing `targeted-empty-game-addition.py` owner to discover the
bounded family from prepared exclusions and select only its exact supported
PAs. Its `officialCreditOnly` path currently selects only four credit maps; the
reviewed dependency slice would additionally use `BatterActMap`, `BatterRoleMap`,
`BatterRoleStasisMap`, `BatterRoleStasisIntervalMap` and
`PlateAppearanceCoreContainmentMap` for the missing participant only, plus the
existing `AutomaticCount*Map` family for the explicitly supported awards.
For the worked witness these are Robles and his one automatic strike. Reuse the existing
Person, PA, field, rules and surviving dependencies; map a missing dependency
only when that existing pattern independently supports it.

Use a source-owned prior-identity selection in the targeted context and
retained admission expectations. The recorded Crawford identity must survive
later source-only refreshes; otherwise the next B1 check would reintroduce the
same false missing-act failure. Preserve original source/promotion hashes and
identify the later source witness separately.

NiFi owns the additive mapping, existing source SHACL, exact B1 participation
and count checks, Q5 award checks, promotion, affected admission refresh and
derived game/metric updates. A current conflicting or unsupported dependency
stops this repair and remains explicitly recorded. No full-game RML run,
graph replacement, API acquisition, RDF rebuild, new timestamp, object
property, `owl:sameAs`, action reassignment or duplicate Crawford act is allowed.

Acceptance also authorizes only the matching context/identity and proof
compatibility pins needed to preserve these exact outcomes. Publish the named
decision before implementation. Completion means every matching selected PA
and its players pass their existing owning checks and their prepared rate rows
are published; a passing local test or four new credit-map outputs is not
completion. Nonmatching exclusions remain separately identified rather than
being relabeled as this family's completion.
