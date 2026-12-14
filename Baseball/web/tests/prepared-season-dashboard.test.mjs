import assert from 'node:assert/strict';
import { mkdtemp, mkdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { DatabaseSync } from 'node:sqlite';
import { prepareSeasonDashboard, readPreparedDashboard } from '../prepare-season-dashboard.mjs';

test('the default overview serves only its published family inputs and intact SQL row', async t => {
  const state = await mkdtemp(join(tmpdir(), 'baseballo-season-overview-'));
  t.after(() => rm(state, {recursive:true, force:true}));
  const dashboard = join(state, 'serving', 'dashboard');
  await mkdir(join(dashboard, 'builds'), {recursive:true});
  const databasePath = join(dashboard, 'builds', 'offense.sqlite');
  await writeFile(databasePath, 'immutable family snapshot');
  const pointerPath = join(state, 'serving', 'dashboard-current.json');
  const pointer = {artifactType:'baseballo-dashboard-serving-pointer', databasePath,
    families:{offense:{databasePath, buildId:'one'}}};
  await writeFile(pointerPath, JSON.stringify(pointer));
  const season = {execution:'materialized-sql', metrics:[], graphCount:1, dateScope:{gameSet:'regular_season'},
    serving:{families:{offense:{status:'published', buildId:'one'}}}};
  assert.equal(await readPreparedDashboard(state), null);
  assert.equal(await prepareSeasonDashboard(state, async () => season), 'prepared');
  const first = await readPreparedDashboard(state);
  assert.equal(first.metrics.length, 19);
  assert.equal(first.dashboardReadiness.populatedLeaderboards, 0);
  assert.equal(await prepareSeasonDashboard(state, () => assert.fail('current publication was reread')), 'current');

  const db = new DatabaseSync(join(dashboard, 'season-overview.sqlite'));
  db.exec("UPDATE overview SET payload='{}'");
  db.close();
  assert.equal(await readPreparedDashboard(state), null);
  assert.equal(await prepareSeasonDashboard(state, async () => season), 'prepared');
  await writeFile(databasePath, 'different immutable family snapshot');
  assert.equal(await readPreparedDashboard(state), null);
  assert.equal(await prepareSeasonDashboard(state, async () => {
    pointer.familyBuildStatus = {offense:{status:'waiting-for-source'}};
    await writeFile(pointerPath, JSON.stringify(pointer));
    return season;
  }), 'publication-changed');
  assert.equal(await readPreparedDashboard(state), null);
});
