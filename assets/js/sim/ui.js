// 작은 DOM 헬퍼 + AIDU 스타일 공용 위젯
export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'html') el.innerHTML = v;
    else if (v === true) el.setAttribute(k, '');
    else el.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return el;
}

export function select(options, value, onchange, attrs = {}) {
  const el = h('select', { class: 'inp', ...attrs, onchange: e => onchange && onchange(e.target.value) },
    options.map(o => {
      const [v, label, dis] = Array.isArray(o) ? o : [o, o];
      return h('option', { value: v, selected: String(v) === String(value), disabled: dis }, label);
    }));
  return el;
}

export function field(label, control, hint) {
  return h('label', { class: 'field' }, h('span', { class: 'field-l' }, label), control, hint ? h('small', { class: 'hint' }, hint) : null);
}

export function fmt(v, d = 6) {
  if (v === null || v === undefined || (typeof v === 'number' && Number.isNaN(v))) return 'NaN';
  if (typeof v !== 'number') return String(v);
  if (Number.isInteger(v)) return String(v);
  return String(Number(v.toFixed(d)));
}

let toastTimer;
export function toast(msg, kind = 'info') {
  let el = document.getElementById('toast');
  if (!el) { el = h('div', { id: 'toast' }); document.body.append(el); }
  el.className = 'toast show ' + kind; el.textContent = msg;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 3200);
}

export function modal(title, body, buttons) {
  const back = h('div', { class: 'modal-back' });
  const close = () => back.remove();
  const box = h('div', { class: 'modal' }, h('div', { class: 'modal-t' }, title), h('div', { class: 'modal-b' }, body),
    h('div', { class: 'modal-f' }, buttons.map(([label, fn, cls]) => h('button', { class: 'btn ' + (cls || ''), onclick: () => { if (fn && fn() === false) return; close(); } }, label))));
  back.append(box); document.body.append(back);
  return close;
}

export function errorModal(msg = '학습 중 오류가 발생했습니다. 설정을 확인한 후 다시 시도해 주세요.') {
  modal('오류', h('p', {}, msg), [['확인', null, 'primary']]);
}

export function spinner(text = '처리 중입니다...') {
  const back = h('div', { class: 'modal-back' }, h('div', { class: 'spin-box' }, h('div', { class: 'spin' }), h('div', {}, text)));
  document.body.append(back);
  return () => back.remove();
}

export const wait = ms => new Promise(r => setTimeout(r, ms));

export function table(headers, rows, attrs = {}) {
  return h('div', { class: 'tbl-wrap' }, h('table', { class: 'tbl', ...attrs },
    h('thead', {}, h('tr', {}, headers.map(x => h('th', {}, x)))),
    h('tbody', {}, rows.map(r => (r instanceof Node ? r : h('tr', {}, r.map(c => h('td', {}, c instanceof Node ? c : fmt(c)))))))));
}

export function panel(title, ...kids) {
  return h('section', { class: 'panel' }, title ? h('h3', { class: 'panel-t' }, title) : null, ...kids);
}

// 데이터셋 선택 + 범위 컨트롤 (AIDU 기본 범위 1000행)
export function datasetPicker(ctx, onChange, { withRange = true, value } = {}) {
  const names = ctx.store.imported();
  const wrap = h('div', { class: 'row gap wrap' });
  if (!names.length) {
    wrap.append(h('div', { class: 'empty' }, '가져온 데이터가 없습니다. 먼저 [데이터 가져오기]에서 데이터를 불러오세요.'));
    return wrap;
  }
  let cur = value && names.includes(value) ? value : (ctx.state.dataset && names.includes(ctx.state.dataset) ? ctx.state.dataset : names[0]);
  let range = 1000;
  const rangeInp = h('input', { class: 'inp num', type: 'number', min: 1, step: 1, value: range });
  const rows = () => ctx.store.dataset(cur).rows;
  const info = h('small', { class: 'hint' });
  const upd = () => { info.textContent = `전체 ${rows()}행 중 앞에서부터`; };
  const fire = () => onChange({ name: cur, range: Math.max(1, Math.floor(Number(rangeInp.value) || 1000)) });
  wrap.append(field('데이터셋', select(names, cur, v => { cur = v; ctx.state.dataset = v; upd(); })));
  if (withRange) { wrap.append(field('데이터 범위(행)', rangeInp, null)); upd(); wrap.append(info); }
  wrap.fire = fire;
  wrap.current = () => cur;
  return wrap;
}

export function sliceDs(ds, n) {
  if (n >= ds.rows) return ds;
  const data = {};
  for (const c of ds.columns) data[c.name] = ds.data[c.name].slice(0, n);
  return { ...ds, data, rows: n };
}

export function plot(el, traces, layout = {}) {
  const P = window.Plotly;
  if (!P) { el.textContent = '차트 라이브러리를 불러오지 못했습니다. 인터넷 연결을 확인하세요.'; return; }
  P.newPlot(el, traces, { margin: { l: 50, r: 20, t: 30, b: 50 }, font: { size: 11 }, ...layout }, { responsive: true, displaylogo: false });
}
