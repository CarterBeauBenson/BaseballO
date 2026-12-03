import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { summarizePlayer, summarizeScorecard } from '../jimmy-scorecard-math.js';

const data = JSON.parse(await readFile(new URL('../jimmy-scorecard-data.json', import.meta.url), 'utf8'));

test('every published player summary reproduces, including substitute and zero rows', () => {
  const result = summarizeScorecard(data.players);
  assert.equal(result.players.length, 10);
  assert.equal(data.players.reduce((sum, p) => sum + p.appearances.length, 0), 35);
  for (const player of result.players) {
    assert.equal(player.available, player.sourceSummary.available, player.name);
    assert.equal(player.gained, player.sourceSummary.gained, player.name);
    assert.ok(Math.abs(player.ratio - player.sourceSummary.ratio) < 1e-8, player.name);
  }
  assert.deepEqual(result.players.map(p => [p.name, p.gained, p.available]), [
    ['William Contreras', 8, 26], ['Christian Yelich', 8, 34],
    ['Cooper Pratt', 6, 29], ['David Hamilton', 5, 26],
    ['Jackson Chourio', 6, 32], ['Brice Turang', 6, 36],
    ['Sal Frelick', 3, 22], ['Jake Bauers', 3, 32],
    ['Garrett Mitchell', 0, 40], ['Gary Sanchez', 0, 12],
  ]);
  // The source footer accidentally excludes Chourio's 6/32. Retain him.
  assert.deepEqual(result.totals, { available: 289, bat: 28, mov: 13, run: 4, gained: 45, ratio: 45 / 289 });
});

test('source blanks remain explicit and running contributes to the pooled numerator', () => {
  const yelich = data.players.find(p => p.name === 'Christian Yelich');
  assert.equal(yelich.appearances.at(-1).bat, null);
  assert.equal(summarizePlayer(yelich).gained, 8);
  assert.equal(yelich.appearances.at(-1).bat, null);
  const frelick = data.players.find(p => p.name === 'Sal Frelick');
  assert.equal(summarizePlayer(frelick).ratio, 3 / 22);
  assert.equal(frelick.appearances[0].run, 1);
  // Do not turn an absent batting denominator into a zero rate.
  assert.equal(summarizePlayer({ name: 'No denominator', appearances: [] }).ratio, null);
});
