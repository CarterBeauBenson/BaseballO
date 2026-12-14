import { readFile } from 'node:fs/promises';

const root = new URL('../../sparql/metrics/', import.meta.url);
const participationPolicies = JSON.parse(await readFile(new URL('../leaderboard-qualification.json', import.meta.url), 'utf8'));
const REVIEW_MECHANISMS = [['traditional-replay', 'Traditional replay'], ['ball-strike-challenge', 'Ball/strike challenges']];
const STRICT_DEFENSE = new Set(['resolution-depth', 'defender-breadth']);

export function playerSummaryValue(aggregate, metricId) {
  // CPD is the entropy of the pooled positive channels, not a mean of daily
  // entropy scores and not an exact fraction. It has its own summary below.
  if (metricId === 'contribution-path-diversity') return null;
  if (metricId === 'empty-game-rate') {
    if (aggregate?.kind !== 'count' || !Number.isSafeInteger(aggregate.count) || aggregate.count < 0 ||
        !Number.isSafeInteger(aggregate.eligibleGames) || aggregate.eligibleGames < aggregate.count) return null;
    return {numerator:String(aggregate.count),denominator:'1'};
  }
  if (aggregate?.kind !== 'mean' || !Number.isSafeInteger(aggregate.count) || aggregate.count < 1 ||
      typeof aggregate.sum?.numerator !== 'string' || typeof aggregate.sum?.denominator !== 'string' ||
      !/^-?\d+$/u.test(aggregate.sum?.numerator ?? '') || !/^\d+$/u.test(aggregate.sum?.denominator ?? '') ||
      BigInt(aggregate.sum.denominator) < 1n) return null;
  let numerator=BigInt(aggregate.sum.numerator), denominator=BigInt(aggregate.sum.denominator)*BigInt(aggregate.count);
  let a=numerator<0n?-numerator:numerator, b=denominator;
  while(b) [a,b]=[b,a%b];
  return {numerator:String(numerator/a),denominator:String(denominator/a)};
}

export function playerChannelSummary(aggregate) {
  if (aggregate?.kind !== 'channel_entropy' || !Array.isArray(aggregate.channelCounts) ||
      aggregate.channelCounts.length !== 3 || aggregate.channelCounts.some(c => !Number.isSafeInteger(c) || c < 0)) return null;
  const count = aggregate.channelCounts.reduce((a, b) => a + b, 0);
  if (!Number.isSafeInteger(count) || count < 1) return null;
  // Sort only the arithmetic terms, retaining the named channel order in the
  // result. Permuting channels must not introduce floating-point tie noise.
  const terms = aggregate.channelCounts.filter(c => c > 0).map(c => c / count).sort((a, b) => a - b);
  const approximateValue = Math.min(1, Math.max(0, -terms.reduce((sum, p) => sum + p * Math.log(p), 0) / Math.log(3)));
  return {value:null, approximateValue, channelCounts:[...aggregate.channelCounts], count};
}

export function publicMetricResult(result) {
  if (result.metricId !== 'empty-game-rate' || result.status !== 'available') return result;
  const value=playerSummaryValue({kind:'count',count:result.components?.emptyGames,
    eligibleGames:result.components?.eligibleGames},result.metricId);
  return value ? {...result,value,summaryKind:'count'} :
    {...result,status:'unavailable',value:null,gaps:[...(result.gaps ?? []),'OFFENSIVE_ELIGIBILITY']};
}

export function dashboardMetricResult(result) {
  // Qualification and ranking consume the full records before this projection.
  // Cards need five named rows and the full counts; inspection fetches details.
  const {playerResults, diagnostics, progressEvidence, reviewEvidence, evidence,
    runnerBoundaryStates, runs, consequences, unresolvedRuns, unresolvedPlateAppearances,
    unresolvedEmptyGames, ...summary} = result;
  const inventory = rows => {
    const gapCounts = {};
    for (const row of rows) for (const gap of new Set(row?.gaps ?? (row?.gap ? [row.gap] : [])))
      gapCounts[gap] = (gapCounts[gap] ?? 0) + 1;
    return {count:rows.length, ...(Object.keys(gapCounts).length ? {gapCounts} : {})};
  };
  const details = {...result.detailSummary};
  for (const [key, rows] of Object.entries({playerResults, diagnostics, reviewEvidence, evidence,
    runnerBoundaryStates, runs, consequences, unresolvedRuns, unresolvedPlateAppearances, unresolvedEmptyGames})) {
    if (Array.isArray(rows)) details[key] = {...inventory(rows),
      ...(['runs','consequences'].includes(key) && rows.length === 1 ? {singleValue:rows[0].value} : {})};
  }
  if (progressEvidence) details.progressEvidence = Object.fromEntries(
    Object.entries(progressEvidence).filter(([, rows]) => Array.isArray(rows)).map(([key, rows]) => [key, inventory(rows)]));
  if (result.coverage) {
    const {byGame, ...coverage} = result.coverage;
    if (Array.isArray(byGame)) details.byGame = inventory(byGame);
    if (coverage.battingParticipation) {
      const {players, ...participation} = coverage.battingParticipation;
      coverage.battingParticipation = {...participation,
        ...(Array.isArray(players) ? {playerCount:players.length} : {})};
    }
    summary.coverage = coverage;
  }
  if (Array.isArray(result.rankingCoverage?.excludedPlayerGames)) {
    const {excludedPlayerGames, ...coverage} = result.rankingCoverage;
    summary.rankingCoverage = {...coverage, excludedPlayerGameCount:excludedPlayerGames.length};
    details.excludedPlayerGames = inventory(excludedPlayerGames);
  }
  const preview = board => {
    const groups = board.groups?.map(preview);
    return {...board, qualifiedRows:board.qualifiedRows ?? board.rows?.length ?? 0,
      rows:groups ? groups.flatMap(group => group.rows) : (board.rows ?? []).slice(0, 5),
      ...(groups ? {groups} : {})};
  };
  return {...summary,
    ...(result.leaderboard ? {leaderboard:preview(result.leaderboard)} : {}),
    detailSummary:details,
    ...(result.byMechanism ? {byMechanism:Object.fromEntries(Object.entries(result.byMechanism)
      .map(([key, group]) => [key, dashboardMetricResult(group)]))} : {})};
}

export function playerLeaderboard(result, metric, dateScope, mechanism = null) {
  if (['adjudication-volatility', 'review-dependence-rate'].includes(metric.id) && mechanism === null) {
    // Keep each review mechanism's distinct denominator and score.
    if (result.playerResults !== undefined && (!Array.isArray(result.playerResults) ||
        result.playerResults.some(row => !REVIEW_MECHANISMS.some(([id]) => row?.mechanism === id))))
      return {status:'unavailable', rows:[], gaps:['REVIEW_MECHANISM_UNKNOWN'], message:'Review mechanisms must be established before ranking players.'};
    const groups = REVIEW_MECHANISMS.map(([id, label]) => ({mechanism:id, label,
      ...playerLeaderboard(result.byMechanism?.[id] ?? {...result,
        playerResults:result.playerResults?.filter(row => row.mechanism === id)}, metric, dateScope, id)}));
    const rows = groups.flatMap(group => group.rows.map(row => ({...row, mechanism:group.mechanism, mechanismLabel:group.label})));
    return {status:rows.length ? 'available' : groups.every(group => group.status === 'empty') ? 'empty' : 'unavailable',
      rows, groups, summaryKind:'mean', unit:metric.unit, order:'Highest scores first',
      qualification:{status:'defined', kind:'no-participation-minimum', rule:'All supported player values, with review mechanisms kept separate. No participation minimum.'},
      gaps:[...new Set(groups.flatMap(group => group.gaps ?? []))],
      message:rows.length ? rows.length + ' player entries across separate review mechanisms' : 'No supported review player results are available for this period.'};
  }
  const count = participationPolicies.countMetrics.includes(metric.id);
  const observationUnit = participationPolicies.observationUnits[metric.id] ?? 'observations';
  const qualification = {status:'defined', kind:'no-participation-minimum',
    policyId:'no-participation-minimum',
    rule:'All players with a supported value for the selected period. No participation minimum.'};
  const board = {status:'unavailable', rows:[], qualification,
    summaryKind:count ? 'count' : 'mean', unit:count ? 'games' : metric.unit,
    order:'Highest scores first'};
  if (result.gaps?.includes('FAMILY_PUBLICATION_PENDING')) return {...board,
    gaps:['FAMILY_PUBLICATION_PENDING'], populationComplete:false,
    message:'This metric is waiting for prepared results for the selected range.'};
  // Use the trusted prepared player aggregates, without a participation filter.
  const partialCoverage = result.playerRecordsComplete === true &&
    result.rankingCoverage?.policy === 'complete-player-selected-range-v1' &&
    Number.isSafeInteger(result.rankingCoverage.excludedPlayers) && result.rankingCoverage.excludedPlayers >= 0;
  if ((result.playerPopulationComplete !== true && !partialCoverage) || !Array.isArray(result.playerResults)) return {
    ...board, gaps:['COMPLETE_PLAYER_SCORES'], message:'Complete player scores are not yet available for this period.'};
  const seen = new Set(), rows = [];
  for (const row of result.playerResults) {
    const channelSummary = metric.id === 'contribution-path-diversity' ? playerChannelSummary(row.aggregate) : null;
    const value = playerSummaryValue(row.aggregate, metric.id);
    const sameScope = dateScope && ['startDate', 'endDate', 'gameSet'].every(key =>
      typeof dateScope[key] === 'string' && row.dateScope?.[key] === dateScope[key]);
    if (!sameScope || row.metricId !== metric.id || row.status !== 'available' || row.completeParticipation !== true ||
        !/^https:\/\/baseballontology\.org\/data\/player\/\d+$/u.test(row.player ?? '') || seen.has(row.player) ||
        (mechanism && row.mechanism !== mechanism) || !(channelSummary || value))
      return {...board, gaps:['PLAYER_SCORE_COVERAGE'], message:'Player scores are incomplete for this period.'};
    seen.add(row.player);
    const observationCount = channelSummary?.count ?? row.aggregate.count;
    const unit = channelSummary ? 'positive channel occurrences' : observationUnit;
    const observationLabel = count ? row.aggregate.eligibleGames + ' eligible games' : observationCount + ' ' + unit;
    rows.push({player:row.player, name:row.playerLabel?.trim() || 'Player #' + row.player.split('/').at(-1),
      value, ...(channelSummary ? {approximateValue:channelSummary.approximateValue, channelCounts:channelSummary.channelCounts} : {}),
      observationCount, observationUnit:unit, observationLabel,
      plateAppearances:row.plateAppearances, battingGames:row.battingGames, teamGames:row.teamGames,
      ...(row.independentRunningEpisodes != null ? {independentRunningEpisodes:row.independentRunningEpisodes} : {}),
      // Retain null compatibility fields for clients that used to show minima.
      minimumPA:null, minimumBattingGames:null, minimumObservations:null,
      qualificationLabel:observationLabel});
  }
  const compare = (a, b) => {
    // Logarithmic scores retain exact inputs but use approximate arithmetic.
    if (metric.id === 'contribution-path-diversity') return Math.sign(a.approximateValue - b.approximateValue);
    const difference = BigInt(a.value.numerator) * BigInt(b.value.denominator) - BigInt(b.value.numerator) * BigInt(a.value.denominator);
    return difference < 0n ? -1 : difference > 0n ? 1 : 0;
  };
  rows.sort((a, b) => -compare(a, b) || a.player.localeCompare(b.player));
  rows.forEach((row, index) => {row.rank = index && compare(row, rows[index - 1]) === 0 ? rows[index - 1].rank : index + 1;});
  const excluded = result.rankingCoverage?.excludedPlayers ?? 0;
  return {...board, status:rows.length ? 'available' : 'empty',
    rows, belowMinimum:0, qualificationExcludedPlayers:0, gaps:[],
    populationComplete:result.playerPopulationComplete === true, excludedPlayers:excluded,
    coverageMessage:excluded ? excluded + ' players excluded because their full selected-range record is incomplete. Rankings cover complete records only.' : '',
    message:rows.length ? rows.length + ' players' : 'No supported player values are available for this period.'};
}

export function dashboardReadiness(metrics, expectedIds) {
  // Consume the same qualified boards shown by the UI. Aggregate scores and
  // successful SQL delivery alone are not evidence of populated player cards.
  const cards = expectedIds.map(metricId => {
    const matches = metrics.filter(metric => metric.metricId === metricId);
    const metric = matches.length === 1 ? matches[0] : null;
    const board = metric?.leaderboard;
    const groups = board?.groups ?? [board];
    const populationComplete = groups.length > 0 && groups.every(group =>
      ['available', 'empty'].includes(group?.status) && group.populationComplete === true);
    const qualifiedRows = board?.status === 'available' ? board.qualifiedRows ?? board.rows?.length ?? 0 : 0;
    return {metricId, status:qualifiedRows ? 'populated' : populationComplete ? 'no-qualifiers' : 'unavailable',
      populationComplete, qualifiedRows,
      gaps:[...new Set([...(metric?.playerSummaryGaps ?? []), ...(board?.gaps ?? []),
        ...(metric ? [] : [matches.length ? 'DUPLICATE_METRIC_RESULT' : 'MISSING_METRIC_RESULT'])])],
      ...(board?.groups ? {mechanisms:board.groups.map(group => ({mechanism:group.mechanism,
        status:group.status, qualifiedRows:group.qualifiedRows ?? group.rows?.length ?? 0, gaps:group.gaps ?? []}))} : {})};
  });
  const populatedLeaderboards = cards.filter(card => card.status === 'populated').length;
  const completePopulations = cards.filter(card => card.populationComplete).length;
  return {expectedLeaderboards:expectedIds.length, populatedLeaderboards, completePopulations,
    emptyLeaderboards:cards.filter(card => card.status === 'no-qualifiers').length,
    unavailableLeaderboards:cards.filter(card => card.status === 'unavailable').length,
    ready:expectedIds.length > 0 && completePopulations === expectedIds.length,
    cards};
}

export function metricDisplayTargets(consequences = []) {
  const targets = new Map();
  for (const row of consequences) {
    if (!/^https:\/\/w3id\.org\/baseball\/graph\/game\/\d+$/.test(row.graph)) throw new TypeError('Invalid display graph.');
    for (const entity of [row.batter, ...(row.movements ?? []).map(m => m.runner)]) {
      if (!/^https:\/\/baseballontology\.org\/data\/player\/\d+$/.test(entity)) throw new TypeError('Invalid display player.');
      targets.set(JSON.stringify([row.graph, entity]), { graph: row.graph, entity });
    }
  }
  return [...targets.values()];
}

export async function compileMetricDisplayQuery(targets) {
  if (!targets.length) return null;
  // Validate even when called independently of metricDisplayTargets.
  metricDisplayTargets(targets.map(t => ({ graph: t.graph, batter: t.entity })));
  const source = await readFile(new URL('../options/metric-display-labels.rq', root), 'utf8');
  return source.replace('# DATASET', [...new Set(targets.map(t => t.graph))].sort().map(g => `FROM NAMED <${g}>`).join('\n'))
    .replace('# DISPLAY_ROWS', targets.map(t => `(<${t.graph}> <${t.entity}>)`).join('\n'));
}

export function metricLabelIndex(labels) {
  const index = new Map();
  for (const {entity, graph, label} of labels) {
    if (!index.has(entity)) index.set(entity, new Map());
    const graphs = index.get(entity);
    if (!graphs.has(graph)) graphs.set(graph, new Set());
    graphs.get(graph).add(label);
  }
  return index;
}

export function labelMetricPlayers(metric, labels) {
  const index = labels instanceof Map ? labels : metricLabelIndex(labels);
  const named = row => {
    const graphs = new Set(row.graphs ?? (metric.runs ?? []).filter(run => run.runner === row.player).map(run => run.graph));
    const playerNames = index.get(row.player), names = new Set();
    for (const graph of graphs) for (const name of playerNames?.get(graph) ?? []) names.add(name);
    if (names.size === 1) return { ...row, playerLabel: [...names][0] };
    if (names.size > 1) { const { playerLabel, ...unnamed } = row; return unnamed; }
    return row;
  };
  return { ...metric,
    ...(Array.isArray(metric.playerResults) ? {playerResults:metric.playerResults.map(named)} : {}),
    ...(metric.byMechanism ? {byMechanism:Object.fromEntries(Object.entries(metric.byMechanism)
      .map(([id, result]) => [id, labelMetricPlayers(result, index)]))} : {}) };
}

export function normalizeMetricDisplayLabels(bindings, targets) {
  const allowed = new Set(targets.map(t => JSON.stringify([t.graph, t.entity]))), labels = new Map();
  for (const row of bindings) {
    const key = JSON.stringify([row.graph?.value, row.entity?.value]);
    if (!allowed.has(key) || row.graph?.type !== 'uri' || row.entity?.type !== 'uri'
      || row.label?.type !== 'literal' || typeof row.label.value !== 'string' || !row.label.value.trim()) continue;
    if (!labels.has(key)) labels.set(key, new Set());
    labels.get(key).add(row.label.value);
  }
  return targets.flatMap(t => {
    const values = labels.get(JSON.stringify([t.graph, t.entity]));
    return values?.size === 1 ? [{ ...t, label: [...values][0] }] : [];
  });
}

export async function metricCatalog({includeStrictDefense = false} = {}) {
  const [catalog, register, presentation] = await Promise.all([
    readFile(new URL('metric-catalog.json', root), 'utf8'),
    readFile(new URL('gap-register.json', root), 'utf8'),
    readFile(new URL('../metric-presentation.json', import.meta.url), 'utf8'),
  ]);
  const source = JSON.parse(catalog), display = JSON.parse(presentation);
  const metrics = source.metrics.filter(metric => display.metrics[metric.id].visibility !== 'backend' ||
      (includeStrictDefense && STRICT_DEFENSE.has(metric.id)))
    .map(metric => ({ ...metric, technicalLabel: metric.label, technicalUnit: metric.unit,
      unit: display.metrics[metric.id].displayUnit ?? metric.unit,
      technicalDefinition: metric.userDefinition, label: display.metrics[metric.id].label,
      userDefinition: display.metrics[metric.id].summary, presentation: {...display.metrics[metric.id],
        playerSummary:display.metrics[metric.id].playerSummary ?? display.defaultPlayerSummary} }));
  const requirements = new Set(metrics.flatMap(metric => metric.requires));
  return { ...source, gapRegister: { ...JSON.parse(register),
    gaps: JSON.parse(register).gaps.filter(gap => requirements.has(gap.id) ||
      gap.requiredFor?.some(id => metrics.some(metric => metric.id === id))) },
    presentationVersion: display.version, playerPresentationDecision: display.playerPresentationDecision,
    selectedRangeDecision: display.selectedRangeDecision,
    groups: display.groups, metrics };
}

export function validateMetricRequest(input, catalog) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw new TypeError('Expected a metric request.');
  const allowed = new Set(['metricId', 'dateScope', 'gameSet']);
  if (Object.keys(input).some(key => !allowed.has(key))) throw new TypeError('Only metric, date scope and game set may be selected.');
  if (!catalog.metrics.some(metric => metric.id === input.metricId)) throw new RangeError('Unknown metric.');
  if (input.gameSet !== undefined && !['regular_season', 'all_star'].includes(input.gameSet)) throw new RangeError('Unsupported game set.');
  const dateScope = input.dateScope ?? { preset: 'season_to_date' };
  if (!dateScope || typeof dateScope !== 'object' || Array.isArray(dateScope)) throw new TypeError('Invalid date scope.');
  if (!['one_day', 'seven_days', 'thirty_days', 'season_to_date', 'custom'].includes(dateScope.preset)) throw new RangeError('Invalid date preset.');
  if (Object.keys(dateScope).some(k => !['preset', 'startDate', 'endDate'].includes(k))) throw new TypeError('Invalid date scope field.');
  for (const key of ['startDate', 'endDate']) {
    if (dateScope[key] !== undefined && (typeof dateScope[key] !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(dateScope[key]) ||
      !Number.isFinite(Date.parse(dateScope[key])) || new Date(dateScope[key]).toISOString().slice(0, 10) !== dateScope[key])) {
      throw new TypeError('Dates must be valid YYYY-MM-DD values.');
    }
  }
  if (dateScope.preset === 'custom' && (!dateScope.startDate || !dateScope.endDate || dateScope.startDate > dateScope.endDate)) {
    throw new RangeError('Select an ordered custom date range.');
  }
  return { route: 'metric-suite', metricId: input.metricId, dateScope, gameSet: input.gameSet ?? 'regular_season' };
}

export function validateDashboardRequest(input, catalog) {
  if (!input || typeof input !== 'object' || Array.isArray(input) ||
      Object.keys(input).some(key => !['dateScope', 'gameSet'].includes(key))) {
    throw new TypeError('Only date scope and game set may be selected for the dashboard.');
  }
  const { metricId, ...validated } = validateMetricRequest({ ...input, metricId: catalog.metrics[0].id }, catalog);
  return { ...validated, view: 'dashboard' };
}

export async function compileMetricEvidenceQuery(graphs) {
  if (!Array.isArray(graphs) || graphs.some(g => typeof g !== 'string' || !/^https:\/\/w3id\.org\/baseball\/graph\/game\/\d+$/.test(g))) {
    throw new TypeError('Invalid authoritative graph scope.');
  }
  const selected = [...new Set(graphs)].sort();
  if (!selected.length) return 'SELECT ?graph ?game ?kind ?entity WHERE { BIND(0 AS ?emptyScope) FILTER(?emptyScope = 1) }';
  const values = selected.length ? `VALUES ?graph { ${selected.map(g => `<${g}>`).join(' ')} }` : 'FILTER(false)';
  const prefixes = new Set();
  const sources = await Promise.all(['suite-evidence.rq', 'runner-movement-evidence.rq', 'pitch-count-evidence.rq', 'runner-location-evidence.rq'].map(async name => {
    const source = (await readFile(new URL(name, root), 'utf8')).replace(/\r\n/g, '\n').replaceAll('bfo:', 'obo:');
    for (const prefix of source.match(/^PREFIX .+$/gm) ?? []) prefixes.add(prefix);
    return source.replace(/^PREFIX .+\n/gm, '').replace('WHERE {', `WHERE {\n  ${values}`);
  }));
  // Keep the authoritative fallback and Python SQL extractor equivalent.
  // A cross-runtime regression compares the complete compiled query text.
  const dataset = selected.map(g => `\nFROM NAMED <${g}>`).join('');
  return [...prefixes].sort().join('\n') + '\nSELECT *' + dataset + '\nWHERE {\n{ {\n' + sources[0]
    + '\n} } UNION { {\n' + sources[1]
    + '\n} BIND("runner_movement" AS ?kind) BIND(?resolution AS ?entity) }'
    + '\nUNION { {\n' + sources[2] + '\n} BIND("pitch_count" AS ?kind) }'
    + '\nUNION { {\n' + sources[3] + '\n} BIND("runner_location" AS ?kind) BIND(?stasis AS ?entity) }\n}';
}

export async function metricDisplay(result) {
  const definitions = new Map((await metricCatalog({includeStrictDefense:!result.metrics})).metrics.map(metric => [metric.id, metric]));
  const display = result.display ?? {source:'identifier-fallback',labels:[]};
  const labels = metricLabelIndex(display.labels);
  const ranked = metric => {
    const named = labelMetricPlayers(metric, labels);
    return definitions.has(metric.metricId) ? {...publicMetricResult(named),
      leaderboard:playerLeaderboard(named, definitions.get(metric.metricId), result.dateScope)} : named;
  };
  if (result.metrics) {
    const available = result.metrics.filter(metric => definitions.has(metric.metricId));
    // An older immutable publication may predate a new public product.
    // Keep its supported results; missing products have no implied score.
    for (const metricId of definitions.keys()) if (!available.some(metric => metric.metricId === metricId))
      available.push({metricId,status:'unavailable',value:null,playerPopulationComplete:false,
        playerSummaryGaps:['FAMILY_PUBLICATION_PENDING'],gaps:['FAMILY_PUBLICATION_PENDING'],
        coverage:{games:result.graphCount,populationComplete:false}});
    const metrics = available.map(ranked).map(dashboardMetricResult);
    const {labels:unusedLabels, ...displaySource} = display;
    return {...result, metrics, display:displaySource, dashboardReadiness:dashboardReadiness(metrics, [...definitions.keys()])};
  }
  return {...result, metric:ranked(result.metric), display};
}
