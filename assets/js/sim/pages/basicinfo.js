import { h, panel, table, fmt, datasetPicker, sliceDs, plot, spinner, wait } from '../ui.js';
import { colStats, histogram, isNull } from '../../core/stats.js';

function overview(ds) {
  let missing = 0;
  for (const c of ds.columns) for (const v of ds.data[c.name]) if (isNull(v)) missing++;
  const seen = new Set(); let dup = 0;
  for (let i = 0; i < ds.rows; i++) {
    const k = JSON.stringify(ds.columns.map(c => ds.data[c.name][i]));
    if (seen.has(k)) dup++; else seen.add(k);
  }
  const num = ds.columns.filter(c => c.dtype !== 'object').length;
  const cells = ds.rows * ds.columns.length;
  return [
    ['num_of_obs', ds.rows], ['num_of_var', ds.columns.length],
    ['missing_cell', missing], ['missing_cell_ratio(%)', cells ? (missing / cells) * 100 : 0],
    ['duplicated_rows', dup], ['duplicated_rows_ratio(%)', ds.rows ? (dup / ds.rows) * 100 : 0],
    ['Numeric', num], ['Categorical', ds.columns.length - num],
  ];
}

function colCard(c, values) {
  const s = colStats(values, c.dtype);
  const isNum = c.dtype !== 'object';
  const basic = [['size', s.size], ['distinct', s.distinct], ['distinct(%)', s.distinct_pct], ['missing', s.missing], ['missing(%)', s.missing_pct]];
  if (isNum) basic.push(['zeros', s.zeros], ['zeros(%)', s.zeros_pct], ['mean', s.mean], ['median', s.median], ['sum', s.sum],
    ['sd', s.sd], ['skewness', s.skewness], ['minimum', s.minimum], ['maximum', s.maximum]);
  const chart = h('div', { class: 'chart sm' });
  const card = h('div', { class: 'col-card' },
    h('div', { class: 'col-h' }, h('b', {}, c.name), h('span', { class: 'tag' }, isNum ? `Numeric (${c.dtype})` : 'Categorical (object)')),
    h('div', { class: 'col-grid' },
      table(['항목', '값'], basic),
      isNum ? table(['분위수', '값'], [['min', s.min], ['5th_per', s.p5], ['q1', s.q1], ['median', s.median], ['q3', s.q3], ['95th_per', s.p95], ['max', s.max]]) : null,
      table(['value', 'count', 'frequency(%)'], s.top5.map(([v, n, p]) => [fmt(v), n, p])),
      chart));
  requestAnimationFrame(() => {
    if (isNum) {
      const hg = histogram(values);
      plot(chart, [{ type: 'bar', x: hg.counts.map((_, i) => hg.start + (i + 0.5) * hg.width), y: hg.counts, width: hg.width, marker: { color: '#3d6ee8' } }],
        { height: 220, bargap: 0.05, title: { text: 'histogram', font: { size: 11 } } });
    } else {
      const t = s.top5.slice().reverse();
      plot(chart, [{ type: 'bar', orientation: 'h', y: t.map(x => String(x[0])), x: t.map(x => x[1]), marker: { color: '#3d6ee8' } }],
        { height: 220, title: { text: 'histogram', font: { size: 11 } }, margin: { l: 90, r: 20, t: 30, b: 40 } });
    }
  });
  return card;
}

export function render(el, ctx) {
  const out = h('div');
  const picker = datasetPicker(ctx, async ({ name, range }) => {
    const done = spinner('분석 중입니다...'); await wait(400);
    try {
      const ds = sliceDs(ctx.store.dataset(name), range);
      out.replaceChildren(
        panel(`Overview — ${name} (분석 행 수 ${ds.rows})`, table(['항목', '값'], overview(ds))),
        panel('Variables', ...ds.columns.map(c => colCard(c, ds.data[c.name]))),
      );
    } finally { done(); }
  });
  el.append(h('h2', { class: 'page-t' }, '데이터 분석 · 기초정보분석'),
    panel('분석 설정', picker, picker.fire ? h('button', { class: 'btn primary mt', onclick: () => picker.fire() }, '분석') : null), out);
}
