import { h, panel, field, select, table, toast, modal, errorModal, spinner, wait, plot } from '../ui.js';
import { mlKey } from '../../core/keys.js';
import { mlDefaults, buildMlCfg, sortRows, hasMissing, CLS_METRICS, REG_METRICS } from './mlcfg.js';

export function render(el, ctx) {
  const names = ctx.store.imported();
  el.append(h('h2', { class: 'page-t' }, 'AI 모델 학습 · 머신러닝'));
  if (!names.length) { el.append(panel(null, h('div', { class: 'empty' }, '가져온 데이터가 없습니다. 먼저 [데이터 가져오기]에서 데이터를 불러오세요.'))); return; }
  const f = { name: ctx.state.dataset && names.includes(ctx.state.dataset) ? ctx.state.dataset : names[names.length - 1], out: '', inputs: [], ratioPct: 70, folds: 10, outlier: '포함', imbalance: '없음' };
  let result = null, selRow = null, lastCfg = null;
  const form = h('div'), out = h('div');
  const ds = () => ctx.store.dataset(f.name);

  function setOut(col) {
    f.out = col; f.inputs = f.inputs.filter(c => c !== col);
    const d = mlDefaults(ds().columns.find(c => c.name === col).dtype);
    Object.assign(f, d);
  }
  function drawForm() {
    const D = ds();
    const cols = D.columns.map(c => c.name);
    const kids = [h('div', { class: 'row gap wrap' },
      field('데이터셋', select(names, f.name, v => { f.name = v; f.out = ''; f.inputs = []; drawForm(); })),
      field('출력 컬럼 (Target)', select([['', '(선택)'], ...cols], f.out, v => { if (v) setOut(v); else f.out = ''; drawForm(); })),
      f.out ? field('데이터 타입', select(['Numeric', 'Categorical'], f.dtype, v => { f.dtype = v; Object.assign(f, { cv: v === 'Numeric' ? 'kfold' : 'stratifiedkfold', sort: v === 'Numeric' ? 'R2' : 'Accuracy' }); drawForm(); }),
        f.dtype === 'Numeric' ? '→ 회귀(Regression) 모델로 학습' : '→ 분류(Classification) 모델로 학습') : null)];
    if (f.out) {
      const inCols = D.columns.filter(c => c.name !== f.out);
      kids.push(field('입력 컬럼', h('div', {},
        h('div', { class: 'row gap' }, h('button', { class: 'btn sm', onclick: () => { f.inputs = inCols.map(c => c.name); drawForm(); } }, '전체 선택'),
          h('button', { class: 'btn sm', onclick: () => { f.inputs = []; drawForm(); } }, '전체 해제')),
        h('div', { class: 'checks' }, inCols.map(c => h('label', {}, h('input', { type: 'checkbox', checked: f.inputs.includes(c.name), onchange: e => { f.inputs = e.target.checked ? [...f.inputs, c.name] : f.inputs.filter(x => x !== c.name); } }), c.name, h('small', { class: 'muted' }, c.dtype === 'object' ? ' (cat)' : '')))))));
      const ratioOut = h('b', {}, `${f.ratioPct}%`);
      kids.push(h('div', { class: 'row gap wrap' },
        field('이상치', select(['포함', '제외'], f.outlier, v => { f.outlier = v; })),
        field('학습 데이터 비율', h('div', { class: 'row gap' }, h('input', { type: 'range', min: 10, max: 95, step: 5, value: f.ratioPct, oninput: e => { f.ratioPct = Number(e.target.value); ratioOut.textContent = `${f.ratioPct}%`; } }), ratioOut)),
        field('교차검증', select(f.dtype === 'Categorical' ? ['stratifiedkfold', 'kfold', 'timeseries'] : ['kfold', 'timeseries'], f.cv, v => { f.cv = v; })),
        field('fold 수', select([2, 3, 4, 5, 6, 7, 8, 9, 10], f.folds, v => { f.folds = Number(v); })),
        field('불균형 처리', select(['없음', 'RandomUnderSampler', 'RandomOverSampler', 'SMOTE'], f.imbalance, v => { f.imbalance = v; }, { disabled: f.dtype !== 'Categorical' })),
        field('정렬 기준', select(f.dtype === 'Categorical' ? CLS_METRICS : REG_METRICS, f.sort, v => { f.sort = v; if (result) drawResult(); })),
        field('cross_validation', select(['true'], 'true'))));
      kids.push(h('p', { class: 'muted' }, '학습 모델: ', f.dtype === 'Categorical' ? 'Logistic Regression, K Neighbors, Decision Tree, Random Forest, LightGBM' : 'Linear Regression, K Neighbors, Decision Tree, Random Forest, LightGBM'));
      kids.push(h('button', { class: 'btn primary', onclick: train }, '학습 시작'));
    }
    form.replaceChildren(panel('학습 설정', ...kids));
  }
  async function train() {
    if (!f.inputs.length) return errorModal('입력 컬럼을 1개 이상 선택하세요.');
    const done = spinner('모델을 학습하고 있습니다...');
    await wait(1800 + Math.random() * 1200);
    done();
    const D = ds();
    const cfg = buildMlCfg(D, f);
    const r = !hasMissing(D, [...f.inputs, f.out]) && ctx.ml[mlKey(cfg)];
    if (!r) { result = null; out.replaceChildren(); return errorModal(); }
    result = r; lastCfg = { ...cfg, dataset: f.name }; selRow = null;
    drawResult();
  }
  function drawResult() {
    const metrics = result.type === 'classification' ? CLS_METRICS : REG_METRICS;
    const rows = sortRows(result.rows, f.sort);
    const body = rows.map(r => h('tr', { class: 'pick' + (selRow === r.index ? ' sel' : ''), onclick: () => { selRow = r.index; drawResult(); } },
      h('td', {}, r.index), h('td', {}, r.model), ...metrics.map(m => h('td', {}, r.metrics[m].toFixed(4))), h('td', {}, r.tt.toFixed(2))));
    const chart = h('div', { class: 'chart' });
    out.replaceChildren(panel('학습 결과',
      table(['Index', 'Model', ...metrics, 'TT (Sec)'], body),
      h('div', { class: 'row gap mt' },
        h('button', { class: 'btn', onclick: () => plot(chart, [{ type: 'bar', x: rows.map(r => r.model), y: rows.map(r => r.metrics[f.sort]), marker: { color: '#3d6ee8' } }], { height: 360, title: { text: `Model Comparison (${f.sort})` } }) }, '차트 보기'),
        h('button', { class: 'btn primary', onclick: saveModel }, '모델 저장')),
      h('small', { class: 'hint' }, '표에서 모델 행을 클릭해 선택한 뒤 [모델 저장]을 누르세요. (선택하지 않으면 1위 모델 저장)'),
      chart));
  }
  function saveModel() {
    const rows = sortRows(result.rows, f.sort);
    const row = rows.find(r => r.index === selRow) || rows[0];
    const inp = h('input', { class: 'inp', value: `${lastCfg.out}_${row.index}` });
    modal('모델 저장', h('div', {}, h('p', {}, `저장할 모델: ${row.model}`), field('모델 이름', inp)), [
      ['취소'], ['저장', () => {
        const name = inp.value.trim(); if (!name) return false;
        ctx.store.saveModel({ kind: 'ml', name, type: result.type, cfg: lastCfg, row, sort: f.sort });
        toast(`모델 '${name}'이(가) 저장되었습니다.`, 'ok');
      }, 'primary']]);
  }
  drawForm();
  el.append(form, out);
}
