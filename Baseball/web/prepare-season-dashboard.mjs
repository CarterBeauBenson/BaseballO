import { createHash } from 'node:crypto';
import { readFile, stat } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { metricDisplay } from './query-builder/metric-suite-query-builder.js';
import { runJsonCommand } from './runtime-safety.mjs';

const project = fileURLToPath(new URL('../', import.meta.url));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const presentationFiles = [
  'web/prepare-season-dashboard.mjs', 'web/query-builder/metric-suite-query-builder.js',
  'web/metric-presentation.json', 'web/leaderboard-qualification.json',
  'sparql/metrics/metric-catalog.json', 'sparql/metrics/gap-register.json',
];
// Use the same text identity for the producer and server on Windows.
const presentation = hash(JSON.stringify(await Promise.all(presentationFiles.map(
  async file => hash((await readFile(join(project, file), 'utf8')).replaceAll('\r\n', '\n'))))));

function databasePath(state) {
  return join(state, 'serving', 'dashboard', 'season-overview.sqlite');
}

async function publicationKey(state) {
  const pointer = JSON.parse(await readFile(join(state, 'serving', 'dashboard-current.json'), 'utf8'));
  if (pointer.artifactType !== 'baseballo-dashboard-serving-pointer' || !pointer.families)
    throw new Error('Waiting for a published family dashboard');
  const builds = resolve(state, 'serving', 'dashboard', 'builds');
  const files = [...new Set([pointer, ...Object.values(pointer.families)].map(p => p.databasePath))].sort();
  const identities = await Promise.all(files.map(async file => {
    if (dirname(resolve(file)) !== builds) throw new Error('Dashboard database escaped its publication directory');
    const s = await stat(file, {bigint:true});
    if (!s.isFile()) throw new Error('Missing published dashboard database');
    return [file, ...[s.dev, s.ino, s.size, s.mtimeNs, s.ctimeNs].map(String)];
  }));
  return hash(JSON.stringify([presentation, pointer, identities]));
}

async function open(state, readOnly) {
  const { DatabaseSync } = await import('node:sqlite');
  return new DatabaseSync(databasePath(state), {readOnly, timeout:2000});
}

async function load(state, key) {
  const db = await open(state, true);
  try {
    const row = db.prepare('SELECT payload, sha256 FROM overview WHERE id=1 AND publication=?').get(key);
    if (!row || hash(row.payload) !== row.sha256) return null;
    return JSON.parse(row.payload);
  } finally { db.close(); }
}

export async function readPreparedDashboard(state) {
  if (!state) return null;
  const started = performance.now();
  try {
    const key = await publicationKey(state);
    const result = await load(state, key);
    if (!result) return null;
    result.serving.durationMs = Math.round((performance.now() - started) * 1000) / 1000;
    return result;
  } catch {
    // Old publications and a damaged projection use the ordinary paired SQL reader.
    return null;
  }
}

async function readFullSeason(state) {
  return runJsonCommand(process.env.BASEBALLO_PYTHON ?? 'python', [
    '-B', join(project, 'scripts', 'pipeline', 'query-serving-layer.py'), '--state-root', state,
  ], {
    input:{route:'metric-suite', view:'dashboard', gameSet:'regular_season', dateScope:{preset:'season_to_date'}},
    cwd:project, timeoutMs:120_000, stdoutLimit:128 * 1024 * 1024,
  });
}

// Dashboard SQL calls this on the published immutable families. Overviews and
// ordinary range/detail requests use the same player ranking and presentation.
export async function prepareSeasonDashboard(state, readSeason = readFullSeason) {
  const key = await publicationKey(state);
  try { if (await load(state, key)) return 'current'; }
  catch (error) { if (!['ERR_SQLITE_ERROR', 'ENOENT'].includes(error.code)) throw error; }
  const result = await readSeason(state);
  if (result.execution !== 'materialized-sql' || !result.serving?.families ||
      Object.values(result.serving.families).some(f => f.status === 'unavailable'))
    throw new Error('A published dashboard family could not be read');
  const payload = JSON.stringify(await metricDisplay(result));
  const digest = hash(payload);
  const db = await open(state, false);
  try {
    db.exec('BEGIN IMMEDIATE');
    if (await publicationKey(state) !== key) return 'publication-changed';
    db.exec('CREATE TABLE IF NOT EXISTS overview (id INTEGER PRIMARY KEY CHECK(id=1), ' +
      'publication TEXT NOT NULL, sha256 TEXT NOT NULL, payload TEXT NOT NULL)');
    db.prepare('INSERT OR REPLACE INTO overview VALUES (1,?,?,?)').run(key, digest, payload);
    db.exec('COMMIT');
  } finally { db.close(); }
  return 'prepared';
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const {values} = parseArgs({options:{'state-root':{type:'string'}}});
  if (!values['state-root']) throw new Error('Expected --state-root');
  console.log(JSON.stringify({status:await prepareSeasonDashboard(resolve(values['state-root']))}));
}
