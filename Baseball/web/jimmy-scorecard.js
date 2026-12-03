import { summarizePlayer, summarizeScorecard } from '/jimmy-scorecard-math.js';

const $ = id => document.getElementById(id);
const percent = value => value === null ? '—' : new Intl.NumberFormat('en-US', { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(value);
const number = value => value === null ? '—' : new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(value);
const valueText = value => typeof value === 'string' ? value : JSON.stringify(value);
let sourceData;
let calculated;

function element(tag, text, className) {
  const item = document.createElement(tag);
  if (text !== undefined && text !== null) item.textContent = String(text);
  if (className) item.className = className;
  return item;
}

function numericCell(value, reference) {
  const cell = element('td', number(value), 'numeric');
  if (reference) cell.append(element('small', valueText(reference), 'cell-reference'));
  return cell;
}

function totalRow(total, label, firstColumns, showRatio) {
  const row = element('tr');
  const heading = element('th', label);
  heading.scope = 'row';
  heading.colSpan = firstColumns;
  row.append(heading);
  if (showRatio) {
    for (const key of ['bat', 'mov', 'run']) row.append(numericCell(total[key]));
    row.append(element('td', `${number(total.gained)} / ${number(total.available)}`, 'numeric'));
    row.append(element('td', percent(total.ratio), 'numeric'));
  } else {
    for (const key of ['available', 'bat', 'mov', 'run', 'gained']) row.append(numericCell(total[key]));
  }
  return row;
}

function renderPlayer(id, moveFocus = false) {
  const selected = sourceData.players.find(player => String(player.id) === String(id));
  if (!selected) return;
  const player = summarizePlayer(selected);
  for (const button of $('player-rows').querySelectorAll('button')) {
    const current = button.dataset.playerId === String(player.id);
    button.setAttribute('aria-expanded', String(current));
    button.closest('tr').classList.toggle('selected', current);
  }
  $('player-name').textContent = player.name;
  $('player-origin').textContent = `Source row ${player.sourceRow} · ${sourceData.source.sheetName}`;
  $('player-ratio').textContent = percent(player.ratio);
  $('player-fraction').textContent = `${number(player.gained)} gained / ${number(player.available)} available`;
  $('player-equation').textContent = `${number(player.bat)} BAT + ${number(player.mov)} MOV + ${number(player.run)} RUN = ${number(player.gained)} points gained`;
  const rows = player.appearances.map(appearance => {
    const row = element('tr');
    const heading = element('th', appearance.label);
    heading.scope = 'row';
    if (appearance.note) heading.append(element('small', valueText(appearance.note), 'appearance-note'));
    row.append(heading);
    for (const key of ['available', 'bat', 'mov', 'run']) {
      row.append(numericCell(appearance[key], appearance.sourceCells?.[key]));
    }
    row.append(numericCell((appearance.bat ?? 0) + (appearance.mov ?? 0) + (appearance.run ?? 0)));
    return row;
  });
  $('appearance-rows').replaceChildren(...rows);
  $('player-total-row').replaceChildren(totalRow(player, 'Recomputed total', 1, false));
  const original = player.sourceSummary;
  $('player-source-summary').textContent = original
    ? `The source summary records ${number(original.gained)} gained and ${number(original.available)} available. This page totals the individual entries above; source calculation differences are documented below.`
    : 'The totals above are recomputed from the individual scorecard entries.';
  if (moveFocus) {
    $('player-name').focus({ preventScroll: true });
    $('player-detail').scrollIntoView({ block: 'start' });
  }
}

function renderRankings() {
  const rows = calculated.players.map((player, index) => {
    const row = element('tr');
    row.append(element('td', index + 1, 'rank'));
    const heading = element('th');
    heading.scope = 'row';
    const button = element('button', player.name, 'player-select');
    button.type = 'button';
    button.dataset.playerId = String(player.id);
    button.setAttribute('aria-controls', 'player-detail');
    button.setAttribute('aria-expanded', 'false');
    button.setAttribute('aria-label', `Inspect ${player.name}’s scorecard entries`);
    button.addEventListener('click', () => renderPlayer(player.id, true));
    heading.append(button);
    row.append(heading);
    for (const key of ['bat', 'mov', 'run']) row.append(numericCell(player[key]));
    row.append(element('td', `${number(player.gained)} / ${number(player.available)}`, 'numeric'));
    row.append(element('td', percent(player.ratio), 'numeric rank-percent'));
    return row;
  });
  $('player-rows').replaceChildren(...rows);
  $('scorecard-total-row').replaceChildren(totalRow(calculated.totals, 'All source players', 2, true));
}

function renderDisclosures() {
  const issues = sourceData.sourceIssues || [];
  $('source-issues-summary').textContent = `Source calculation notes (${issues.length})`;
  $('source-issues-list').replaceChildren(...issues.map(issue => {
    const article = element('article', undefined, 'disclosure-item');
    article.append(element('h3', `Cell ${issue.cell}`), element('p', valueText(issue.issue)));
    if (issue.correction) article.append(element('p', valueText(issue.correction), 'correction'));
    return article;
  }));
  if (!issues.length) $('source-issues-list').append(element('p', 'No source calculation differences are recorded for this capture.'));
  const rules = sourceData.unresolvedRules || [];
  $('rule-questions-summary').textContent = `Rules still to establish for season results (${rules.length})`;
  $('rule-questions-list').replaceChildren(...rules.map(rule => {
    const article = element('article', undefined, 'disclosure-item');
    article.append(element('h3', rule.title), element('p', valueText(rule.detail)));
    return article;
  }));
  if (!rules.length) $('rule-questions-list').append(element('p', 'No unresolved definitions are listed in this source capture.'));
}

function render() {
  const source = sourceData.source;
  $('sheet-name').textContent = source.sheetName;
  $('source-date').textContent = `Captured ${source.retrievedOn}`;
  $('total-players').textContent = number(calculated.players.length);
  $('total-gained').textContent = number(calculated.totals.gained);
  $('total-available').textContent = number(calculated.totals.available);
  $('total-ratio').textContent = percent(calculated.totals.ratio);
  const steps = ['Home to first', 'First to second', 'Second to third', 'Third to home'];
  $('base-weights').replaceChildren(...sourceData.weights.map((weight, index) => {
    const item = element('li');
    item.append(element('span', steps[index]), element('strong', weight), element('small', weight === 1 ? 'point' : 'points'));
    return item;
  }));
  const sourceUrl = new URL(source.url);
  if (!['https:', 'http:'].includes(sourceUrl.protocol)) throw new Error('The scorecard source link is invalid.');
  $('source-link').href = sourceUrl.href;
  $('capture-title').textContent = source.title;
  $('capture-sheet').textContent = source.sheetName;
  $('capture-date').textContent = source.retrievedOn;
  $('capture-hash').textContent = source.sha256;
  renderRankings();
  renderDisclosures();
  renderPlayer(calculated.players[0].id);
  $('scorecard').hidden = false;
  $('load-message').textContent = `Loaded all ${calculated.players.length} players from the published example.`;
  $('load-state').hidden = true;
}

async function load() {
  $('scorecard').hidden = true;
  $('load-state').hidden = false;
  $('retry-load').hidden = true;
  $('load-message').textContent = 'Loading the published scorecard…';
  try {
    const response = await fetch('/jimmy-scorecard-data.json', { cache: 'no-store' });
    if (!response.ok) throw new Error(`The scorecard could not be loaded (HTTP ${response.status}).`);
    sourceData = await response.json();
    calculated = summarizeScorecard(sourceData.players);
    if (!calculated.players.length) throw new Error('The source capture contains no player entries.');
    render();
  } catch (error) {
    $('load-message').textContent = error instanceof Error ? error.message : 'The scorecard could not be loaded.';
    $('retry-load').hidden = false;
  }
}

$('retry-load').addEventListener('click', load);
$('download-scorecard').addEventListener('click', () => {
  if (!sourceData || !calculated) return;
  const payload = { artifactType: 'baseballo-reproduction-of-jimmy-published-scorecard', scope: 'Published source example; not season results', source: sourceData.source, weights: sourceData.weights, ...calculated, sourceIssues: sourceData.sourceIssues, unresolvedRules: sourceData.unresolvedRules };
  const href = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2) + '\n'], { type: 'application/json' }));
  const link = element('a');
  link.href = href;
  link.download = 'jimmy-scorecard-reproduction.json';
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
});

load();
