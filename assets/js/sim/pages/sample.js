import { h, panel, table, datasetPicker, sliceDs, fmt } from '../ui.js';

export function render(el, ctx) {
  const out = h('div');
  const picker = datasetPicker(ctx, ({ name, range }) => {
    const ds = sliceDs(ctx.store.dataset(name), range);
    const n = Math.min(ds.rows, 100);
    const rows = Array.from({ length: n }, (_, i) => [i, ...ds.columns.map(c => fmt(ds.data[c.name][i]))]);
    out.replaceChildren(panel(`${name} — 앞 ${n}행 (전체 ${ctx.store.dataset(name).rows}행, dtype 표시)`,
      table(['index', ...ds.columns.map(c => `${c.name} (${c.dtype})`)], rows)));
  });
  el.append(h('h2', { class: 'page-t' }, '데이터 분석 · 데이터샘플보기'),
    panel('설정', picker, picker.fire ? h('button', { class: 'btn primary mt', onclick: () => picker.fire() }, '보기') : null), out);
}
