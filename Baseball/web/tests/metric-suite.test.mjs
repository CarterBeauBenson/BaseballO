import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createBaseballServer } from '../server.mjs';
import { metricCatalog, validateMetricRequest, validateDashboardRequest, compileMetricEvidenceQuery, metricDisplayTargets, compileMetricDisplayQuery, normalizeMetricDisplayLabels, labelMetricPlayers, automaticMinimumBattingGames, automaticMinimumObservations, playerLeaderboard, playerSummaryValue, publicMetricResult, dashboardMetricResult, dashboardReadiness } from '../query-builder/metric-suite-query-builder.js';
import { displayFraction, resultHeadline, movementEvidenceLabel, consequencePresentation, runMetricPresentation, formatMetricValue, resultPresentation, resultDateLabel, selectionFromUrl, displayPlayer, exampleAnswer, dashboardSummary, matchesMetric, metricRanking, dashboardLoadStatus, dashboardCoverageLabel, metricCardPresentation, metricVisible, resultScopeLabel, unresolvedRunRows, recordedContactCoverageLabel } from '../metrics.js';
import { freshnessLabel } from '../metrics.js';

test('independent family freshness survives presentation and distinguishes retained results', () => {
  const freshness = {family:'defense',status:'retained',publishedAtUtc:'2026-10-09T12:00:00Z'};
  assert.match(freshnessLabel(freshness), /^Retained results:/);
  assert.match(freshnessLabel({...freshness,status:'published'}), /^Data checked:/);
  assert.match(freshnessLabel({status:'pending'}), /Waiting/);
  assert.deepEqual(publicMetricResult({metricId:'resolution-depth',freshness}).freshness,freshness);
});

test('unresolved runs keep their identities and explain the actual evidence problem', () => {
  const evidence = { graph: 'https://w3id.org/baseball/graph/game/566279',
    run: 'https://baseballontology.org/data/game/566279/runner-resolution/23/0',
    status: 'unavailable', value: null, gaps: ['CONFLICTING_SEGMENT_STATE'] };
  const [row] = unresolvedRunRows([evidence]);
  assert.equal(row.game, '566279'); assert.equal(row.run, '23/0');
  assert.match(row.reason, /conflicting base states/);
  assert.deepEqual(row.evidence, evidence);
  assert.match(unresolvedRunRows([{ ...evidence, gaps: ['MISSING_PERSONAL_SCORING_HISTORY'] }])[0].reason, /complete history/);
  assert.match(unresolvedRunRows([{ ...evidence, gaps: ['NEW_GAP'] }])[0].reason, /Additional history evidence/);
  assert.deepEqual(unresolvedRunRows(), []);
});

test('loaded game evidence does not report that player leaderboards are ready', () => {
  const missing = { graphCount: 14, metrics: [{status:'available',value:{numerator:'1',denominator:'2'}}] };
  assert.match(dashboardLoadStatus(missing), /no player leaderboards are available/);
  assert.match(dashboardLoadStatus(missing), /incomplete player results/);
  assert.match(dashboardLoadStatus({...missing,participationCoverage:{unverifiedGames:[{},{}]}}),
    /not yet verified for 2 of these games.*full selected range is retained/);
  assert.match(dashboardLoadStatus({ graphCount: 0, metrics: [] }), /No games/);
  assert.match(dashboardLoadStatus({ graphCount: 14, metrics: [{leaderboard:{status:'available',rows:[{player:'1'}]}}] }), /^1 player leaderboard loaded/);
  assert.match(dashboardLoadStatus({ graphCount: 14, metrics: [{leaderboard:{status:'available',rows:[]}}] }), /no player leaderboards/);
});

const leaderboardScope = { startDate: '2026-09-01', endDate: '2026-09-07', gameSet: 'regular_season' };
const leaderboardMetric = { id: 'tfs', higherIs: 'better' };

test('a complete leaderboard with no qualifiers is not reported as missing evidence', () => {
  const payload={graphCount:7,metrics:[{metricId:'tfs',status:'unavailable',leaderboard:{status:'empty',rows:[]}}]};
  assert.match(dashboardLoadStatus(payload), /participation minimum/);
  assert.doesNotMatch(dashboardLoadStatus(payload), /missing|incomplete|Refreshing/);
});

test('partly populated review mechanisms are identified in the dashboard status', () => {
  const payload={graphCount:7,metrics:[{leaderboard:{status:'available',rows:[{player:'1'}],groups:[
    {status:'available',rows:[{player:'1'}]}, {status:'unavailable',rows:[]}]}}]};
  assert.match(dashboardLoadStatus(payload), /incomplete/);
});

test('prepared player coverage never invents zero event counts or hides excluded players', () => {
  const metric={id:'tfs'}, result={metricId:'tfs',status:'available',leaderboard:{status:'available',
    rows:[{player:'1'}],populationComplete:false,excludedPlayers:3,coverageMessage:'3 players excluded.'}};
  const payload={graphCount:90,participationCoverage:{games:90,verifiedGames:90},metrics:[result]};
  const label=dashboardCoverageLabel(payload), card=metricCardPresentation(payload,metric);
  assert.match(label,/verified for 90 of 90/);
  assert.doesNotMatch(label,/0 observed/);
  assert.equal(card.hasPlayers,true); assert.equal(card.state,'partial');
  assert.equal(metricVisible(card,'results'),true); assert.equal(metricVisible(card,'gaps'),true);
  assert.equal(resultScopeLabel(result,card),'3 players excluded.');
  assert.match(dashboardLoadStatus(payload),/1 player leaderboard loaded.*incomplete player results/);
  result.leaderboard={...result.leaderboard,status:'empty',rows:[]};
  const empty=metricCardPresentation(payload,metric);
  assert.equal(empty.hasResults,false); assert.equal(empty.hasGaps,true); assert.equal(empty.noQualifiers,false);
  assert.match(empty.headline,/No qualifying complete records/);
  result.coverage={observedEntities:{plate_appearance:0,run:0}};
  assert.match(dashboardCoverageLabel(payload),/0 observed plate appearances · 0 observed runs/);
});

test('detail scope distinguishes player reviews, complete runs and limited awards', () => {
  const review={status:'unavailable',leaderboard:{status:'available',rows:[{player:'1'}],groups:[
    {status:'available',rows:[{player:'1'}]}, {status:'unavailable',rows:[]}]}};
  const label=resultScopeLabel(review,metricCardPresentation({graphCount:7,metric:review},{id:'review-dependence'}));
  assert.match(label,/review mechanisms/); assert.doesNotMatch(label,/Walk|HBP|plate-appearance/);
  const runs={status:'available',scope:'Complete selected run population',runs:[{value:{numerator:'1',denominator:'1'}}]};
  assert.equal(resultScopeLabel(runs,resultPresentation({graphCount:7,metric:runs},{unit:'acts'})),runs.scope);
  const partial={...runs,status:'unavailable'};
  assert.match(resultScopeLabel(partial,resultPresentation({graphCount:7,metric:partial},{unit:'acts'})),/individual run.*incomplete/);
  const awards={status:'unavailable',consequences:[{value:{numerator:'1',denominator:'4'}}]};
  assert.match(resultScopeLabel(awards,resultPresentation({graphCount:7,metric:awards},{unit:'bases'})),/award|Walk/);
  assert.equal(typeof resultScopeLabel({playerPopulationComplete:true},{state:'available'}),'string');
});

test('card filters retain player rankings without a pooled score and distinguish complete empty populations', () => {
  const result={metricId:'tfs',status:'unavailable',leaderboard:{status:'available',rows:[{player:'1'}]}};
  const card=metricCardPresentation({graphCount:7,metric:result},{id:'tfs'});
  assert.equal(card.state,'available'); assert.equal(card.hasPlayers,true);
  assert.match(card.headline,/qualified players/);
  assert.equal(metricVisible(card,'results'),true); assert.equal(metricVisible(card,'gaps'),false);
  const empty=metricCardPresentation({graphCount:7,metric:{...result,leaderboard:{status:'empty',rows:[]}}},{id:'tfs'});
  assert.equal(empty.noQualifiers,true); assert.equal(metricVisible(empty,'gaps'),false);
  const partial=metricCardPresentation({graphCount:7,metric:{...result,leaderboard:{...result.leaderboard,
    groups:[result.leaderboard,{status:'unavailable',rows:[]}]}}},{id:'tfs'});
  assert.equal(partial.state,'partial'); assert.equal(metricVisible(partial,'results'),true);
  assert.equal(metricVisible(partial,'gaps'),true);
  assert.equal(metricVisible(metricCardPresentation(null,{id:'tfs'}),'results'),false);
});
function playerScore(id, numerator, extras = {}) {
  const row = { player: `https://baseballontology.org/data/player/${id}`, playerLabel: `Player ${id}`,
    metricId: 'tfs', status: 'available', dateScope: leaderboardScope, completeParticipation: true,
    plateAppearances: 25, teamGames: 7, battingGames:Math.min(extras.teamGames ?? 7, extras.plateAppearances ?? 25),
    value: { numerator: String(numerator), denominator: '1' }, ...extras };
  if (!('aggregate' in extras)) row.aggregate={kind:'mean',count:25,
    sum:{numerator:String(BigInt(row.value.numerator)*25n),denominator:row.value.denominator}};
  return row;
}

test('dashboard readiness counts qualified player cards, separating empty populations and aggregate scores', () => {
  const result = {metricId:'tfs', status:'available', playerPopulationComplete:true, playerResults:[playerScore(1,2)]};
  const ranked = value => ({...value,leaderboard:playerLeaderboard(value,leaderboardMetric,leaderboardScope)});
  assert.equal(dashboardReadiness([ranked(result)], ['tfs']).ready, true);
  const below = dashboardReadiness([ranked({...result,playerResults:[playerScore(1,2,{plateAppearances:1})]})], ['tfs']);
  assert.equal(below.ready,false); assert.equal(below.completePopulations,1); assert.equal(below.emptyLeaderboards,1);
  const missing = dashboardReadiness([ranked({...result,playerPopulationComplete:false,playerSummaryGaps:['CURRENT_PROOF_REQUIRED']})], ['tfs','paq-2']);
  assert.equal(missing.populatedLeaderboards,0); assert.equal(missing.unavailableLeaderboards,2);
  assert.ok(missing.cards[0].gaps.includes('CURRENT_PROOF_REQUIRED'));
  assert.ok(missing.cards[1].gaps.includes('MISSING_METRIC_RESULT'));
  assert.equal(dashboardReadiness([ranked(result),ranked(result)], ['tfs']).ready,false);
});

test('partly populated review mechanisms cannot report a complete dashboard', () => {
  const report = dashboardReadiness([{metricId:'review-dependence-rate',leaderboard:{status:'available',rows:[{}],
    groups:[{mechanism:'traditional-replay',status:'available',rows:[{}]},
      {mechanism:'ball-strike-review',status:'unavailable',rows:[],gaps:['COMPLETE_PLAYER_SCORES']}]}}], ['review-dependence-rate']);
  assert.equal(report.populatedLeaderboards,1); assert.equal(report.completePopulations,0);
  assert.equal(report.ready,false); assert.equal(report.cards[0].mechanisms[1].status,'unavailable');
});

test('selected-range means use exact sums and counts, never a supplied total or mean of daily means', () => {
  assert.deepEqual(playerSummaryValue({kind:'mean',sum:{numerator:'7',denominator:'3'},count:2},'tfs'),
    {numerator:'7',denominator:'6'});
  assert.deepEqual(playerSummaryValue({kind:'mean',sum:{numerator:'0',denominator:'3'},count:2},'tfs'),
    {numerator:'0',denominator:'1'});
  const row=playerScore(1,999,{aggregate:{kind:'mean',sum:{numerator:'25',denominator:'12'},count:25}});
  assert.deepEqual(playerLeaderboard({playerPopulationComplete:true,playerResults:[row]},leaderboardMetric,leaderboardScope).rows[0].value,
    {numerator:'1',denominator:'12'});
  for (const aggregate of [undefined,{kind:'total',count:25},{kind:'mean',count:0,sum:{numerator:'1',denominator:'1'}}])
    assert.equal(playerSummaryValue(aggregate,'tfs'),null);
});

test('Empty Games uses the retained count rather than the reduced rate numerator', () => {
  const metric={id:'empty-game-rate',higherIs:'worse',unit:'games'};
  const row=playerScore(1,1,{metricId:metric.id,aggregate:{kind:'count',count:4,eligibleGames:6}});
  const board=playerLeaderboard({playerPopulationComplete:true,playerResults:[row]},metric,leaderboardScope);
  assert.deepEqual(board.rows[0].value,{numerator:'4',denominator:'1'});
  assert.equal(board.summaryKind,'count'); assert.equal(board.unit,'games');
  const raw={metricId:metric.id,status:'available',value:{numerator:'1',denominator:'2'},components:{emptyGames:4,eligibleGames:8}};
  assert.deepEqual(publicMetricResult(raw).value,{numerator:'4',denominator:'1'});
  assert.equal(exampleAnswer({status:'available',value:{numerator:'1',denominator:'1'}},'games'),'Example result: 1 game. Exact: 1/1.');
  assert.deepEqual(raw.value,{numerator:'1',denominator:'2'});
  assert.equal(publicMetricResult({...raw,components:{}}).status,'unavailable');
  assert.equal(playerSummaryValue({kind:'count',count:5,eligibleGames:4},metric.id),null);
});

test('Empty Games includes low-appearance and zero totals without lowering rate minimums', () => {
  const metric={id:'empty-game-rate',higherIs:'worse',unit:'games'};
  const rows=[0,1].map((count,i)=>playerScore(i+1,count,{metricId:metric.id,
    plateAppearances:1,teamGames:1,qualificationTeamGames:162,aggregate:{kind:'count',count,eligibleGames:1}}));
  const result={metricId:metric.id,playerPopulationComplete:true,playerResults:rows};
  const board=playerLeaderboard(result,metric,leaderboardScope);
  assert.equal(board.rows.length,2); assert.equal(board.belowMinimum,0);
  assert.deepEqual(board.rows.map(r=>r.value.numerator),['1','0']);
  assert.ok(board.rows.every(r=>r.minimumPA===null && r.minimumObservations===null));
  assert.equal(board.qualification.kind,'count'); assert.match(board.qualification.rule,/No appearance minimum/);
  assert.match(board.rows[0].qualificationLabel,/1 eligible games.*no appearance minimum/);
  assert.equal(metricCardPresentation({graphCount:1,metric:{...result,leaderboard:board}},metric).headline,'2 players');
  const empty=playerLeaderboard({...result,playerResults:[]},metric,leaderboardScope);
  const payload={graphCount:1,metrics:[{...result,leaderboard:empty}]};
  assert.doesNotMatch(dashboardLoadStatus(payload),/participation minimum/);
  assert.match(dashboardLoadStatus(payload),/No eligible player counts/);
  const rate=playerLeaderboard({playerPopulationComplete:true,playerResults:[playerScore(1,1,
    {plateAppearances:1,teamGames:1,qualificationTeamGames:162})]},leaderboardMetric,leaderboardScope);
  assert.equal(rate.rows.length,0); assert.equal(rate.belowMinimum,1);
});

test('complete scoring-run player means qualify by runs without invented PA totals', () => {
  const metric={id:'run-construction-depth',higherIs:'descriptive',unit:'episodes'};
  const row=(id,sum,count)=>playerScore(id,0,{metricId:metric.id,plateAppearances:undefined,
    aggregate:{kind:'mean',sum:{numerator:String(sum),denominator:'1'},count}});
  const board=playerLeaderboard({playerPopulationComplete:true,
    playerResults:[row(1,7,2),row(2,99,1),row(3,6,2)]},metric,leaderboardScope);
  assert.equal(board.status,'available');
  assert.deepEqual(board.rows.map(r=>r.name),['Player 1','Player 3']);
  assert.deepEqual(board.rows[0].value,{numerator:'7',denominator:'2'});
  assert.match(board.rows[0].qualificationLabel,/2 runs scored/);
  assert.equal(board.rows[0].minimumPA,null);
  assert.equal(playerLeaderboard({playerPopulationComplete:false,playerResults:[row(1,7,2)]},
    metric,leaderboardScope).status,'unavailable');
});

test('player cards use scoped names without letting labels change identities or values', () => {
  const graph='https://w3id.org/baseball/graph/game/1';
  const metric={metricId:'run-construction-depth',playerResults:[playerScore(1,7,{graphs:[graph]})]};
  const label={graph,entity:metric.playerResults[0].player,label:'Actual Player Name'};
  const named=labelMetricPlayers(metric,[label]);
  assert.equal(named.playerResults[0].playerLabel,label.label);
  assert.deepEqual(named.playerResults[0].value,metric.playerResults[0].value);
  assert.equal(metric.playerResults[0].playerLabel,'Player 1');
  assert.equal(labelMetricPlayers(metric,[{...label,graph:graph+'2'}]).playerResults[0].playerLabel,'Player 1');
  const ambiguous=labelMetricPlayers(metric,[label,{...label,label:'Conflicting Name'}]);
  assert.equal(ambiguous.playerResults[0].playerLabel,undefined);
});

test('prepared names reach separate review populations without changing their scores', () => {
  const graph='https://w3id.org/baseball/graph/game/101';
  const row=playerScore(1,1,{graphs:[graph]});
  const source={playerResults:[],byMechanism:{'traditional-replay':{playerResults:[row]}}};
  const named=labelMetricPlayers(source,[{graph,entity:row.player,label:'Prepared Player'}]);
  assert.equal(named.byMechanism['traditional-replay'].playerResults[0].playerLabel,'Prepared Player');
  assert.equal(source.byMechanism['traditional-replay'].playerResults[0].playerLabel,'Player 1');
  assert.deepEqual(named.byMechanism['traditional-replay'].playerResults[0].aggregate,row.aggregate);
});

test('naming players does not rescan every selected-game label for every player', () => {
  let visits=0;
  const graph='https://w3id.org/baseball/graph/game/101';
  const players=Array.from({length:100},(_,i)=>playerScore(i+1,1,{graphs:[graph]}));
  const labels=players.map(row=>({graph,get entity(){visits++;return row.player;},label:'Prepared '+row.player}));
  const named=labelMetricPlayers({playerResults:players},labels);
  assert.ok(named.playerResults.every(row=>row.playerLabel==='Prepared '+row.player));
  assert.ok(visits<=labels.length*2,`Read ${visits} label identities for ${labels.length} labels`);
});

test('run contributor details are not presented as episode depth', () => {
  assert.equal(runMetricPresentation('run-construction-breadth').heading,'Run Contributors');
  assert.equal(runMetricPresentation('run-construction-breadth').plural,'contributors');
  assert.equal(runMetricPresentation('run-construction-depth').plural,'episodes');
  assert.match(unresolvedRunRows([{graph:'https://w3id.org/baseball/graph/game/1',run:'urn:run/1/0',
    gaps:['UNSUPPORTED_RUN_CONTRIBUTOR']}])[0].reason,/contribution channel/);
});

test('automatic batting-game minimum rounds 40 percent upward', () => {
  assert.deepEqual([1, 5, 7, 30, 162].map(automaticMinimumBattingGames), [1, 2, 3, 12, 65]);
  for (const games of [0, -1, 1.5, NaN]) assert.throws(() => automaticMinimumBattingGames(games));
});

test('player rankings exclude a one-PA high score and adapt to each team exposure', () => {
  const result = { playerPopulationComplete: true, playerResults: [
    playerScore(1, 999, { plateAppearances: 1 }), playerScore(2, 3),
    playerScore(3, 4, { teamGames: 5, plateAppearances: 2, battingGames:2 }),
    playerScore(4, 5, { plateAppearances: 21, battingGames:2 }),
  ] };
  const board = playerLeaderboard(result, leaderboardMetric, leaderboardScope);
  assert.deepEqual(board.rows.map(row => [row.name, row.minimumBattingGames]), [['Player 3', 2], ['Player 2', 3]]);
  assert.equal(board.belowMinimum, 2);
  const day = playerLeaderboard({ ...result, playerResults: [playerScore(1, 999, { plateAppearances: 1, teamGames: 1 })] }, leaderboardMetric, leaderboardScope);
  assert.equal(day.status, 'available');
  assert.match(day.rows[0].qualificationLabel,/1 batting games.*minimum 1.*1 PA/);
  for (const battingGames of [undefined,-1,1.5,8]) {
    assert.equal(playerLeaderboard({...result,playerResults:[playerScore(1,1,{battingGames})]},
      leaderboardMetric,leaderboardScope).status,'unavailable');
  }
});

test('Empty Game Damage isolates unknown qualification without lowering the batting minimum', () => {
  const metric={id:'empty-game-damage',unit:'bases'};
  const score=(id,value,extras={})=>playerScore(id,value,{metricId:metric.id,
    teamGames:162,qualificationTeamGames:162,plateAppearances:200,battingGames:65,...extras});
  const supported=Array.from({length:11},(_,i)=>score(i+1,i+1));
  const unknown=[score(12,999,{plateAppearances:null,battingGames:null}),
    score(13,999,{battingGames:undefined})];
  const result={metricId:metric.id,playerPopulationComplete:false,playerRecordsComplete:true,
    rankingCoverage:{policy:'complete-player-selected-range-v1',excludedPlayers:3},
    playerResults:[...supported,...unknown,score(14,999,{battingGames:64})]};
  const board=playerLeaderboard(result,metric,leaderboardScope);
  assert.equal(board.status,'available');
  assert.equal(board.rows.length,11);
  assert.equal(board.rows[0].player,supported[10].player);
  assert.ok(board.rows.every(row=>row.minimumBattingGames===65));
  assert.equal(board.belowMinimum,1);
  assert.equal(board.qualificationExcludedPlayers,2);
  assert.equal(board.excludedPlayers,5);
  assert.equal(board.populationComplete,false);
  assert.deepEqual(board.gaps,['PLAYER_QUALIFICATION_COVERAGE']);
  assert.equal(result.playerResults.length,14);
  assert.equal(result.playerResults[11].plateAppearances,null);
  const readiness=dashboardReadiness([{...result,leaderboard:board}],[metric.id]);
  assert.equal(readiness.populatedLeaderboards,1);
  assert.equal(readiness.ready,false);
  const onlyUnknown=playerLeaderboard({...result,playerResults:unknown},metric,leaderboardScope);
  assert.equal(onlyUnknown.status,'unavailable');
  assert.equal(onlyUnknown.belowMinimum,0);
  assert.equal(playerLeaderboard({...result,playerResults:[...supported,
    score(12,999,{plateAppearances:-1,battingGames:null})]},metric,leaderboardScope).status,'unavailable');
});

test('player rankings sort exact scores, share tie ranks, and preserve all detail rows', () => {
  const result = { playerPopulationComplete: true, playerResults: [
    playerScore(1, '9007199254740992'), playerScore(2, '9007199254740993'),
    playerScore(3, '18014398509481986', { value: { numerator: '18014398509481986', denominator: '2' } }),
    ...[4, 5, 6, 7, 8].map(id => playerScore(id, 10 - id)),
  ] };
  const board = playerLeaderboard(result, leaderboardMetric, leaderboardScope);
  assert.deepEqual(board.rows.slice(0, 3).map(row => row.rank), [1, 1, 3]);
  assert.equal(board.rows[0].name, 'Player 2');
  const displayed = metricRanking({ metric: { ...result, leaderboard: board } }, leaderboardMetric);
  assert.equal(displayed.rows.length, 8);
  assert.equal(displayed.rows[0].context, '7 batting games · minimum 3 · 25 PA');
  const worse = playerLeaderboard(result, { ...leaderboardMetric, higherIs: 'worse' }, leaderboardScope);
  assert.equal(worse.order, 'Highest scores first');
  assert.deepEqual(worse.rows, board.rows);
});

test('incomplete scores, mismatched dates, duplicate players and partial plays cannot become leaders', () => {
  for (const result of [
    { status: 'available', value: { numerator: '99', denominator: '1' } },
    { consequences: [playerScore(1, 99)], runs: [playerScore(1, 99)] },
    { playerPopulationComplete: false, playerResults: [playerScore(1, 99)] },
    { playerPopulationComplete: true, playerResults: [playerScore(1, 99, { completeParticipation: false })] },
    { playerPopulationComplete: true, playerResults: [playerScore(1, 99, { dateScope: { ...leaderboardScope, startDate: '2025-09-01' } })] },
    { playerPopulationComplete: true, playerResults: [playerScore(1, 99), playerScore(1, 99)] },
  ]) {
    const board = playerLeaderboard(result, leaderboardMetric, leaderboardScope);
    assert.equal(board.status, 'unavailable'); assert.deepEqual(board.rows, []);
  }
});

test('non-batting leaderboards do not silently apply a PA minimum', () => {
  const board = playerLeaderboard({ playerPopulationComplete: true, playerResults: [playerScore(1, 99,
    {metricId:'defender-breadth',plateAppearances:0,aggregate:{kind:'mean',count:3,sum:{numerator:'9',denominator:'1'}}})] },
    { id: 'defender-breadth', higherIs: 'descriptive' }, leaderboardScope);
  assert.equal(board.qualification.kind, 'role_participation');
  assert.equal(board.qualification.status, 'defined'); assert.equal(board.rows.length, 1);
  assert.equal(board.rows[0].minimumPA, null); assert.equal(board.rows[0].minimumObservations, 3);
  assert.match(metricRanking({metric:{leaderboard:board}}, {id:'defender-breadth'}).rows[0].context, /3 defensive resolutions/);
});

test('observation minima reject tiny samples and use exact selected team exposure', () => {
  assert.deepEqual([1,7,162].map(g=>automaticMinimumObservations('run-construction',g)),[2,2,33]);
  assert.deepEqual([1,7,162].map(g=>automaticMinimumObservations('review-overturn',g)),[3,3,5]);
  assert.deepEqual([1,7,162].map(g=>automaticMinimumObservations('defensive-resolution',g)),[3,3,17]);
  for (const n of [0,-1,1.5,NaN]) assert.throws(()=>automaticMinimumObservations('run-construction',n));
  const metric={id:'recovery-quality',higherIs:'better'};
  const tiny=playerScore(1,99,{metricId:metric.id,aggregate:{kind:'mean',count:2,sum:{numerator:'198',denominator:'1'}}});
  assert.equal(playerLeaderboard({playerPopulationComplete:true,playerResults:[tiny]},metric,leaderboardScope).status,'empty');
  const noPA=playerScore(1,99,{metricId:metric.id,plateAppearances:0});
  assert.equal(playerLeaderboard({playerPopulationComplete:true,playerResults:[noPA]},metric,leaderboardScope).status,'empty');
});

test('review mechanisms qualify and rank separately, including the same affected player', () => {
  const metric={id:'review-dependence-rate',higherIs:'descriptive',unit:'proportion'};
  const row=(mechanism,count)=>playerScore(1,1,{metricId:metric.id,plateAppearances:0,mechanism,
    aggregate:{kind:'mean',count,sum:{numerator:'1',denominator:'1'}}});
  const board=playerLeaderboard({playerPopulationComplete:true,playerResults:[row('traditional-replay',4),row('ball-strike-challenge',10)]},metric,leaderboardScope);
  assert.deepEqual(board.groups.map(g=>g.rows[0].minimumObservations),[4,10]);
  assert.deepEqual(board.rows.map(r=>r.rank),[1,1]);
  const short=playerLeaderboard({playerPopulationComplete:true,playerResults:[row('traditional-replay',3),row('ball-strike-challenge',9)]},metric,leaderboardScope);
  assert.equal(short.status,'empty'); assert.equal(short.rows.length,0);
  const unknown=playerLeaderboard({playerPopulationComplete:true,playerResults:[row('unknown',10)]},metric,leaderboardScope);
  assert.equal(unknown.status,'unavailable');
});

test('recorded defense keeps the participating-play minimum and discloses contact coverage', async () => {
  assert.deepEqual([1,7,162].map(g=>automaticMinimumObservations('recorded-defensive-play',g)),[3,3,17]);
  const catalog=await metricCatalog();
  for (const id of ['recorded-defensive-acts','recorded-defender-breadth']) {
    const metric=catalog.metrics.find(row=>row.id===id);
    const score=count=>playerScore(count,3,{metricId:id,plateAppearances:0,battingGames:0,teamGames:162,
      aggregate:{kind:'mean',count,sum:{numerator:String(count*3),denominator:'1'}}});
    const result={metricId:id,status:'available',playerPopulationComplete:true,playerResults:[score(17),score(16)],
      recordedContactCoverage:{totalContacts:85,recordedContacts:29,unrecordedContacts:56,defectiveContacts:0}};
    result.leaderboard=playerLeaderboard(result,metric,leaderboardScope);
    assert.equal(result.leaderboard.rows.length,1); assert.equal(result.leaderboard.belowMinimum,1);
    const row=result.leaderboard.rows[0];
    assert.equal(row.minimumObservations,17); assert.equal(row.minimumBattingGames,null);
    assert.equal(row.observationCount,17); assert.match(row.qualificationLabel,/17 recorded defensive plays/);
    assert.deepEqual(row.value,{numerator:'3',denominator:'1'});
    const ranking=metricRanking({metric:result},metric);
    assert.equal(ranking.observationCoverage,'Recorded acts in 29 of 85 contact plays; 56 without recorded acts; 0 awaiting evidence repair.');
    assert.match(ranking.observationNote,/Recorded plays only/);
    assert.deepEqual(dashboardMetricResult(result).recordedContactCoverage,result.recordedContactCoverage);
    assert.equal(playerLeaderboard({...result,playerResults:[]},metric,leaderboardScope).rows.length,0);
  }
  assert.equal(recordedContactCoverageLabel(undefined),'');
  assert.equal(recordedContactCoverageLabel({totalContacts:85}),'');
});

test('strict defensive products remain separately queryable while old publications keep nineteen public cards', async () => {
  const catalog=await metricCatalog(), recorded=new Set(['recorded-defensive-acts','recorded-defender-breadth']);
  const metric=id=>({metricId:id,status:'available',playerPopulationComplete:true,
    playerResults:[playerScore(1,3,{metricId:id,plateAppearances:0,battingGames:0,
      aggregate:{kind:'mean',count:3,sum:{numerator:'9',denominator:'1'}}})]});
  const oldMetrics=[...catalog.metrics.filter(row=>!recorded.has(row.id)).map(row=>({metricId:row.id,status:'unavailable',gaps:['COMPLETE_PLAYER_SCORES']})),
    metric('resolution-depth'),metric('defender-breadth')];
  let graphRequests=0;
  await withServer({fetchImpl:async()=>{graphRequests++;throw Error('No graph requests');},servingExecutor:async input=>{
    if (recorded.has(input.metricId)) throw Error('Old immutable reader does not know this metric');
    return {execution:'materialized-sql',dateScope:leaderboardScope,graphCount:7,
      ...(input.view==='dashboard'?{metrics:oldMetrics}:{metric:metric(input.metricId)})};
  }},async url=>{
    const overview=await (await fetch(url+'/api/metrics/dashboard',{method:'POST',body:'{}'})).json();
    assert.equal(overview.metrics.length,19);
    assert.ok(!overview.metrics.some(row=>['resolution-depth','defender-breadth'].includes(row.metricId)));
    for (const id of recorded) {
      const row=overview.metrics.find(metric=>metric.metricId===id);
      assert.equal(row.status,'unavailable'); assert.equal(row.value,null);
      assert.deepEqual(row.gaps,['FAMILY_PUBLICATION_PENDING']);
      assert.equal(row.leaderboard.rows.length,0); assert.equal(row.leaderboard.populationComplete,false);
      assert.equal(metricCardPresentation({graphCount:7,metric:row},{id}).headline,'Waiting for prepared results');
      const response=await fetch(url+'/api/metrics/query',{method:'POST',body:JSON.stringify({metricId:id})});
      assert.equal(response.status,503); assert.match((await response.json()).error,/not yet available from the prepared publication/);
    }
    for (const id of ['resolution-depth','defender-breadth']) {
      const response=await fetch(url+'/api/metrics/query',{method:'POST',body:JSON.stringify({metricId:id})});
      assert.equal(response.status,200);
      const detail=await response.json();
      assert.equal(detail.metric.metricId,id); assert.equal(detail.metric.leaderboard.rows.length,1);
      assert.deepEqual(detail.metric.leaderboard.rows[0].value,{numerator:'3',denominator:'1'});
    }
    assert.equal(graphRequests,0);
  });
});

test('dashboard applies qualification server-side to trusted player aggregates', async () => {
  await withServer({ servingExecutor: async () => ({ execution: 'materialized-sql', dateScope: leaderboardScope,
    metrics: [{ metricId: 'tfs', playerPopulationComplete: true, playerResults: [
      playerScore(1, 999, { plateAppearances: 1 }), playerScore(2, 3),
    ] }] }) }, async url => {
    const response = await fetch(url + '/api/metrics/dashboard', { method: 'POST', body: JSON.stringify({ dateScope: { preset: 'one_day' } }) });
    const body = await response.json(); assert.equal(response.status, 200);
    assert.deepEqual(body.metrics[0].leaderboard.rows.map(row => row.name), ['Player 2']);
    assert.equal(body.dashboardReadiness.populatedLeaderboards,1);
    assert.equal(body.dashboardReadiness.expectedLeaderboards,19);
    assert.equal(body.dashboardReadiness.ready,false);
    const injected = await fetch(url + '/api/metrics/dashboard', { method: 'POST', body: JSON.stringify({ playerResults: [playerScore(1, 999)] }) });
    assert.equal(injected.status, 400);
  });
});

async function withServer(options, work) {
  const server = createBaseballServer(options);
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try { await work(`http://127.0.0.1:${server.address().port}`); }
  finally { server.closeAllConnections(); await new Promise(resolve => server.close(resolve)); }
}

test('nineteen public metrics replace strict defense with separately identified recorded products', async () => {
  const catalog = await metricCatalog();
  assert.equal(catalog.metrics.length, 19);
  assert.ok(!catalog.metrics.some(metric => metric.id === 'role-realization-breadth'));
  assert.throws(() => validateMetricRequest({metricId:'role-realization-breadth'}, catalog), /Unknown metric/);
  const backend = JSON.parse(await readFile(new URL('../../sparql/metrics/metric-catalog.json', import.meta.url), 'utf8'));
  assert.equal(backend.metrics.length,catalog.metrics.length+3);
  assert.ok(backend.metrics.some(metric => metric.id === 'role-realization-breadth'));
  for (const id of ['resolution-depth','defender-breadth']) {
    assert.ok(!catalog.metrics.some(metric=>metric.id===id));
    assert.ok(backend.metrics.some(metric=>metric.id===id));
    assert.equal(validateMetricRequest({metricId:id},await metricCatalog({includeStrictDefense:true})).metricId,id);
  }
  for (const id of ['recorded-defensive-acts','recorded-defender-breadth']) {
    const metric=catalog.metrics.find(metric=>metric.id===id);
    assert.equal(metric.semanticMode,'recorded-observation-population');
    assert.deepEqual(metric.requires,['RECORDED_DEFENSIVE_ACTS']);
    assert.match(metric.presentation.observationNote,/not a measure of defensive skill/);
  }
  assert.ok(backend.metrics.find(metric=>metric.id==='paq-2.1').requires.includes('DEFENSIVE_ACTS'));
  assert.ok(!backend.metrics.find(metric=>metric.id==='paq-2.1').requires.includes('RECORDED_DEFENSIVE_ACTS'));
  const ids = new Set(catalog.gapRegister.gaps.map(g => g.id));
  for (const metric of catalog.metrics) {
    assert.ok(metric.userDefinition); assert.ok(metric.version);
    assert.ok(metric.requires.every(id => ids.has(id)));
  }
});

test('public presentation entries preserve the settled calculation contracts and old names', async () => {
  const source = JSON.parse(await readFile(new URL('../../sparql/metrics/metric-catalog.json', import.meta.url), 'utf8'));
  const display = await metricCatalog();
  assert.equal(display.groups.length, 6);
  for (const metric of display.metrics) {
    const original = source.metrics.find(m => m.id === metric.id);
    const {label,userDefinition,technicalLabel,technicalDefinition,technicalUnit,unit,presentation,...contract}=metric;
    const {label:oldLabel,userDefinition:oldDefinition,unit:oldUnit,...expected}=original;
    assert.deepEqual(contract,expected,'Presentation altered the calculation contract: '+metric.id);
    assert.equal(technicalLabel,oldLabel); assert.equal(technicalDefinition,oldDefinition);
    assert.equal(technicalUnit,oldUnit);
    assert.equal(unit,metric.id==='empty-game-rate'?'games':oldUnit);
    for (const key of ['label','question','summary','reading','unitLabel','scopeLabel','reference']) assert.ok(presentation[key]);
    assert.ok(display.groups.some(group=>group.id===presentation.group));
    assert.ok(matchesMetric(metric,oldLabel)); assert.ok(matchesMetric(metric,metric.id));
    assert.ok(matchesMetric(metric,label,presentation.group));
    assert.equal(matchesMetric(metric,label,'unknown'),false);
  }
  assert.equal(display.metrics.find(m=>m.id==='tfs').label,'Plate Appearance Contribution');
  assert.equal(display.metrics.find(m=>m.id==='adjudication-volatility').label,'Replay Overturn Rate');
});

test('worked examples cover every metric and match independently specified kernel answers', async () => {
  const root = fileURLToPath(new URL('../../', import.meta.url));
  const result = spawnSync(process.env.BASEBALLO_PYTHON ?? 'python', [root + '/scripts/generate_metric_examples.py', '--check'], {
    encoding: 'utf8', timeout: 30000, windowsHide: true,
  });
  assert.equal(result.status, 0, result.stderr || result.stdout || result.error?.message);
  const examples = JSON.parse(await readFile(new URL('../metric-examples.json', import.meta.url), 'utf8'));
  const catalog = await metricCatalog();
  assert.ok(catalog.metrics.every(metric => examples.metrics[metric.id]));
  const backend = JSON.parse(await readFile(new URL('../../sparql/metrics/metric-catalog.json', import.meta.url), 'utf8'));
  assert.equal(Object.keys(examples.metrics).length,backend.metrics.length,'Backend examples retain every calculation');
  for (const metric of catalog.metrics) for (const item of examples.metrics[metric.id].cases) {
    assert.ok(item.explanation && item.equation);
    assert.match(exampleAnswer(item.result, metric.unit), /^Example result:/);
  }
  assert.equal(exampleAnswer(examples.metrics['hidden-help-rate'].cases[0].result, 'proportion'),
    'Example result: 50.0%. Exact: 1/2.');
  assert.match(exampleAnswer(examples.metrics['paq-2'].cases[1].result, 'percentile'), /unavailable/);
  assert.match(exampleAnswer(examples.metrics['contribution-path-diversity'].cases[0].result, 'normalized entropy'), /approximately 1.000/);
});

test('illustrations are served as a separate static artifact, without reading game evidence', async () => {
  await withServer({ fetchImpl: async () => { throw Error('Static examples must not query RDF'); } }, async base => {
    const response = await fetch(base + '/metric-examples.json');
    assert.equal(response.status, 200);
    assert.match(response.headers.get('content-type'), /^application\/json/);
    const payload = await response.json();
    assert.equal(payload.artifactType, 'baseballo-illustrative-metric-examples');
    assert.equal(Object.keys(payload.metrics).length,19);
    assert.equal(payload.metrics['role-realization-breadth'],undefined);
    assert.equal(payload.metrics['resolution-depth'],undefined);
    assert.equal(payload.metrics['defender-breadth'],undefined);
    assert.equal(payload.metrics['recorded-defensive-acts'].cases[0].result.value.numerator,'3');
    assert.equal(payload.metrics['recorded-defender-breadth'].cases[0].result.value.numerator,'2');
    assert.deepEqual(payload.metrics['empty-game-rate'].cases[0].result.value,{numerator:'1',denominator:'1'});
    assert.doesNotMatch(payload.metrics['empty-game-rate'].formula, /\//);
    assert.match(payload.notice, /not results from the selected games/);
    assert.equal(payload.metrics.tfs.cases[2].result.value.numerator, '-1');
    assert.equal(payload.metrics.tfs.cases[2].result.value.denominator, '4');
  });
});

test('public requests cannot submit graph facts, admission flags or query text', async () => {
  const catalog = await metricCatalog();
  for (const key of ['bindings', 'graphs', 'completePopulation', 'approved', 'query', 'filters']) {
    assert.throws(() => validateMetricRequest({ metricId: 'tfs', [key]: [] }, catalog));
  }
  for (const input of [null, [], { metricId: 'unknown' }, { metricId: 'tfs', gameSet: 'fixture' },
    { metricId: 'tfs', dateScope: { preset: 'custom', startDate: '2026-02-31', endDate: '2026-03-10' } },
    { metricId: 'tfs', dateScope: { preset: 'custom', startDate: '2026-03-10', endDate: '2026-03-01' } }]) {
    assert.throws(() => validateMetricRequest(input, catalog));
  }
  assert.equal(validateMetricRequest({ metricId: 'paq-2' }, catalog).dateScope.preset, 'season_to_date');
});

test('evidence query is restricted to the exact authoritative graph selection', async () => {
  const graph = 'https://w3id.org/baseball/graph/game/101';
  const query = await compileMetricEvidenceQuery([graph]);
  assert.ok(query.includes(`VALUES ?graph { <${graph}> }`));
  const empty = await compileMetricEvidenceQuery([]);
  assert.ok(empty.includes('FILTER(?emptyScope = 1)'));
  assert.ok(!empty.includes('GRAPH ?graph'), 'an empty scope must not scan any named graph');
  await assert.rejects(compileMetricEvidenceQuery([graph + '> } SERVICE <https://example.com> { ?s ?p ?o } #']));
});

test('developer comparison and SQL extraction compile identical evidence for every scope', async () => {
  const script = `import json,sys\nfrom pathlib import Path\nsys.path.insert(0,str(Path(sys.argv[1])/'serving'))\nimport metric_suite\nprint(json.dumps(metric_suite.evidence_query(json.load(sys.stdin))))`;
  const root = fileURLToPath(new URL('../../', import.meta.url));
  const graph = 'https://w3id.org/baseball/graph/game/101';
  for (const graphs of [[], [graph], [graph, graph, graph.replace('101', '102')]]) {
    const result = spawnSync(process.env.BASEBALLO_PYTHON ?? 'python', ['-c', script, root], {
      input: JSON.stringify(graphs), encoding: 'utf8', timeout: 15000, windowsHide: true,
    });
    assert.equal(result.status, 0, result.stderr || result.error?.message);
    assert.equal(await compileMetricEvidenceQuery(graphs), JSON.parse(result.stdout));
  }
});

test('Python player means feed qualification without reducing missed-game exposure', () => {
  const script = `import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'serving'))
import metric_suite as m
scope=json.load(sys.stdin)
members=[]; scores=[]; people=[]
for p in range(1,7):
    player='https://baseballontology.org/data/player/'+str(p)
    for i in range(3):
        member=dict(graph='https://w3id.org/baseball/graph/game/101',plateAppearance='https://example.org/pa/'+str(p)+'/'+str(i),player=player)
        members.append(member)
        scores.append(dict(member,metricId='offensive-reach',status='available',completePlateAppearance=True,dateScope=scope,value=m.exact(p)))
    exposure=[dict(game='https://example.org/game/'+str(i),team='https://example.org/team/1') for i in range(7 if p==6 else 1)]
    people.append(dict(player=player,dateScope=scope,completeParticipation=True,plateAppearances=3,teamGameExposure=exposure))
print(json.dumps(m.summarize_batting_players('offensive-reach',scores,expected_observations=members,participation=people,date_scope=scope,population_complete=True)))`;
  const root = fileURLToPath(new URL('../../', import.meta.url));
  const result = spawnSync(process.env.BASEBALLO_PYTHON ?? 'python', ['-c', script, root], {
    input: JSON.stringify(leaderboardScope), encoding: 'utf8', timeout: 15000, windowsHide: true,
  });
  assert.equal(result.status, 0, result.stderr || result.error?.message);
  const scores = JSON.parse(result.stdout);
  // The SQL participation adapter supplies the distinct PA-game count in
  // production. Every fixture PA above belongs to the same game.
  scores.playerResults = scores.playerResults.map(row => ({...row,battingGames:1}));
  const board = playerLeaderboard(scores, {id:'offensive-reach',higherIs:'better'}, leaderboardScope);
  assert.equal(board.status, 'available');
  assert.equal(board.rows.length, 5);
  assert.equal(board.belowMinimum, 1); // The largest mean belongs to an unqualified player.
  assert.equal(board.rows[0].player, 'https://baseballontology.org/data/player/5');
  assert.deepEqual(board.rows[0].value, {numerator:'5',denominator:'1'});
});

test('display rounding retains arbitrarily large exact rational arithmetic', () => {
  assert.equal(displayFraction({ numerator: '1', denominator: '3' }), '0.33');
  assert.equal(displayFraction({ numerator: '-5', denominator: '4' }), '-1.25');
  assert.equal(displayFraction({ numerator: '1999', denominator: '2000' }), '1.00');
  assert.equal(displayFraction({ numerator: '100000000000000000000000000000001', denominator: '100000000000000000000000000000000' }), '1.00');
  assert.equal(displayFraction(null), 'Unavailable');
});

test('rate displays scale exact fractions only for percentages, and counts keep their unit', () => {
  const rate = { numerator: '13', denominator: '23' };
  assert.equal(formatMetricValue(rate, 'proportion'), '56.5%');
  assert.deepEqual(rate, { numerator: '13', denominator: '23' });
  assert.equal(formatMetricValue({ numerator: '0', denominator: '1' }, 'proportion'), '0.0%');
  assert.equal(formatMetricValue({ numerator: '4', denominator: '1' }, 'trajectories'), '4');
  assert.equal(formatMetricValue({ numerator: '75', denominator: '1' }, 'percentile'), '75.00');
  assert.equal(resultHeadline({ status: 'available', value: null }), 'Unavailable');
});

test('empty selections, incomplete evidence and partial play results have distinct presentation', () => {
  const metric = { unit: 'trajectory fraction' };
  const payload = { metric: { status: 'unavailable', value: null, coverage: { games: 1 } } };
  assert.equal(resultPresentation(payload, metric).state, 'unavailable');
  payload.metric.consequences = [{ value: { numerator: '25', denominator: '12' } }];
  assert.equal(resultPresentation(payload, metric).state, 'partial');
  assert.equal(resultPresentation(payload, metric).headline, '2.08');
  payload.metric.consequences.push({ value: { numerator:'1',denominator:'4' } });
  assert.equal(resultPresentation(payload, metric).headline, '2 supported award consequences');
  payload.metric.coverage.games = 0;
  assert.equal(resultPresentation(payload, metric).state, 'empty');
  assert.equal(resultDateLabel({ dateScope: { gameSet:'all_star',startDate:'2026-07-16',endDate:'2026-07-16' } }), 'All-Star · 2026-07-16 to 2026-07-16');
});

test('complete individual runs display their own depth without implying full population coverage', () => {
  const metric = { unit: 'episodes' };
  const payload = { metric: { status: 'unavailable', value: null, coverage: { games: 1 },
    runs: [{ value: { numerator: '3', denominator: '1' }, completeTrajectory: true }] } };
  assert.equal(resultPresentation(payload, metric).headline, '3');
  assert.equal(resultPresentation(payload, metric).badge, 'Complete individual run results');
  payload.metric.runs.push({ value: { numerator: '1', denominator: '1' }, completeTrajectory: true });
  assert.equal(resultPresentation(payload, metric).headline, '2 run results');
  assert.equal(resultPresentation(payload, metric).state, 'partial');
});

test('bookmarked selections validate dates and preserve supported scopes', () => {
  assert.equal(selectionFromUrl('http://localhost/metrics').preset, 'season_to_date');
  assert.equal(selectionFromUrl('http://localhost/metrics?preset=one_day').preset, 'season_to_date');
  assert.equal(selectionFromUrl('http://localhost/metrics?preset=seven_days').preset, 'seven_days');
  assert.deepEqual(selectionFromUrl('http://localhost/metrics?preset=custom&startDate=2026-09-01&endDate=2026-09-27#tfs'),
    { preset:'custom',gameSet:'regular_season',startDate:'2026-09-01',endDate:'2026-09-27' });
  assert.deepEqual(selectionFromUrl('http://localhost/metrics?preset=custom&startDate=2026-08-25&endDate=2026-08-25&gameSet=all_star#tfs'),
    { preset:'custom',gameSet:'all_star',startDate:'2026-08-25',endDate:'2026-08-25' });
  for (const dates of ['startDate=2026-02-31&endDate=2026-03-10','startDate=2026-09-01&endDate=2026-08-01','startDate=2026-08-01']) {
    assert.equal(selectionFromUrl('http://localhost/?preset=custom&'+dates).preset, 'season_to_date');
  }
});

test('complete full-range players can rank with disclosed league exclusions', () => {
  const row=playerScore(1,25);
  const result={playerPopulationComplete:false,playerRecordsComplete:true,playerResults:[row],
    rankingCoverage:{policy:'complete-player-selected-range-v1',excludedPlayers:3}};
  const metric={id:'tfs',unit:'trajectory fraction',higherIs:'better'};
  const board=playerLeaderboard(result,metric,leaderboardScope);
  assert.equal(board.status,'available');
  assert.equal(board.populationComplete,false);
  assert.equal(board.excludedPlayers,3);
  assert.match(board.coverageMessage,/3 players excluded/);
  assert.equal(dashboardReadiness([{metricId:'tfs',leaderboard:board}],['tfs']).completePopulations,0);
  const unsafe={...result,playerResults:[{...row,completeParticipation:false}]};
  assert.equal(playerLeaderboard(unsafe,metric,leaderboardScope).status,'unavailable');
});

test('display labels are graph-scoped, optional, and never choose a conflicting name', async () => {
  const graph = 'https://w3id.org/baseball/graph/game/823016', player = 'https://baseballontology.org/data/player/687637';
  const targets = metricDisplayTargets([{ graph, batter:player, movements:[{runner:player}] }]);
  assert.equal(targets.length, 1);
  const query = await compileMetricDisplayQuery(targets);
  assert.ok(query.includes(`FROM NAMED <${graph}>`));
  assert.ok(query.includes(`(<${graph}> <${player}>)`));
  assert.equal(await compileMetricDisplayQuery([]), null);
  await assert.rejects(compileMetricDisplayQuery([{ graph:graph+'>',entity:player }]));
  const row = { graph:{type:'uri',value:graph},entity:{type:'uri',value:player},label:{type:'literal',value:'Dylan Beavers'} };
  const labels = normalizeMetricDisplayLabels([row,row],targets);
  assert.equal(displayPlayer(labels,graph,player),'Dylan Beavers');
  assert.equal(displayPlayer(labels,graph+'0',player),'Player #687637');
  assert.deepEqual(normalizeMetricDisplayLabels([row,{...row,label:{type:'literal',value:'Conflicting name'}}],targets),[]);
  assert.deepEqual(normalizeMetricDisplayLabels([{...row,graph:{type:'uri',value:graph+'0'}}],targets),[]);
});

test('optional label lookup failure preserves a successful SQL metric response', async () => {
  const result = { execution:'materialized-sql',metric:{ status:'unavailable',value:null,
    consequences:[{graph:'https://w3id.org/baseball/graph/game/823016',batter:'https://baseballontology.org/data/player/687637',movements:[]}] } };
  await withServer({ servingExecutor:async()=>result,fetchImpl:async()=>{throw new Error('labels offline');} },async url=>{
    const response = await fetch(url+'/api/metrics/query',{method:'POST',body:JSON.stringify({metricId:'tfs'})});
    assert.equal(response.status,200);
    const payload = await response.json();
    assert.deepEqual(payload.metric,result.metric);
    assert.equal(payload.execution,'materialized-sql');
    assert.deepEqual(payload.display,{source:'identifier-fallback',labels:[]});
  });
});

test('dashboard and expanded metric ranks receive prepared SQL names with no graph request', async () => {
  const graph='https://w3id.org/baseball/graph/game/824087';
  const row=playerScore(1,0,{metricId:'run-construction-breadth',graphs:[graph],
    aggregate:{kind:'mean',sum:{numerator:'5',denominator:'1'},count:2}});
  const metric={metricId:row.metricId,status:'available',playerPopulationComplete:true,playerResults:[row]};
  for (const dashboard of [true,false]) {
    const result={execution:'materialized-sql',dateScope:leaderboardScope,
      display:{source:'prepared-sql-labels',labels:[{graph,entity:row.player,label:'Scoring Player'}]},
      ...(dashboard?{metrics:[metric]}:{metric})};
    let graphRequests=0;
    await withServer({servingExecutor:async()=>result,fetchImpl:async()=>{graphRequests++;throw Error('No graph requests');}},async url=>{
      const response=await fetch(url+'/api/metrics/'+(dashboard?'dashboard':'query'),
        {method:'POST',body:JSON.stringify(dashboard?{}:{metricId:metric.metricId})});
      assert.equal(response.status,200);
      const body=await response.json();
      const displayed=dashboard?body.metrics[0]:body.metric;
      const board=displayed.leaderboard;
      assert.equal(board.status,'available');
      assert.equal(board.rows[0].name,'Scoring Player');
      assert.equal(graphRequests,0);
      assert.deepEqual(board.rows[0].value,{numerator:'5',denominator:'2'});
      if (dashboard) {
        assert.equal(displayed.playerResults,undefined);
        assert.deepEqual(body.display,{source:'prepared-sql-labels'});
      } else {
        assert.deepEqual(displayed.playerResults[0].aggregate,row.aggregate);
        assert.deepEqual(displayed.playerResults[0].graphs,[graph]);
        assert.deepEqual(body.display,result.display);
      }
    });
  }
  assert.equal(row.playerLabel,'Player 1');
  assert.deepEqual(row.graphs,[graph]);
});

test('dashboard previews five players with full counts while detail retains every player and evidence', async t => {
  const metricId='empty-game-rate', graphs=Array.from({length:7},(_,i)=>`https://w3id.org/baseball/graph/game/${824000+i}`);
  const players=Array.from({length:655},(_,i)=>playerScore(i+1,i%8,{metricId,graphs,
    aggregate:{kind:'count',count:i%8,eligibleGames:7}}));
  const metric={metricId,status:'available',components:{emptyGames:players.reduce((sum,row)=>sum+row.aggregate.count,0),eligibleGames:4585},
    playerPopulationComplete:false,playerRecordsComplete:true,playerResults:players,
    rankingCoverage:{policy:'complete-player-selected-range-v1',completePlayers:655,excludedPlayers:7,
      rosteredPlayers:662,exclusionReasons:{COMPLETE_PA_PROGRESS:7}},
    coverage:{games:7,populationComplete:false},playerSummaryGaps:['COMPLETE_PA_PROGRESS'],
    progressEvidence:{plateAppearances:players.map(row=>({player:row.player,graph:graphs[0]}))},
    diagnostics:players.map(row=>({player:row.player,complete:true}))};
  const display={source:'prepared-sql-labels',labels:players.flatMap(row=>graphs.map(graph=>({graph,entity:row.player,label:`Named ${row.player.split('/').at(-1)}`})))};
  const context={execution:'materialized-sql',dateScope:leaderboardScope,graphCount:7,display};
  let graphRequests=0;
  await withServer({servingExecutor:async input=>({...context,...(input.view==='dashboard'?{metrics:[metric]}:{metric})}),
    fetchImpl:async()=>{graphRequests++;throw Error('No graph requests');}},async url=>{
    const post=async(route,body)=>(await fetch(url+'/api/metrics/'+route,{method:'POST',body:JSON.stringify(body)})).json();
    const overview=await post('dashboard',{}), detail=await post('query',{metricId});
    const card=overview.metrics[0], full=detail.metric;
    assert.equal(card.leaderboard.rows.length,5);
    assert.equal(card.leaderboard.qualifiedRows,655);
    assert.deepEqual(card.leaderboard.rows,full.leaderboard.rows.slice(0,5));
    assert.equal(full.leaderboard.rows.length,655);
    assert.equal(full.playerResults.length,655);
    assert.deepEqual(full.progressEvidence,metric.progressEvidence);
    assert.deepEqual(full.diagnostics,metric.diagnostics);
    assert.deepEqual(detail.display,display);
    assert.equal(card.playerResults,undefined); assert.equal(card.progressEvidence,undefined);
    assert.equal(card.diagnostics,undefined); assert.deepEqual(overview.display,{source:'prepared-sql-labels'});
    assert.deepEqual(card.rankingCoverage,metric.rankingCoverage);
    assert.deepEqual(card.coverage,metric.coverage);
    assert.equal(card.leaderboard.excludedPlayers,7);
    assert.equal(card.leaderboard.populationComplete,false);
    assert.equal(overview.dashboardReadiness.cards.find(row=>row.metricId===metricId).qualifiedRows,655);
    assert.equal(metricCardPresentation(overview,{id:metricId}).headline,'655 players');
    assert.equal(metricRanking(overview,{id:metricId}).qualifiedRows,655);
    assert.equal(metricRanking(overview,{id:metricId}).rows.length,5);
    assert.equal(graphRequests,0);
    const {metric:unusedMetric,...previousContext}=detail;
    const previous={...previousContext,metrics:[{...full,playerResults:full.playerResults.map(({graphs,...row})=>row)}],
      dashboardReadiness:overview.dashboardReadiness};
    const before=Buffer.byteLength(JSON.stringify(previous)), after=Buffer.byteLength(JSON.stringify(overview));
    assert.ok(after<before/10,`Expected a compact preview: ${after} versus ${before} bytes`);
    t.diagnostic(`655-player / seven-game fixture overview: ${before} -> ${after} bytes (${(100*(1-after/before)).toFixed(1)}% smaller)`);
  });
  assert.equal(metric.playerResults.length,655); assert.equal(metric.playerResults[0].graphs.length,7);
  assert.equal(display.labels.length,4585);
});

test('dashboard previews retain every mechanism count, qualification, exclusions and event summary', () => {
  const metric={id:'review-dependence-rate',unit:'proportion'};
  const group=(mechanism,count)=>({playerPopulationComplete:false,playerRecordsComplete:true,
    rankingCoverage:{policy:'complete-player-selected-range-v1',excludedPlayers:2},
    playerResults:Array.from({length:count+1},(_,i)=>playerScore(i+1,i+1,{metricId:metric.id,mechanism,
      aggregate:{kind:'mean',count:i===count?1:25,sum:{numerator:String(i+1),denominator:'1'}}}))});
  const result={metricId:metric.id,byMechanism:{'traditional-replay':group('traditional-replay',7),
    'ball-strike-challenge':group('ball-strike-challenge',8)}};
  result.leaderboard=playerLeaderboard(result,metric,leaderboardScope);
  const preview=dashboardMetricResult(result), board=preview.leaderboard;
  assert.equal(board.qualifiedRows,15); assert.equal(board.rows.length,10);
  assert.deepEqual(board.groups.map(g=>g.rows.length),[5,5]);
  assert.deepEqual(board.groups.map(g=>g.qualifiedRows),[7,8]);
  assert.deepEqual(board.groups.map(g=>g.belowMinimum),[1,1]);
  assert.deepEqual(board.groups.map(g=>g.excludedPlayers),[2,2]);
  assert.deepEqual(board.groups.map(g=>g.qualification),result.leaderboard.groups.map(g=>g.qualification));
  assert.deepEqual(dashboardReadiness([preview],[metric.id]),dashboardReadiness([result],[metric.id]));
  assert.equal(metricCardPresentation({graphCount:7,metric:preview},metric).headline,'15 qualified player entries');
  assert.ok(Object.values(preview.byMechanism).every(g=>g.playerResults===undefined));
  for (const key of ['runs','consequences']) for (const count of [1,6]) {
    const evidence={status:'unavailable',coverage:{games:7},[key]:Array.from({length:count},()=>({value:{numerator:'3',denominator:'2'}}))};
    const compact=dashboardMetricResult(evidence);
    assert.equal(compact[key],undefined);
    assert.deepEqual(resultPresentation({metric:compact},{unit:'players'}),resultPresentation({metric:evidence},{unit:'players'}));
  }
});

test('dashboard replaces detail inventories with counts and gaps without losing coverage', () => {
  const missing=[{graph:'game-1',gaps:['MISSING_HISTORY']},{graph:'game-2',gaps:['MISSING_HISTORY','UNKNOWN_ACTOR']}];
  const source={metricId:'tfs',status:'unavailable',gaps:['COMPLETE_PA_CONTRIBUTIONS'],
    unresolvedRuns:missing,unresolvedPlateAppearances:missing,
    coverage:{games:7,observedRunsWithoutResult:2,runGapCounts:{MISSING_HISTORY:2,UNKNOWN_ACTOR:1},byGame:missing,
      battingParticipation:{observedPlateAppearances:34,players:[{player:'one'},{player:'two'}]}},
    rankingCoverage:{excludedPlayers:2,exclusionReasons:{MISSING_HISTORY:2},excludedPlayerGames:missing}};
  const before=structuredClone(source), compact=dashboardMetricResult(source);
  assert.equal(compact.unresolvedRuns,undefined); assert.equal(compact.unresolvedPlateAppearances,undefined);
  assert.equal(compact.coverage.byGame,undefined); assert.equal(compact.coverage.battingParticipation.players,undefined);
  assert.equal(compact.coverage.battingParticipation.playerCount,2);
  assert.equal(compact.coverage.battingParticipation.observedPlateAppearances,34);
  assert.equal(compact.coverage.games,7); assert.equal(compact.coverage.observedRunsWithoutResult,2);
  assert.deepEqual(compact.coverage.runGapCounts,source.coverage.runGapCounts);
  assert.equal(compact.rankingCoverage.excludedPlayerGames,undefined);
  assert.equal(compact.rankingCoverage.excludedPlayerGameCount,2);
  assert.equal(compact.rankingCoverage.excludedPlayers,2);
  assert.deepEqual(compact.rankingCoverage.exclusionReasons,source.rankingCoverage.exclusionReasons);
  for (const key of ['unresolvedRuns','unresolvedPlateAppearances','byGame','excludedPlayerGames'])
    assert.deepEqual(compact.detailSummary[key],{count:2,gapCounts:{MISSING_HISTORY:2,UNKNOWN_ACTOR:1}});
  assert.deepEqual(source,before);
});

test('runner boundary labels remain optional and do not manufacture a metric score', async () => {
  const graph = 'https://w3id.org/baseball/graph/game/566279', runner = 'https://baseballontology.org/data/player/444482';
  const result = { execution:'materialized-sql', display:{source:'prepared-sql-labels',labels:[{graph,entity:runner,label:'Test name'}]},
    metric:{ metricId:'tfs', status:'unavailable', value:null,
    runnerBoundaryStates:[{graph,runner,basePosition:2,completePlateAppearance:false,populationComplete:false}] } };
  let labelQueries = 0;
  await withServer({ servingExecutor:async()=>result, fetchImpl:async(_url, options)=>{
    assert.ok(options.body.get('query').includes(runner)); labelQueries++;
    return new Response(JSON.stringify({results:{bindings:[{
      graph:{type:'uri',value:graph},entity:{type:'uri',value:runner},label:{type:'literal',value:'Test name'}
    }]}}));
  } }, async url=>{
    const response = await fetch(url+'/api/metrics/query',{method:'POST',body:JSON.stringify({metricId:'tfs'})});
    assert.equal(response.status,200);
    const payload = await response.json();
    assert.equal(labelQueries,0);
    assert.equal(displayPlayer(payload.display.labels,graph,runner),'Test name');
    assert.deepEqual(payload.metric.runnerBoundaryStates,result.metric.runnerBoundaryStates);
    assert.equal(payload.metric.status,'unavailable');
    assert.equal(payload.metric.value,null);
    assert.equal(payload.metric.leaderboard.status,'unavailable');
  });
});

test('consequence results remain visible without presenting a whole-population score', () => {
  assert.equal(resultHeadline({ status: 'unavailable', value: null, consequences: [{ value: { numerator: '25', denominator: '12' } }] }), '1 supported award consequence');
  assert.equal(resultHeadline({ status: 'unavailable', value: null, consequences: [] }), 'Unavailable');
  assert.equal(resultHeadline({ status: 'available', value: { numerator: '1', denominator: '3' } }), '0.33');
});

test('Offensive Reach displays a trajectory count with its own math and unit', () => {
  const reach = consequencePresentation('offensive-reach'), tfs = consequencePresentation('tfs');
  assert.equal(reach.label, 'Consequence Offensive Reach');
  assert.equal(displayFraction({ numerator: '4', denominator: '1' }, reach.places), '4');
  assert.ok(reach.math.includes('positive attributed progress'));
  assert.ok(!reach.math.includes('25/12'));
  assert.equal(displayFraction({ numerator: '25', denominator: '12' }, tfs.places), '2.08');
});

test('movement coverage reports observed bindings without claiming source completeness', () => {
  assert.equal(movementEvidenceLabel({ withRunnerEpisodeRecordBinding: 0, observedPairs: 0 }), '0/0 movements have runner, episode and record bindings');
  assert.equal(movementEvidenceLabel({ withRunnerEpisodeRecordBinding: 4, observedPairs: 4 }), '4/4 movements have runner, episode and record bindings');
  assert.equal(movementEvidenceLabel({ withRunnerEpisodeRecordBinding: 0, observedPairs: 118 }), '0/118 movements have runner, episode and record bindings');
});

test('API returns SQL results and rejects caller supplied evidence before execution', async () => {
  let calls = 0;
  const result = { metric: { metricId: 'tfs', status: 'unavailable', value: null, gaps: ['BOUNDARY_STATE'] }, execution: 'materialized-sql' };
  await withServer({ servingExecutor: async input => { calls++; assert.equal(input.route, 'metric-suite'); return result; } }, async url => {
    const catalog = await (await fetch(url + '/api/metrics/catalog')).json(); assert.equal(catalog.metrics.length, 19);
    let response = await fetch(url + '/api/metrics/query', { method: 'POST', body: JSON.stringify({ metricId: 'tfs' }) });
    assert.equal(response.status, 200);
    const payload = await response.json();
    const { leaderboard, ...scoredMetric } = payload.metric;
    assert.deepEqual({ ...payload, metric: scoredMetric }, {...result,display:{source:'identifier-fallback',labels:[]}});
    assert.equal(leaderboard.status, 'unavailable');
    assert.deepEqual(leaderboard.gaps, ['COMPLETE_PLAYER_SCORES']);
    response = await fetch(url + '/api/metrics/query', { method: 'POST', body: JSON.stringify({ metricId: 'tfs', bindings: [] }) });
    assert.equal(response.status, 400); assert.equal(calls, 1);
    response = await fetch(url + '/api/metrics/query', { method: 'POST', body: JSON.stringify({ metricId: 'role-realization-breadth' }) });
    assert.equal(response.status, 400); assert.equal(calls, 1);
    for (const path of ['/metrics', '/metrics.js', '/metrics.css']) {
      const page = await fetch(url + path); assert.equal(page.status, 200);
      assert.ok(page.headers.get('content-security-policy').includes("script-src 'self'"));
    }
  });
});

test('metrics API never replaces unavailable SQL with request-time graph work', async () => {
  let graphRequests = 0;
  await withServer({ servingExecutor: async () => { throw Error('SQL unavailable'); },
    fetchImpl: async () => { graphRequests++; throw Error('No graph fallback'); }
  }, async url => {
    for (const route of ['query', 'dashboard']) {
      for (const headers of [{}, {'x-baseballo-require-materialized':'true'}, {'x-baseballo-force-authoritative':'true'}]) {
        const response = await fetch(url + '/api/metrics/' + route, {method:'POST', headers,
          body:JSON.stringify(route === 'query' ? {metricId:'tfs'} : {})});
        assert.equal(response.status, 503);
        assert.equal((await response.json()).code, 'materialized-serving-unavailable');
      }
    }
    assert.equal(graphRequests, 0);
  });
});

test('metrics API rejects non-SQL output without trying a label query', async () => {
  let graphRequests = 0;
  await withServer({servingExecutor:async()=>({execution:'authoritative-rdf', metrics:[]}),
    fetchImpl:async()=>{graphRequests++; throw Error('No labels from RDF');}}, async url=>{
    const response=await fetch(url+'/api/metrics/dashboard',{method:'POST',body:'{}'});
    assert.equal(response.status,503);
    assert.equal((await response.json()).code,'materialized-serving-unavailable');
    assert.equal(graphRequests,0);
  });
});

test('page includes accessible selectors, evidence downloads and no inline execution', async () => {
  const html = await readFile(new URL('../metrics.html', import.meta.url), 'utf8');
  const script = await readFile(new URL('../metrics.js', import.meta.url), 'utf8');
  for (const id of ['metric-search','metric-list','metric-title','metric-form','result-evidence','download-result','download-gaps','all-gaps']) {
    assert.ok(html.includes(`id="${id}"`));
  }
  assert.ok(html.includes('aria-live="polite"'));
  assert.ok(!/\son\w+=/.test(html)); assert.ok(!script.includes('innerHTML'));
  assert.ok(script.includes('activeRequest !== controller'));
});

test('dashboard only accepts shared dates and game selection', async () => {
  const catalog = await metricCatalog();
  for (const key of ['metricId','view','bindings','graphs','completePopulation','query','filters']) {
    assert.throws(() => validateDashboardRequest({ [key]: 'tfs' }, catalog));
  }
  assert.throws(() => validateDashboardRequest({ dateScope: { preset:'custom',startDate:'2026-09-12',endDate:'2026-09-01' } }, catalog));
  assert.deepEqual(validateDashboardRequest({ dateScope: { preset:'one_day' } }, catalog),
    { route:'metric-suite', view:'dashboard', gameSet:'regular_season', dateScope:{preset:'one_day'} });
});

test('dashboard distinguishes scoped zero, individual results, absent scores and empty selections', () => {
  const metrics = [
    {status:'available',value:{numerator:'0',denominator:'1'}},
    {status:'unavailable',value:null,consequences:[{value:{numerator:'25',denominator:'12'}}]},
    {status:'unavailable',value:null,runs:[{value:{numerator:'3',denominator:'1'}}]},
    {status:'unavailable',value:null},
  ];
  assert.deepEqual(dashboardSummary({graphCount:15,metrics}), {games:15,available:1,partial:2,unavailable:1,empty:0,populatedLeaderboards:0});
  assert.deepEqual(dashboardSummary({graphCount:0,metrics}), {games:0,available:0,partial:0,unavailable:0,empty:4,populatedLeaderboards:0});
  metrics[0].leaderboard={status:'available',rows:[]};
  assert.equal(dashboardSummary({graphCount:15,metrics}).populatedLeaderboards,0);
  metrics[0].leaderboard.rows=[{player:'player-1',value:{numerator:'0',denominator:'1'}}];
  assert.equal(dashboardSummary({graphCount:15,metrics}).populatedLeaderboards,1);
  assert.equal(dashboardSummary({graphCount:0,metrics}).populatedLeaderboards,0);
});

test('dashboard executes once through SQL and rejects injected facts before execution', async () => {
  let calls=0;
  await withServer({servingExecutor:async input=>{ calls++; assert.equal(input.view,'dashboard'); assert.equal(input.metricId,undefined);
    return {metrics:[],execution:'materialized-sql'}; }}, async url=>{
    const response=await fetch(url+'/api/metrics/dashboard',{method:'POST',body:JSON.stringify({dateScope:{preset:'one_day'}})});
    assert.equal(response.status,200); assert.equal((await response.json()).execution,'materialized-sql');
    const invalid=await fetch(url+'/api/metrics/dashboard',{method:'POST',body:JSON.stringify({bindings:[]})});
    assert.equal(invalid.status,400); assert.equal(calls,1);
  });
});

test('SQL dashboard responses hide backend roles and retain the input evidence unchanged', async () => {
  const backend = {execution:'materialized-sql',metrics:[{metricId:'tfs',status:'unavailable',value:null},
    {metricId:'role-realization-breadth',status:'available',value:{numerator:'4',denominator:'1'}}]};
  await withServer({servingExecutor:async()=>backend},async url=>{
    const response=await fetch(url+'/api/metrics/dashboard',{method:'POST',body:'{}'});
    assert.equal(response.status,200);
    const metrics=(await response.json()).metrics;
    assert.equal(metrics.length,19);
    assert.ok(!metrics.some(metric=>metric.metricId==='role-realization-breadth'));
    assert.ok(metrics.filter(metric=>metric.metricId!=='tfs').every(metric=>metric.gaps.includes('FAMILY_PUBLICATION_PENDING')));
    assert.equal(backend.metrics.length,2);
  });
});
