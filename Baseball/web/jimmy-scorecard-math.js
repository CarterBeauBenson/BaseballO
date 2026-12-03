// Reproduce entered worksheet numbers, not baseball play attribution.
// A blank contributes zero only because the source uses spreadsheet SUM.
function points(value) {
  if (value === null) return 0;
  if (!Number.isSafeInteger(value) || value < 0) {
    throw new TypeError('Scorecard entries must be nonnegative integers or explicit blanks.');
  }
  return value;
}

function totals(entries) {
  const result = { available: 0, bat: 0, mov: 0, run: 0 };
  for (const entry of entries) {
    for (const key of Object.keys(result)) result[key] += points(entry[key]);
  }
  result.gained = result.bat + result.mov + result.run;
  result.ratio = result.available === 0 ? null : result.gained / result.available;
  return result;
}

export function summarizePlayer(player) {
  return { ...player, ...totals(player.appearances) };
}

export function summarizeScorecard(players) {
  const ranked = players.map(summarizePlayer);
  ranked.sort((a, b) => {
    if (a.ratio === null && b.ratio !== null) return 1;
    if (b.ratio === null && a.ratio !== null) return -1;
    return (b.gained * a.available - a.gained * b.available) || a.name.localeCompare(b.name);
  });
  return { players: ranked, totals: totals(ranked) };
}
