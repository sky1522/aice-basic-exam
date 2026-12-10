import { h, panel, field, select, datasetPicker, sliceDs, plot, errorModal } from '../ui.js';
import { corrMatrix, isNull } from '../../core/stats.js';

const TYPES = [['scatter', '산점도'], ['heatmap', '히트맵'], ['box', '박스차트'], ['dist', '분포차트'], ['wordcloud', '워드클라우드 (시험 범위 외)', true]];

export function render(el, ctx) {
  let type = 'scatter';
  const opts = h('div', { class: 'row gap wrap' });
  const chart = h('div', { class: 'chart lg' });
  const sel = {};
  const picker = datasetPicker(ctx, ({ name, range }) => draw(sliceDs(ctx.store.dataset(name), range)));

  function cols(kind) {
    const ds = ctx.store.dataset(picker.current());
    return ds.columns.filter(c => kind === 'num' ? c.dtype !== 'object' : kind === 'cat' ? true : true).map(c => c.name);
  }
  function buildOpts() {
    opts.replaceChildren();
    if (!picker.current) return;
    const all = cols('all'), num = cols('num');
    const none = [['', '(선택 안 함)']];
    const s = (key, label, list, def, allowNone) => {
      if (sel[key] === undefined || (sel[key] && !list.includes(sel[key]))) sel[key] = def;
      opts.append(field(label, select(allowNone ? [...none, ...list] : list, sel[key], v => { sel[key] = v; })));
    };
    if (type === 'scatter') { s('x', 'X축', num, num[0]); s('y', 'Y축', num, num[1] || num[0]); s('hue', 'Hue', all, '', true); }
    if (type === 'box') { s('by', 'Y축 (수치형)', num, num[0]); s('bx', 'X축 (그룹)', all, '', true); s('bh', 'Hue', all, '', true); }
    if (type === 'dist') { s('d', '컬럼', all, all[0]); s('dh', 'Hue', all, '', true); }
    if (type === 'heatmap') {
      sel.hm = sel.hm && sel.hm.every(c => num.includes(c)) ? sel.hm : num.slice();
      const box = h('div', { class: 'checks' }, num.map(c => h('label', {}, h('input', {
        type: 'checkbox', checked: sel.hm.includes(c),
        onchange: e => { sel.hm = e.target.checked ? [...sel.hm, c] : sel.hm.filter(x => x !== c); },
      }), c)));
      opts.append(field('컬럼 선택 (수치형)', box));
    }
  }
  function groups(ds, col) {
    if (!col) return [[null, Array.from({ length: ds.rows }, (_, i) => i)]];
    const m = new Map();
    ds.data[col].forEach((v, i) => { const k = isNull(v) ? 'NaN' : String(v); if (!m.has(k)) m.set(k, []); m.get(k).push(i); });
    return [...m.entries()].sort((a, b) => (a[0] < b[0] ? -1 : 1));
  }
  const pick = (arr, idx) => idx.map(i => arr[i]);
  function draw(ds) {
    if (type === 'scatter') {
      const tr = groups(ds, sel.hue).map(([k, idx]) => ({ type: 'scattergl', mode: 'markers', name: k ?? '', x: pick(ds.data[sel.x], idx), y: pick(ds.data[sel.y], idx), marker: { size: 5, opacity: 0.7 } }));
      plot(chart, tr, { height: 480, xaxis: { title: sel.x }, yaxis: { title: sel.y }, showlegend: !!sel.hue, legend: { title: { text: sel.hue } } });
    } else if (type === 'heatmap') {
      if (sel.hm.length < 2) return errorModal('컬럼을 2개 이상 선택하세요.');
      const m = corrMatrix(ds.data, sel.hm);
      const z = sel.hm.map(a => sel.hm.map(b => m[a][b]));
      plot(chart, [{ type: 'heatmap', x: sel.hm, y: sel.hm, z, zmin: -1, zmax: 1, colorscale: 'RdBu', reversescale: true,
        text: z.map(r => r.map(v => (v === null ? '' : v.toFixed(3)))), texttemplate: '%{text}', hovertemplate: '%{y} / %{x}: %{z:.3f}<extra></extra>' }],
      { height: Math.max(480, sel.hm.length * 42), margin: { l: 140, r: 20, t: 30, b: 140 }, yaxis: { autorange: 'reversed' } });
    } else if (type === 'box') {
      const tr = groups(ds, sel.bh).map(([k, idx]) => ({
        type: 'box', name: k ?? sel.by, y: pick(ds.data[sel.by], idx), x: sel.bx ? pick(ds.data[sel.bx], idx).map(v => (isNull(v) ? 'NaN' : String(v))) : undefined,
        quartilemethod: 'linear', boxpoints: 'outliers',
      }));
      plot(chart, tr, { height: 480, boxmode: sel.bh ? 'group' : undefined, yaxis: { title: sel.by }, xaxis: { title: sel.bx || '' }, showlegend: !!sel.bh });
    } else if (type === 'dist') {
      const isNum = ds.columns.find(c => c.name === sel.d).dtype !== 'object';
      const tr = groups(ds, sel.dh).map(([k, idx]) => {
        const v = pick(ds.data[sel.d], idx).filter(x => !isNull(x));
        if (isNum) return { type: 'histogram', name: k ?? sel.d, x: v, opacity: sel.dh ? 0.6 : 1 };
        const m = new Map(); v.forEach(x => m.set(x, (m.get(x) || 0) + 1));
        const keys = [...m.keys()].sort();
        return { type: 'bar', name: k ?? sel.d, x: keys.map(String), y: keys.map(x => m.get(x)) };
      });
      plot(chart, tr, { height: 480, barmode: sel.dh ? 'overlay' : undefined, xaxis: { title: sel.d }, yaxis: { title: 'count' }, showlegend: !!sel.dh });
    }
  }

  const typeSel = select(TYPES, type, v => { type = v; buildOpts(); chart.replaceChildren(); });
  el.append(h('h2', { class: 'page-t' }, '데이터 분석 · 시각화분석'),
    panel('시각화 설정', picker, picker.fire ? h('div', {}, field('차트 종류', typeSel), opts, h('button', { class: 'btn primary mt', onclick: () => picker.fire() }, '차트 그리기')) : null),
    panel('결과', chart));
  buildOpts();
  picker.addEventListener('change', () => buildOpts());
}
