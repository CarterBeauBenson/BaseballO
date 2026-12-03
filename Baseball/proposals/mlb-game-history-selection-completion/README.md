# H6: complete independently supported runner-history selections

Status: **under review**. This package proposes four separately reviewable
corrections to the frozen MLB Game history selector, plus additions in exactly
games 822753, 822805, 824213, 824295 and 824807 from their retained inputs. It records no approval. No ontology
term, object property, lifetime identity policy, source acquisition, graph
replacement or new NiFi lane is proposed.

## Decision requested

1. **H6A — a tying run earlier in the final PA.** Allow the existing Q8
   game-ending boundary when an earlier explicitly counted action in that PA
   ties the game and a later terminal event supplies the winning counted run.
   Reconcile the earlier action's explicit score totals, all scoring rows and
   final totals. Before the terminal event the home team must still be tied
   or behind. Keep the current terminal event ID and observed game endpoint;
   Final status or source ordering alone is insufficient.
2. **H6B — dependencies of each completed history.** When a fully reconciled
   half has only explicitly inverted event-clock pairs as its remaining
   defect, select an already completed scoring/out history whose own direct
   entry and termination anchors have independently valid original clock
   pairs. Preserve all half-level issues and every history needing an invalid
   endpoint. A missing internal episode clock does not by itself invalidate
   independently supported whole-history endpoints. No timing or precedence
   is inferred for that internal episode.
3. **H6C: independently complete earlier halves in called final games.**
   When the only source-wide failures concern an absent zero-observed-run
   total or incomplete play in the called game's final half, preserve those
   diagnostics and exclude that entire half. Run the unchanged full runner
   reconciliation on earlier halves. Select only the histories it independently
   completes. Do not fill the absent total, complete the interrupted play,
   close the final half, or certify global source/population completeness.
4. **H6D: overlap with a reconciled intentional-ball award suffix.** Allow
   the recorded bounds of a uniquely associated wild-pitch/passed-ball action
   to overlap the later no-pitch intentional-walk award records when the
   existing W3 selector reconciles their complete counter suffix and the
   existing history selector reconciles all runner and out effects. Preserve
   every observed clock. Do not treat the awards as delivered pitches or
   infer strict temporal precedence.
5. Select only the 73 listed supported history candidates and their existing mapping
   dependencies in these five retained games through the existing history
   repair worker. Compare the selected triples with the current graph and add
   only those absent; the preview is not an audit that all candidate triples
   are missing. Preserve unrelated RDF and all original source bytes.
   Update the exact context/freeze/history-owner compatibility pins needed
   for this named correction; retain prior valid proofs under their original
   producers. Future games use the same generic selector without game-ID
   branches. Wider targeted repair inventory remains NiFi-owned under its
   already accepted discovery scope, not a corpus rebuild.

The review-only [selection.patch](selection.patch) changes no executable
file. Its baseline context hash and exact source/RDF witnesses are in
[source-evidence.json](source-evidence.json). The proposed selector was
evaluated in memory on only those five retained inputs, preserving all prior
accepted history keys and memberships. No RML, SHACL, proof or promotion job
was executed to prepare this review.

## Accepted foundation and exact new selection

[Q8](../../archive/design-records/walkoff-runner-boundary/README.md) says:
“Reconcile the actual outs and final counted runs, and use the supported game
boundary.” It retains full half/source reconciliation, identities, operative
outcomes, substitutions, reviews and timestamp support. The current selector
additionally requires **every** scoring row in the final PA to belong to its
last event. H6A removes only that extra restriction for the explicit earlier
score transition described above. Earlier winning runs, unexplained totals,
missing action clocks and unsupported runner histories remain refused.

[T1](../../archive/design-records/mlb-game-clock-conflict-isolation/README.md)
requires omission of both contradictory timestamp measurements and says:
“Evaluate each existing runner-history and metric admission against its
actual dependencies.” The current selector withholds every history in the
half after any bad event clock, including completed histories with independent
endpoints. H6B selects those specific completed histories. It does not accept
the inverted interval or certify the half's entire runner population.

[C1/C2](../../archive/design-records/metric-source-c1-operation-2026-09-14/c1-c2-design.md)
already provides the personal Process, its episode membership and supported
interval. Its diagram expressly adds no precedence between consecutive
episodes. The accepted
[overlap decision](../../archive/design-records/metric-repair-scope-2026-09-30/answers.md)
preserves clocks and rejects array position as sufficient ordering evidence.
No H6 correction relaxes source/runner-chain reconciliation or introduces
strict temporal precedence, a guessed endpoint, a fabricated out or erosion.

H6B is deliberately bounded to already completed score/out histories with
unique direct event entry/termination anchors. It does not newly resolve
administrative endpoint ambiguities, unresolved reviews, missing stable
anchors, arbitrary time-order failures, missing PA clocks or active histories
whose closure is itself unsupported.

H6C is an additional source-selection decision, not an implied expansion of
[EG6C](../../archive/design-records/mlb-game-empty-game-final-boundaries/README.md),
whose called-game resolution census is expressly for Empty Games only.
[Q6](../../archive/design-records/mlb-game-quarantine-boundaries/README.md)
already preserves independently conforming RDF despite these exact source
issues. H6C requests per-half dependency isolation for the separate history
selector. The original source status remains `inconsistent`; the original
issue list and excluded final half remain visible. The draft permits only a
Final/F/FR called game whose blocking issues are exactly confined to that
last half and have the two named forms. Every other source mismatch still
blocks selection. Its discovery/worker adjustment consumes only the exact
retained full witness, with no API fallback for this scope.

## Worked witnesses and exact addition inventory

### 822805: bottom ninth, PAs 64–66

The previous PA leaves Philadelphia ahead 2–1. In PA 66, action 8 explicitly
records a wild pitch and Myles Straw's counted tying run, with away/home totals
2–2. Terminal pitch 9 records Brandon Valenzuela's single and Daulton Varsho's
winning run. The final PA result and linescore are 2–3. The terminal event
`62214e60-8430-3c69-93c1-4d5273088605` ends at
`2026-06-10T01:37:25.073Z`, exactly the existing game endpoint. Actual outs are
zero; no third out is invented.

Both pinch-runner transitions already reconcile under C3. All five lifetimes
keep the existing source-derived entry/termination identities:

| Runner | Terminal kind | Episodes | Proposed lifetime key |
| --- | --- | ---: | --- |
| 660821 | replaced | 1 | `7c0ce8a2b9c12d355cc5adaeacb6d5dc31ef118059a124af5f5a6044300262fb` |
| 682818 | replaced | 1 | `5ed8a71a225a2d2f1a46b96f190c32369c78f32116cd9e458cfb31099ae96af3` |
| 664702 | score | 3 | `7e938e1d11311985abe6e6107e24d952b8ae39caab9f51b441dbf6569d9d9b74` |
| 662139 | score | 3 | `7d56eaff6197619b15babbc5bedb690932b9b32948b703025878b891e3d0b2c0` |
| 678218 | game-ended | 1 | `5878cca159a34a7c6158614ce87344c7a40e6139f25145d7aa9b5a635ef27d1e` |

This resolves the missing histories associated with Reach PA 65's three
runner episodes. The last runner's game-ended lifetime uses Q8's existing
endpoint and does not add a Run or Out.

### 822753: top seventh, PAs 48–52

PA 49 event 7 has start `2026-04-08T21:52:44.346Z` and end
`2026-04-08T21:52:35.327Z`. This is the original T1 worked conflict. Both
measurements remain withheld.

| Runner | Independently supported interval bounds | Proposed lifetime key |
| --- | --- | --- |
| 802139 | Entry PA 48 event 8, `21:49:51.034Z`; scored PA 50 event 6, `21:55:26.811Z` | `9bd12e5ba6959711ee958e52f5044b12168721fabb36e6c85145279c8dc117f4` |
| 676475 | Entry PA 50 event 6, `21:55:15.549Z`; out PA 52 event 3, `21:59:37.565Z` | `6e0fddecf1cdd10fa13e84c8ce1c766b7e0b513ef68b38cd186a75ef7518fd27` |

Runner 802139's internal advance in PA 49 remains supported by the reconciled
runner/result evidence while the associated event has no usable clock pair.
That episode's timestamps are not the personal whole's entry or exit bounds;
H6B adds only its existing episode membership. Runner 676475 enters after the
conflict and has both independent endpoints. Their six supported episodes can
join the two personal histories.

**Runner 671056 stays withheld:** its entry is the contradictory event itself.
Its three episodes, including two in Reach PA 50, do not acquire a history
from this proposal. The half remains withheld/incomplete. Thus this proposal
improves PA 50's supported histories but does not claim that PA or all Reach
players become complete.

### H6C: 824295 and 824807 called-rain final halves

Both source responses explicitly report Final/F and `statusCode=FR`, with
`detailedState=Completed Early: Rain`. The existing selector returns before
examining any half because its source status is globally inconsistent.
The unchanged source reconciler itself is not modified by this proposal.

| Game | Preserved final-half failure | Selected earlier histories | Current Reach target PAs |
| --- | --- | ---: | --- |
| 824295 | Top ninth has no reported run total; observed scoring rows zero. The final walk and strikeout remain complete acts, but the partial final half receives no history selection. | 36 | 7, 20, 52 |
| 824807 | Bottom sixth has no reported run total and PA 50 is explicitly incomplete; its records are a pitching change and rain advisories. | 21 | 44 |

The retained-input preview runs existing complete-half reconciliation without
inventing the missing score, completing PA 50, or assigning a game-ending
instant. Earlier histories end through their own supported score, out,
replacement or third-out boundary. Every selected lifetime key, episode,
source hash and retained RDF hash appears in `source-evidence.json`.
824295's target PAs touch seven of its selected histories; 824807/44 touches
three. Selecting these histories does not certify either game's withheld
final half or global metric population. Their remaining metric effects must
continue to follow each metric's actual evidence dependencies.

### H6D: 824213, bottom sixth, PA 54

This is a valid overlap, not an inverted clock pair. A wild-pitch action
explicitly associated with delivered pitch
`fa611c0f-ff90-3e17-8116-816fd7d9aeb8` advances two named runners and
ends at `2026-03-29T01:14:01.732Z`. Three subsequent no-pitch `VB` awards
have original intervals `.011-.012`, `.013-.014`, and `.015-.016` in that
same second and advance the count from one ball to four, with zero strikes
and two outs unchanged. The final award has ID
`08242136-0556-1023-000c-f08cd117d70a` and the explicit intentional walk
recipient safely reaches first.

The accepted [W3 selector](../../archive/design-records/mlb-game-final-award-selection/README.md)
already reconciles that complete no-pitch award suffix. The current overlap
helper handles only a following delivered pitch, so it refuses this final
no-pitch award despite valid event clocks and a fully reconciled runner chain.
H6D adds the distinct overlap branch by reusing W3 plus the action's unique
pitch association, exact retained counters and event identities. It does
not generalize to an arbitrary overlapping event or erase an earlier effect.

The retained preview selects nine histories in this half, preserving every
previous history identity: eight scoring lifetimes plus one later, distinct
stranded lifetime for runner 676694. The source already shows that runner
scoring, then re-entering when the team bats around; these remain separate
keys. All nine exact keys/episodes are in `source-evidence.json`. They cover
current Reach history targets 52, 59 and 60. No remaining half issue is
suppressed; the existing complete reconciliation now succeeds under the
proposed, explicitly reviewed overlap condition.

## Source-field inventory and preserved structure

| Evidence | Classification | Use |
| --- | --- | --- |
| Existing event/result/linescore totals and scoring runner rows | Already supplied | Reconcile earlier tying score and terminal winning score |
| Event IDs, runner IDs, PA/half keys and episode memberships | Identity/join-only | Preserve existing anchors, people, lifetimes and graph subjects |
| Valid original event and game endpoint clocks | Already supplied | Existing boundary mappings only |
| Contradictory internal clock pair | Unresolved measurement | Keep both timestamps absent; never substitute a neighboring time |
| Independent whole-history entry/exit dependency | Deterministically derivable from reviewed C1/T1 evidence | Select only the completed supported whole; retain incomplete half census |
| Called final-game status and the exact final-half diagnostics | Already supplied; coverage debt | Exclude that half and retain all original unknown values |
| Earlier full half/event/runner membership and individual completion | Deterministically derivable under existing C1 selector | Select its histories only after unchanged per-half reconciliation |
| Missing or conflicted identity, review, administrative boundary or runner chain | Unresolved | Remain outside this selection |

```mermaid
flowchart LR
  H[Existing personal runner Process] -->|BFO has occurrent part| E[Existing Runner Resolution Episode]
  H -->|BFO occupies temporal region| T[Existing personal Temporal Interval]
  H -->|BFO occurrent part of| I[Existing Half Inning]
  G[Existing Game Temporal Interval] -->|BFO has last instant| GE[Existing game-ending instant]
  W[Q8 game-ended personal interval] -->|BFO has last instant| GE
```

The diagram uses the existing C1 structure and Q8's accepted game-ending
boundary. Ordinary C1 histories do not map personal first/last instant links;
source event bounds support selection without asserting exact coincidence
with a personal endpoint. A clock conflict remains source evidence and does
not introduce a new domain entity or predicate.

## Remaining 18-PA history inventory

This is the current bounded set of Reach coalescence cases reported by the
prepared reader evidence. It is not a claim that every metric gap is a history
gap. Current history manifests/owner records distinguish these groups:

| PAs | Recorded blocker | H6 scope |
| --- | --- | --- |
| 822805/65 | Walk-off PA includes earlier tying run; half/third-out termination refused | Covered by H6A; five histories |
| 822753/50 | Inverted internal event pair at 49/7 blocks entire half | Partial H6B: two histories; 671056 remains withheld |
| 824213/52,59,60 | Valid PB/WP action overlaps the W3 no-pitch intentional-ball suffix at 54 | H6D selects nine fully reconciled histories with unchanged clocks |
| 823071/7; 823331/20,21; 824507/29 | Unresolved review effect at 6, 18, and 29 respectively | Unchanged; outside H6 |
| 822732/28; 823144/14; 824071/17 | Missing stable movement anchors at 29, 15, and 21; last also has third-out anchor failure | Unchanged; outside H6 |
| 823569/79 | Unsupported C3 administrative boundary/offensive substitution at 80 | Unchanged; outside H6 |
| 824327/13 | Unsupported entry, base/out-count reconciliation, and half termination | Unchanged; outside H6 |
| 824295/7,20,52; 824807/44 | Global source guard prevents all half reconciliation because called final half has absent totals/incomplete play | H6C selects 57 histories in earlier independently complete halves; final halves remain withheld |

## Execution after named acceptance

Record and publish acceptance before editing protected context or pins. Apply
the generic correction and a focused retained-input regression covering the retained
positive witnesses, preserved 671056 refusal, called-game final-half exclusions, W3 action/award overlap and unresolved counter refusal, unrelated source mismatch refusal, unexplained earlier score,
earlier winning score, and an unrelated non-clock history failure. Use the
existing history worker for the exact selected lifetimes and required existing
dependencies; let its existing scoped RML/SHACL and promotion stages own
execution. Preserve prior graph facts, source bytes, original proof producers,
and the still-withheld population. Dependent admissions and prepared metrics
refresh only after successful targeted promotion.
