import { h, panel, field, select, table, toast, fmt, errorModal } from '../ui.js';
import { applyOp, produced } from '../../core/ops.js';
import { isNull } from '../../core/stats.js';

const NUM_METHODS = [
  ['impute', '결측치 처리 (imputer)'], ['scale', '스케일링 (scaler)'], ['quantile', 'quantile_transformer'],
  ['filter', '필터 (filter)'], ['numeric_transformer', 'numeric_transformer (시험 범위 외)', true], ['kbins', 'kbins_discretizer (시험 범위 외)', true],
];
const CAT_METHODS = [['impute', '결측치 처리 (imputer)'], ['encode', '인코딩 (encoder)'], ['filter', '필터 (filter)'], ['regex', 'Regex 추출 (시험 범위 외)', true]];

export function render(el, ctx) {
  const names = ctx.store.imported();
  el.append(h('h2', { class: 'page-t' }, '데이터 가공'));
  if (!names.length) { el.append(panel(null, h('div', { class: 'empty' }, '가져온 데이터가 없습니다. 먼저 [데이터 가져오기]에서 데이터를 불러오세요.'))); return; }
  const P = ctx.state.proc && names.includes(ctx.state.proc.base) ? ctx.state.proc : (ctx.state.proc = { base: ctx.state.dataset && names.includes(ctx.state.dataset) ? ctx.state.dataset : names[0], ops: [] });
  let col = null, method = null, param = {}, preview = null;
  const top = h('div'), left = h('div'), right = h('div');

  const baseDs = () => ctx.store.dataset(P.base);
  const work = () => ctx.store.build([...baseDs().ops, ...P.ops], P.base);

  function opFromForm() {
    if (!col || !method) return null;
    const op = { type: method, col };
    if (method === 'impute') { op.strategy = param.strategy || 'mean'; if (op.strategy === 'constant') op.fill = param.fill; }
    if (method === 'scale') op.method = param.scale || 'minmax';
    if (method === 'quantile') op.n_quantiles = Number(param.nq || 10);
    if (method === 'encode') op.method = param.enc || 'ordinal';
    if (method === 'filter') op.method = param.filter || 'missing';
    return op;
  }

  function drawTop() {
    top.replaceChildren(h('div', { class: 'row gap wrap' },
      field('데이터셋', select(names, P.base, v => { P.base = v; P.ops = []; col = null; method = null; draw(); })),
      h('div', { class: 'grow' }),
      h('button', { class: 'btn primary', onclick: saveData }, '가공데이터 저장')));
  }
  function drawLeft() {
    const ds = work();
    left.replaceChildren(panel(`컬럼 목록 — ${ds.rows}행 × ${ds.columns.length}열`, table(['컬럼', '타입', '결측'], ds.columns.map(c => {
      const miss = ds.data[c.name].filter(isNull).length;
      return h('tr', { class: 'pick' + (col === c.name ? ' sel' : ''), onclick: () => { col = c.name; method = null; param = {}; preview = null; drawRight(); drawLeft(); } },
        h('td', {}, c.name), h('td', {}, c.dtype === 'object' ? 'Categorical' : `Numeric (${c.dtype})`), h('td', { class: miss ? 'warn' : '' }, miss));
    }))));
  }
  function drawRight() {
    const ds = work();
    const kids = [];
    if (!col) kids.push(h('div', { class: 'empty' }, '왼쪽에서 가공할 컬럼을 선택하세요.'));
    else {
      const c = ds.columns.find(x => x.name === col);
      const isNum = c.dtype !== 'object';
      kids.push(h('p', {}, h('b', {}, col), ` · ${isNum ? 'Numeric' : 'Categorical'}`));
      kids.push(field('가공 방법', select([['', '(선택)'], ...(isNum ? NUM_METHODS : CAT_METHODS)], method || '', v => { method = v || null; param = {}; preview = null; drawRight(); })));
      if (method === 'impute') {
        const strat = isNum ? ['mean', 'median', 'most_frequent', 'constant'] : ['most_frequent', 'constant'];
        if (!param.strategy) param.strategy = strat[0];
        kids.push(field('strategy', select(strat, param.strategy, v => { param.strategy = v; drawRight(); })));
        if (param.strategy === 'constant') kids.push(field('fill_value', h('input', { class: 'inp', value: param.fill ?? '', oninput: e => { param.fill = isNum ? Number(e.target.value) : e.target.value; } })));
      }
      if (method === 'scale') kids.push(field('scaler', select([['minmax', 'MinMaxScaler'], ['standard', 'StandardScaler']], param.scale || 'minmax', v => { param.scale = v; })));
      if (method === 'quantile') kids.push(field('output_distribution', select(['uniform'], 'uniform')), field('n_quantiles', h('input', { class: 'inp num', type: 'number', min: 2, value: param.nq || 10, oninput: e => { param.nq = e.target.value; } })));
      if (method === 'encode') kids.push(field('encoder', select([['ordinal', 'ordinal_encoder'], ['onehot', 'onehot_encoder']], param.enc || 'ordinal', v => { param.enc = v; })));
      if (method === 'filter') kids.push(field('filter', select(isNum ? [['missing', 'missing_filter'], ['iqr', 'iqr_filter'], ['percentile', 'percentile_filter (시험 범위 외)', true]] : [['missing', 'missing_filter']], param.filter || 'missing', v => { param.filter = v; })));
      if (method) kids.push(h('div', { class: 'row gap mt' }, h('button', { class: 'btn', onclick: doPreview }, '보기'), h('button', { class: 'btn primary', onclick: doApply }, '적용')));
      if (preview) kids.push(preview);
    }
    kids.push(panel('적용된 가공 내역 (저장 전)', P.ops.length
      ? h('div', {}, h('ol', { class: 'ops' }, P.ops.map(o => h('li', {}, describe(o)))), h('button', { class: 'btn sm', onclick: () => { P.ops.pop(); preview = null; draw(); } }, '마지막 가공 취소'))
      : h('div', { class: 'muted' }, '아직 적용한 가공이 없습니다.')));
    right.replaceChildren(panel('가공 설정', ...kids));
  }
  function describe(o) {
    const p = o.strategy || o.method || `n_quantiles=${o.n_quantiles}`;
    const out = produced(o);
    return `${o.col} · ${o.type} (${p})` + (out ? ` → ${out.join(', ').replace('_*', '_<값>')}` : ' → 행 제거');
  }
  function doPreview() {
    const op = opFromForm(); if (!op) return;
    if (op.strategy === 'constant' && (op.fill === undefined || op.fill === '' || Number.isNaN(op.fill))) return errorModal('fill_value를 입력하세요.');
    const ds = work();
    let out;
    try { out = applyOp(ds, op); } catch { return errorModal('가공 중 오류가 발생했습니다.'); }
    const outCols = produced(op);
    if (outCols) {
      const added = out.columns.map(c => c.name).filter(n => n === outCols[0] || (outCols[0].endsWith('_*') && n.startsWith(op.col + '_') && !ds.columns.some(c => c.name === n)));
      toast(`적용 시 ${added.join(', ')} 컬럼이 추가됩니다.`);
      const n = Math.min(10, out.rows);
      preview = panel('미리보기 (앞 10행)', table([op.col, ...added], Array.from({ length: n }, (_, i) => [fmt(out.data[op.col][i]), ...added.map(a => fmt(out.data[a][i]))])));
    } else {
      toast(`적용 시 ${ds.rows - out.rows}개 행이 제거됩니다.`);
      preview = panel('미리보기', h('p', {}, `가공 전 ${ds.rows}행 → 가공 후 ${out.rows}행`));
    }
    drawRight();
  }
  function doApply() {
    const op = opFromForm(); if (!op) return;
    if (op.strategy === 'constant' && (op.fill === undefined || op.fill === '' || Number.isNaN(op.fill))) return errorModal('fill_value를 입력하세요.');
    const tok = JSON.stringify(op);
    P.ops = P.ops.filter(o => !(o.type === op.type && o.col === op.col && op.type !== 'filter')); // 같은 컬럼·같은 가공 재적용은 덮어쓰기
    if (!P.ops.some(o => JSON.stringify(o) === tok)) P.ops.push(op);
    preview = null;
    toast('가공이 적용되었습니다. 반영하려면 [가공데이터 저장]을 누르세요.');
    draw();
  }
  function saveData() {
    if (!P.ops.length) return errorModal('저장할 가공 내역이 없습니다.');
    const all = [...baseDs().ops, ...P.ops];
    const name = ctx.store.saveProcessed(P.base, all);
    toast(`${name} 파일로 저장되었습니다.`, 'ok');
    P.base = name; P.ops = []; ctx.state.dataset = name;
    render2();
  }
  function draw() { drawTop(); drawLeft(); drawRight(); }
  function render2() { el.replaceChildren(); render(el, ctx); }
  el.append(panel(null, top), h('div', { class: 'split' }, left, right));
  draw();
}
