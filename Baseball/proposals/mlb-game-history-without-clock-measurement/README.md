# H7: verified runner history without an unreliable clock measurement

Status: **under separate review**. This is not part of H6 and records no
approval. It assesses one further source-selection decision for runner 671056
in game 822753. No executable context, mapping, SHACL, ontology or runtime
file is changed by this package.

## Decision proposed

Permit the existing C1 personal Process and its unmeasured Temporal Interval
when its entry/termination **identities**, complete runner episode chain,
operative outcomes, substitutions/reviews and half termination reconcile,
but an explicitly inverted entry-event clock pair is the sole remaining
temporal defect. Preserve the source conflict and omit both unreliable
timestamp measurements under T1. Do not invent an earliest numeric bound,
assert episode-to-episode temporal precedence, or certify consumers that
actually need the missing timing.

For the worked case, this would select one personal history with its three
existing episodes. It terminates as stranded at the verified third-out event;
that does not make the runner out. Reuse the unchanged C1 lifetime key rule
and existing three personal-history maps. All earlier H6 histories and all
unrelated RDF retain their original identities.

This is a **new reviewed selection assumption**. T1 currently says a history
needing the disputed temporal bound stays withheld. H7 distinguishes a whole
whose membership and event-anchored identity are independently complete from
a numeric boundary projection that still needs that bound. Neither a stable
event ID alone nor the order of source arrays proves the required history.

## Concrete retained witness

Game 822753, top seventh:

- Entry: PA 49 event 7, stable event ID
  `0aeb23c0-e06d-3f3e-8e5d-d0de76efd2ca`; explicit walk/runner row 1
  puts runner 671056 on first.
- The event's source start `2026-04-08T21:52:44.346Z` is later than its
  end `2026-04-08T21:52:35.327Z`. Both measurements remain withheld.
- PA 50 rows 3 and 4 explicitly continue the same runner from first to
  second to third. No score, out or replacement is supplied for that runner.
- PA 52 event 3, ID `495db085-9c18-318c-8089-67d44ac887e9`, supplies
  the reconciled second and third outs to two other players and ends the half.
  Its original valid endpoint is `2026-04-08T21:59:37.565Z`.
- The current source census has no source membership discrepancy, unresolved
  review, runner-chain conflict or other half failure. Its only issue is the
  inverted PA 49 event clock. Current selection keeps this active candidate
  withheld and therefore never gives it its supported half-end closure.

The existing lifetime key serialization over
`["822753","671056","0aeb23c0-e06d-3f3e-8e5d-d0de76efd2ca","495db085-9c18-318c-8089-67d44ac887e9"]`
would produce
`304e6984cb8f0a87411ab3cb3b3ea58d9c32e9169a17faff21ef1379f5a1464a`.
This is a review-only candidate, not an asserted or promoted history.

Exact retained source:
`pipeline/quarantine/mlb-game/822753/targeted-history-ae0b8a163044fd75/input.json`
under the runtime state root, SHA-256
`92b2c49109beae6b7dd6396d1502a36b97cdd149f04dcbb375fda4eddf5c8c44`.
The retained authoritative RDF SHA-256 is
`294f5d0d4d1c761e19fe630a0705aff3c8e19f879d6e923d481517a25b244bc2`.
The full source pointers, episode rows and original candidate are also retained
in the independent [H6 evidence](../mlb-game-history-selection-completion/source-evidence.json).
No acquisition or source rewriting is proposed.

## Existing graph support and the endpoint distinction

The retained graph already has the entry pitch, its Temporal Interval, and
typed start/end `BaseballEventTemporalInstant` individuals. T1 preserves
those entities while omitting both `BaseballTimestampICE` measurements.
`PitchIntervalMap`, `PitchStartInstantMap` and `PitchEndInstantMap` use
`PitchSource`; the timestamp maps separately use `PitchClockSource`.
Missing measurements therefore do not erase the existing event endpoints.

Current C1 mapping is even less demanding: `PersonalRunnerProcessMap`,
`PersonalRunnerIntervalMap` and `PersonalRunnerMembershipMap` assert the
personal Process, its half, participant, typed Temporal Interval and episodes.
They do **not** map numeric history bounds or ordinary history first/last
instant individuals. Only Q8's game-ended history has a mapped last-instant
link to the already represented game endpoint. The current source-owned
history SHACL requires this exact structure; it does not require timestamp
ICEs for ordinary personal histories.

The minimal H7 graph uses that existing structure, shown in
[pattern.ttl](pattern.ttl). No vocabulary gap prevents it. However, sharing
the pitch's first or last instant with the runner history would assert exact
coincidence that the event association alone does not establish. **H7 does
not add that relation or mint personal endpoint individuals.** If explicit
personal endpoints are desired, their exact identity and coincidence evidence
remain a separate modeling gap. The source event clocks are conservative
event bounds, not measurements of the exact instant the runner began running.

```mermaid
flowchart LR
  H[Existing C1 personal Process] -->|BFO has occurrent part| E[Three existing Runner Resolution Episodes]
  H -->|BFO has participant| P[Existing Person]
  H -->|BFO occurrent part of| I[Existing Half Inning]
  H -->|BFO occupies temporal region| T[Existing C1 Temporal Interval]
  Pitch[Existing entry Pitch] -->|BFO occupies temporal region| PT[Existing Pitch Temporal Interval]
  PT -->|BFO has first instant| S[Existing pitch start instant]
  PT -->|BFO has last instant| F[Existing pitch end instant]
```

There is deliberately no edge equating the personal interval's boundary
with a pitch endpoint, and no timestamp value or strict precedence edge.

## Field inventory and competency questions

| Existing evidence | Classification | Proposed use |
| --- | --- | --- |
| Game/person and stable entry/termination event IDs | Identity/join-only | Existing C1 lifetime key, without numeric clock-derived identity |
| Full runner rows, contiguous base transitions, counted outs, reviews and substitutions | Already supplied | Independently complete personal episode membership and supported half-end termination |
| Explicitly reversed entry timestamp pair | Unresolved measurement | Keep both omitted and diagnostic visible |
| Valid later movement/third-out evidence | Already supplied | Preserve supported terminal scope; never repair the entry clock |
| Exact personal first/last instant or duration | Unresolved | No new endpoint link, timestamp, duration or borrowed bound |

1. Can complete supported Process identity and membership survive a bad
   numeric entry-event measurement? Proposed answer: yes, under the strict
   full-history conditions above.
2. Does this rehabilitate either bad clock value? No.
3. May a missing measurement be replaced with an adjacent event's time or
   source order? No.
4. Does half termination turn the stranded runner into an Out? No.
5. Does admitted C1 membership alone certify a numeric-time projection,
   every boundary state, or a complete metric population? No. Existing
   consumers must check the evidence their own operation actually needs.

## Implementation boundary after named acceptance

Only after separate acceptance: adjust the source selector to retain this
fully reconciled personal history while representing the missing numeric
bound explicitly as unavailable in its existing census; never pass the
invalid source start through as an admitted `earliestStartBound`. Preserve
the raw source, its clock-conflict diagnostics and all existing event and
history identities. Keep strict SHACL over the existing C1 pattern and
preserve independent numeric-timing refusals. Scope the retrospective
addition to this one history and its existing dependencies; let NiFi own
execution and dependent prepared-result refresh.

A focused fixture must show the three existing episodes, supported half-end
termination, no timestamp additions, no runner Out and continued refusal for
an unresolved event effect or ambiguous identity. The engineering plan must
also confirm how each affected consumer distinguishes complete membership
from unavailable timing. This proposal does not claim that one added history
alone makes Reach or every metric 100% complete.
