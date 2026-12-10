import { h, pageHeader, settingsCard, resultCard, label, colList, slider, btn, dropdown, emptyState, chartCard, toast, errorModal, spinner, wait, help, COLORS } from '../ui.js';
import { mlKey } from '../../core/keys.js';
import { mlDefaults, buildMlCfg, sortRows, hasMissing, CLS_METRICS, REG_METRICS } from './mlcfg.js';
import { names, curName, dataDropdown, noDataText, ioLists, inputsOf, unsavedGuard, saveModelDialog } from './common.js';

export const ML_MODELS = {
  Categorical: [['lr', 'Logistic Regression'], ['knn', 'K Nearest Neighbor'], ['dt', 'Decision Tree'], ['rf', 'Random Forest'], ['lightgbm', 'Light Gradient Boosting Machine']],
  Numeric: [['lr', 'Linear Regression'], ['knn', 'K Neighbors Regressor'], ['dt', 'Decision Tree Regressor'], ['rf', 'Random Forest Regressor'], ['lightgbm', 'Light Gradient Boosting Machine']],
};
export function comparisonChart(title, rows, metrics, height = 600) {
  const cc = chartCard(title, { height });
  // AIDU 범례는 긴 모델 이름을 앞 7글자 + '...'로 줄여 보여준다 (마우스를 올리면 전체 이름)
  const short = n => (n.length > 10 ? n.slice(0, 7) + '...' : n);
  cc.draw(rows.map((r, i) => ({ type: 'bar', name: short(r.model), x: metrics, y: metrics.map(m => r.metrics[m]), marker: { color: COLORS[i % COLORS.length] },
    hovertemplate: `${r.model}<br>%{x}: %{y:.4f}<extra></extra>` })),
    { barmode: 'group', xaxis: { title: { text: 'Metrics' } }, yaxis: { title: { text: 'Score' } }, legend: { title: { text: 'Model' } }, margin: { l: 55, r: 20, t: 20, b: 50 } });
  return cc.el;
}

export function render(el, ctx) {
  const list = names(ctx);
  const st = { name: curName(ctx, list), out: null, excl: [], hi: null, dtype: null, outlier: '포함', outlierPct: 0.01, ratio: 0.7, cv: 'stratifiedkfold', folds: 10, imbalance: '없음', models: [], sort: 'Accuracy', cvOn: 'true' };
  let result = null, shown = null, view = 'table', saved = true, lastCfg = null;
  const rc = resultCard('머신러닝 학습 결과');
  const c1 = h('div'), c2 = h('div'), c3 = h('div');
  const ds = () => ctx.store.dataset(st.name);
  ctx.state.leaveGuard = () => (saved ? true : unsavedGuard());

  const setOut = col => { const d = mlDefaults(ds().columns.find(c => c.name === col).dtype); st.dtype = d.dtype; st.cv = d.cv; st.sort = d.sort; st.models = []; if (d.dtype === 'Numeric') st.imbalance = '없음'; };
  function draw() {
    const D = st.name ? ds() : null;
    const dt = st.dtype || 'Categorical';
    c1.replaceChildren(label('작업 데이터 선택'), dataDropdown(ctx, st.name, v => { st.name = v; st.out = null; st.excl = []; st.hi = null; st.dtype = null; draw(); }),
      ...(D ? ioLists(D, st, draw, setOut) : []));
    c2.replaceChildren(
      label('데이터 유형 선택'), dropdown(['Numeric', 'Categorical'], st.dtype, v => { st.dtype = v; st.cv = v === 'Numeric' ? 'kfold' : 'stratifiedkfold'; st.sort = v === 'Numeric' ? 'R2' : 'Accuracy'; st.models = []; if (v === 'Numeric') st.imbalance = '없음'; draw(); }, { placeholder: '데이터 유형을 선택하세요', disabled: !st.out }),
      h('div', { class: 'hr' }), label('이상치 제외 여부', help('여러 입력 열의 패턴을 함께 분석하여 이상치로 판단된 행을 학습 데이터에서 제외합니다.\n데이터 가공의 IQR Filter와 달리, 특정 열 기준으로 값을 제거하지 않습니다.')), dropdown(['포함', '제외'], st.outlier, v => { st.outlier = v; draw(); }),
      st.outlier === '제외' ? [label('이상치 제외 범위'), slider({ min: 0.01, max: 0.5, step: 0.01, decimals: 2, value: st.outlierPct, minLabel: '1%', maxLabel: '50%', onChange: v => { st.outlierPct = v; } })] : null,
      h('div', { class: 'hr' }), label('학습 데이터 비율'), slider({ min: 0.1, max: 0.95, step: 0.05, decimals: 2, value: st.ratio, minLabel: '10%', maxLabel: '95%', onChange: v => { st.ratio = v; } }),
      h('div', { class: 'hr' }), label('교차 검증 유형'), dropdown(dt === 'Categorical' ? ['stratifiedkfold', 'kfold'] : ['kfold'], st.cv, v => { st.cv = v; }),
      h('div', { class: 'hr' }), label('교차 검증 fold 수'), slider({ min: 2, max: 10, value: st.folds, onChange: v => { st.folds = v; } }),
      h('div', { class: 'hr' }), label('타겟 데이터 불균형 처리'), dropdown(['없음', 'RandomUnderSampler', 'RandomOverSampler', 'SMOTE'], st.imbalance, v => { st.imbalance = v; }, { disabled: dt !== 'Categorical' }));
    const models = ML_MODELS[dt];
    const k3 = [label('모델 유형'), h('div', { class: 'ro-box' }, dt === 'Categorical' ? 'Classification' : 'Regression'),
      h('div', { class: 'hr' }), label('ML 모델 선택'),
      colList({ items: models.map(([id, l]) => ({ name: id, label: l })), mode: 'pick', selected: st.models, onChange: v => { st.models = models.map(m => m[0]).filter(id => v.includes(id)); draw(); }, footRight: '최대 5' })];
    if (st.models.length) {
      k3.push(h('div', { class: 'hr' }), label('모델 Parameter 설정'), h('div', { class: 'sub-l sm' }, 'sort'),
        dropdown(dt === 'Categorical' ? CLS_METRICS : REG_METRICS, st.sort, v => { st.sort = v; if (shown) drawResult(); }),
        h('div', { class: 'sub-l sm' }, 'cross_validation'), dropdown(['true', 'false'], st.cvOn, v => { st.cvOn = v; }));
    }
    k3.push(h('div', { class: 'go' }, btn('학습 시작', train, { disabled: !(D && st.out && st.dtype && st.models.length) })));
    c3.replaceChildren(...k3);
  }
  async function train() {
    const D = ds();
    const inputs = inputsOf(D, st);
    const done = spinner('머신러닝 모델을 학습하고 있습니다...');
    await wait(1800 + Math.random() * 1000);
    done();
    const f = { out: st.out, inputs, dtype: st.dtype, ratioPct: Math.round(st.ratio * 100), cv: st.cv, folds: st.folds, outlier: st.outlier, outlierPct: st.outlierPct, imbalance: st.imbalance };
    const cfg = buildMlCfg(D, f);
    const r = inputs.length && st.cvOn === 'true' && !hasMissing(D, [...inputs, st.out]) && ctx.ml[mlKey(cfg)];
    if (!r) { result = null; shown = null; rc.actions(); rc.body.replaceChildren(emptyState('학습 시작 버튼을 클릭하여 머신러닝 학습을 시작하세요')); return errorModal(); }
    result = r; saved = false; view = 'table';
    shown = { rows: r.rows.filter(x => st.models.includes(x.index)), type: r.type };
    lastCfg = { ...cfg, dataset: st.name };
    toast('ML 모델 학습이 완료되었습니다', 'ok');
    drawResult();
  }
  function drawResult() {
    const metrics = shown.type === 'classification' ? CLS_METRICS : REG_METRICS;
    const rows = sortRows(shown.rows, st.sort);
    rc.actions(btn(view === 'table' ? '차트 보기' : '결과 보기', () => { view = view === 'table' ? 'chart' : 'table'; drawResult(); }, { size: 'sm' }), btn('모델 저장', saveModel, { size: 'sm' }));
    if (view === 'chart') { rc.body.replaceChildren(comparisonChart('Model Comparison', rows, metrics)); return; }
    rc.body.replaceChildren(h('div', { class: 'grid-tbl' }, h('table', { class: 'atbl big res' },
      h('thead', {}, h('tr', {}, ['Index', 'Model', ...metrics, 'TT (Sec)'].map(x => h('th', {}, x)))),
      h('tbody', {}, rows.map(r => h('tr', {}, h('td', {}, r.index), h('td', {}, r.model), metrics.map(m => h('td', {}, r.metrics[m].toFixed(4))), h('td', {}, r.tt.toFixed(2))))))));
  }
  function saveModel() {
    const base = lastCfg.dataset.replace(/\.csv$/i, '');
    const n = ctx.store.models().filter(m => m.name.startsWith(`${base}_ml_`)).length + 1;
    saveModelDialog(ctx, `${base}_ml_${n}`, name => {
      ctx.store.saveModel({ kind: 'ml', name, type: shown.type, cfg: lastCfg, rows: sortRows(shown.rows, st.sort), sort: st.sort });
      saved = true; toast('모델이 저장되었습니다', 'ok');
    });
  }
  rc.body.append(emptyState(list.length ? '학습 시작 버튼을 클릭하여 머신러닝 학습을 시작하세요' : noDataText()));
  draw();
  el.append(h('div', { class: 'pg' }, pageHeader('cpu', '머신러닝 학습', '머신러닝 모델을 구성하고 선택한 데이터로 학습을 수행합니다'),
    h('div', { class: 'pg-body' }, settingsCard('학습 설정', [c1, c2, c3], { width: 566 }), rc.el)));
}
