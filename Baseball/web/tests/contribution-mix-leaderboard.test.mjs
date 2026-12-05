import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {playerChannelSummary, playerLeaderboard, playerSummaryValue} from '../query-builder/metric-suite-query-builder.js';
import {metricRanking, rankingScore} from '../metrics.js';
import {createBaseballServer} from '../server.mjs';

const metric = {id:'contribution-path-diversity', higherIs:'better', unit:'normalized entropy'};
const scope = {startDate:'2026-09-01', endDate:'2026-09-07', gameSet:'regular_season'};
function row(id, extras = {}) {
  return {player:`https://baseballontology.org/data/player/${id}`, playerLabel:`Player ${id}`,
    metricId:metric.id, status:'available', dateScope:scope, completeParticipation:true,
    teamGames:7, plateAppearances:0, battingGames:Math.min(extras.plateAppearances ?? 0,extras.teamGames ?? 7), independentRunningEpisodes:3,
    aggregate:{kind:'channel_entropy', channelCounts:[0, 0, 1]}, ...extras};
}
function board(rows, extras = {}) {
  return playerLeaderboard({playerPopulationComplete:true, playerResults:rows, ...extras}, metric, scope);
}

test('every supported batting or running channel score ranks without a minimum', () => {
  const result=board([row(1,{independentRunningEpisodes:1}),
    row(2,{plateAppearances:1,independentRunningEpisodes:0,aggregate:{kind:'channel_entropy',channelCounts:[1,1,0]}}),
    row(3,{plateAppearances:null,battingGames:null,independentRunningEpisodes:undefined,teamGames:undefined})]);
  assert.equal(result.rows.length,3); assert.equal(result.belowMinimum,0);
  assert.equal(result.rows[0].name,'Player 2');
  assert.ok(result.rows.every(r=>r.minimumObservations===null && r.minimumBattingGames===null));
  assert.equal(result.rows[1].observationCount,1);
  assert.match(result.rows[1].observationLabel,/1 positive channel occurrences/);
  assert.match(result.qualification.rule,/No participation minimum/);
});

test('season length does not hide a supported one-channel observation', () => {
  for (const teamGames of [1,7,162]) {
    const result=board([row(1,{teamGames,plateAppearances:0,independentRunningEpisodes:1})]);
    assert.equal(result.rows.length,1); assert.equal(result.rows[0].approximateValue,0);
  }
});

test('unsupported scores and mismatched scopes stay unavailable without minimums', () => {
  for (const extras of [{completeParticipation:false}, {dateScope:{...scope,endDate:'2026-09-06'}},
    {aggregate:{kind:'channel_entropy',channelCounts:[0,0,0]}}])
    assert.equal(board([row(1,extras)]).status,'unavailable');
  assert.equal(board([row(1)],{playerPopulationComplete:false}).status,'unavailable');
  assert.equal(board([row(1),row(1)]).status,'unavailable');
});

test('the pooled entropy formula retains exact counts and does not average daily scores', () => {
  assert.equal(playerChannelSummary({kind:'channel_entropy', channelCounts:[3,3,3]}).approximateValue, 1);
  assert.equal(playerChannelSummary({kind:'channel_entropy', channelCounts:[0,0,9]}).approximateValue, 0);
  // Two days with one distinct channel each have daily entropy zero. Pooling
  // them gives a nonzero period-wide entropy under the settled formula.
  assert.ok(playerChannelSummary({kind:'channel_entropy', channelCounts:[1,1,0]}).approximateValue > 0.63);
  assert.equal(playerSummaryValue({kind:'mean', count:2, sum:{numerator:'0', denominator:'1'}}, metric.id), null);
  for (const channelCounts of [[0,0,0], [1,2], [1,2,3,4], [-1,2,3], [1.5,2,3], [Number.MAX_SAFE_INTEGER,1,0]])
    assert.equal(playerChannelSummary({kind:'channel_entropy', channelCounts}), null);
});

test('entropy ordering uses unrounded scores and preserves symmetric ties', () => {
  const result = board([[1,1,1], [4,0,0], [1,2,3], [3,1,2], [10,20,30]].map((channelCounts, i) =>
    row(i + 1, {aggregate:{kind:'channel_entropy', channelCounts}})));
  assert.deepEqual(result.rows.map(r => r.rank), [1,2,2,2,5]);
  assert.equal(result.rows[0].playerLabel, undefined);
  assert.equal(result.rows[0].name, 'Player 1');
  const close = board([[1000,1000,1001], [1000,1000,1000]].map((channelCounts, i) =>
    row(i + 1, {aggregate:{kind:'channel_entropy', channelCounts}})));
  assert.equal(close.rows[0].name, 'Player 2');
  assert.equal(rankingScore(close.rows[0], metric.unit).text, rankingScore(close.rows[1], metric.unit).text);
  assert.deepEqual(close.rows.map(r => r.rank), [1,2]);
});

test('cards and expanded rows can display logarithmic scores without a fake exact fraction', () => {
  const leaderboard = board([row(1)]);
  const [ranked] = metricRanking({metric:{leaderboard}}, metric).rows;
  assert.equal(ranked.value, null);
  const display = rankingScore(ranked, metric.unit);
  assert.equal(display.text, '≈ 0.000');
  assert.equal(display.evidence, '0 / 0 / 1');
  assert.match(display.title, /ordering are approximate/);
  assert.match(ranked.context, /positive channel occurrences/);
  assert.equal(rankingScore({value:{numerator:'1', denominator:'3'}}, 'score').evidence, '1/3');
});

test('presentation agrees with the canonical Python/SPARQL entropy kernel', () => {
  const source = `import importlib.util,json
from pathlib import Path
p=Path('Baseball/serving/metric_suite.py')
s=importlib.util.spec_from_file_location('m',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
rows=[dict(key='player',play=str(i),channel=c) for c,n in [('batter_self',2),('batter_other',3),('runner_self',4)] for i in range(n)]
print(json.dumps(m.calculate('contribution-path-diversity',rows)))`;
  const result = spawnSync('python', ['-c', source], {cwd:fileURLToPath(new URL('../../../', import.meta.url)), encoding:'utf8'});
  assert.equal(result.status, 0, result.stderr);
  const canonical = JSON.parse(result.stdout);
  const display = playerChannelSummary({kind:'channel_entropy', channelCounts:canonical.components.channelCounts});
  assert.ok(Math.abs(canonical.approximateValue - display.approximateValue) < 1e-14);
  assert.deepEqual(display.channelCounts, [2,3,4]);
});

test('the dashboard endpoint delivers all supported channel scores from trusted results', async () => {
  const server = createBaseballServer({servingExecutor:async () => ({execution:'materialized-sql', dateScope:scope,
    metrics:[{metricId:metric.id, playerPopulationComplete:true, playerResults:[row(1),
      row(2, {plateAppearances:22, independentRunningEpisodes:0, aggregate:{kind:'channel_entropy', channelCounts:[2,1,0]}})]}]})});
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    const url = `http://127.0.0.1:${server.address().port}/api/metrics/dashboard`;
    const response = await fetch(url, {method:'POST', body:JSON.stringify({dateScope:{preset:'seven_days'}})});
    const payload = await response.json();
    assert.equal(response.status, 200);
    assert.deepEqual(payload.metrics[0].leaderboard.rows.map(r => r.name), ['Player 2', 'Player 1']);
    assert.equal(payload.metrics[0].leaderboard.belowMinimum,0);
    assert.equal(payload.metrics[0].leaderboard.rows[0].value, null);
    assert.ok(payload.metrics[0].leaderboard.rows[0].approximateValue > 0);
    const injected = await fetch(url, {method:'POST', body:JSON.stringify({independentRunningEpisodes:1000})});
    assert.equal(injected.status, 400);
  } finally {
    server.closeAllConnections();
    await new Promise(resolve => server.close(resolve));
  }
});
