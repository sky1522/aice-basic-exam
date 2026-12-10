import { h, panel, field, select, toast, modal, errorModal, spinner, wait, plot } from '../ui.js';
import { dlKey } from '../../core/keys.js';
import { relevantSig } from '../../core/ops.js';
import { hasMissing } from './mlcfg.js';

const ACTS = ['softmax', 'sigmoid', 'linear', 'relu', 'tanh'];

export function render(el, ctx) {
  const names = ctx.store.imported();
  el.append(h('h2', { class: 'page-t' }, 'AI 모델 학습 · 딥러닝'));
  if (!names.length) { el.append(panel(null, h('div', { class: 'empty' }, '가져온 데이터가 없습니다. 먼저 [데이터 가져오기]에서 데이터를 불러오세요.'))); return; }
  const f = {
    name: ctx.state.dataset && names.includes(ctx.state.dataset) ? ctx.state.dataset : names[names.length - 1],
    out: '', outType: 'Numerical', outCfg: { activation: 'linear', fcLayers: 0, fcSize: 256, dropout: 0 },
    inputs: [], encoders: {}, epochs: 10, batch: 128, earlyStop: 5, optimizer: 'adam', lr: 0.001,
  };
  let result = null, saved = true, lastCfg = null;
  const form = h('div'), out = h('div');
  const ds = () => ctx.store.dataset(f.name);
  ctx.state.leaveGuard = () => saved || confirm('학습된 모델이 저장되지 않았습니다. 이 페이지를 떠나면 학습 결과가 사라집니다. 이동할까요?');

  const num = (key, obj, attrs) => h('input', { class: 'inp num', type: 'number', value: obj[key], ...attrs, oninput: e => { obj[key] = Number(e.target.value); } });

  function drawForm() {
    const D = ds();
    const cols = D.columns.map(c => c.name);
    const kids = [h('div', { class: 'row gap wrap' },
      field('데이터셋', select(names, f.name, v => { f.name = v; f.out = ''; f.inputs = []; f.encoders = {}; drawForm(); })))];
    kids.push(h('h4', {}, '출력 컬럼'));
    kids.push(h('div', { class: 'row gap wrap' },
      field('컬럼', select([['', '(선택)'], ...cols], f.out, v => {
        f.out = v; f.inputs = f.inputs.filter(c => c !== v);
        if (v) { const cat = D.columns.find(c => c.name === v).dtype === 'object'; f.outType = cat ? 'Category' : 'Numerical'; f.outCfg.activation = cat ? 'softmax' : 'linear'; }
        drawForm();
      })),
      field('타입', select(['Numerical', 'Category'], f.outType, v => { f.outType = v; f.outCfg.activation = v === 'Category' ? 'softmax' : 'linear'; drawForm(); }),
        f.outType === 'Category' ? '→ 분류(classifier)' : '→ 회귀(regressor)'),
      field('Activation', select(ACTS, f.outCfg.activation, v => { f.outCfg.activation = v; })),
      field('FC Layers', num('fcLayers', f.outCfg, { min: 0, max: 10 })),
      field('FC Size', num('fcSize', f.outCfg, { min: 1 })),
      field('Dropout', num('dropout', f.outCfg, { min: 0, max: 0.9, step: 0.05 }))));
    if (f.out) {
      kids.push(h('h4', {}, '입력 컬럼'));
      const rows = D.columns.filter(c => c.name !== f.out).map(c => {
        const cat = c.dtype === 'object';
        if (!f.encoders[c.name]) f.encoders[c.name] = cat ? 'sparse' : 'passthrough';
        return h('tr', {},
          h('td', {}, h('input', { type: 'checkbox', checked: f.inputs.includes(c.name), onchange: e => { f.inputs = e.target.checked ? [...f.inputs, c.name] : f.inputs.filter(x => x !== c.name); } })),
          h('td', {}, c.name), h('td', {}, cat ? 'Category' : 'Numerical'),
          h('td', {}, select(cat ? ['sparse', 'dense'] : ['passthrough', 'dense'], f.encoders[c.name], v => { f.encoders[c.name] = v; })),
          h('td', {}, cat ? '50' : '-'));
      });
      kids.push(h('div', { class: 'row gap' }, h('button', { class: 'btn sm', onclick: () => { f.inputs = D.columns.filter(c => c.name !== f.out).map(c => c.name); drawForm(); } }, '전체 선택'),
        h('button', { class: 'btn sm', onclick: () => { f.inputs = []; drawForm(); } }, '전체 해제')));
      kids.push(h('div', { class: 'tbl-wrap' }, h('table', { class: 'tbl' }, h('thead', {}, h('tr', {}, ['선택', '컬럼', '타입', 'Encoder', 'Embedding size'].map(x => h('th', {}, x)))), h('tbody', {}, rows))));
      kids.push(h('h4', {}, '학습 파라미터'));
      kids.push(h('div', { class: 'row gap wrap' },
        field('Epochs', num('epochs', f, { min: 1 })), field('Batch Size', num('batch', f, { min: 1 })), field('Early Stop', num('earlyStop', f, { min: 1 })),
        field('Optimizer', select(['adam', 'sgd', 'rmsprop', 'adagrad'], f.optimizer, v => { f.optimizer = v; })),
        field('Learning Rate', num('lr', f, { step: 0.0001, min: 0 })), field('Fold', select([1], 1))));
      kids.push(h('button', { class: 'btn primary', onclick: train }, '학습 시작'));
    }
    form.replaceChildren(panel('딥러닝 설정', ...kids));
  }
  async function train() {
    if (!f.inputs.length) return errorModal('입력 컬럼을 1개 이상 선택하세요.');
    const done = spinner('딥러닝 모델을 학습하고 있습니다...');
    await wait(2500 + Math.random() * 1500);
    done();
    const D = ds();
    const cfg = { sig: relevantSig(D.ops || [], [...f.inputs, f.out]), out: f.out, outType: f.outType, inputs: f.inputs, outCfg: { ...f.outCfg },
      encoders: { ...f.encoders }, epochs: f.epochs, batch: f.batch, earlyStop: f.earlyStop, optimizer: f.optimizer, lr: f.lr };
    const r = !hasMissing(D, [...f.inputs, f.out]) && ctx.dl[dlKey(cfg)];
    if (!r) { result = null; out.replaceChildren(); return errorModal(); }
    result = r; saved = false; lastCfg = { ...cfg, dataset: f.name };
    drawResult();
  }
  function drawResult() {
    const chart = h('div', { class: 'chart' });
    const tabs = [['Learning Curve', () => curve('loss')], ...(result.type === 'classification'
      ? [['Confusion Matrix', confusion], ['Accuracy Curve', () => curve('accuracy')]]
      : [['R2 Curve', () => curve('r2')]]), ['Combined Learning Curve', combined]];
    const bar = h('div', { class: 'row gap' }, tabs.map(([t, fn]) => h('button', { class: 'btn sm', onclick: () => fn() }, t)));
    function curve(k) {
      const c = result.curves[k];
      plot(chart, ['train', 'validation', 'test'].map(p => ({ type: 'scatter', mode: 'lines+markers', name: p, y: c[p], x: c[p].map((_, i) => i + 1) })),
        { height: 360, title: { text: `${f.out} · ${k}` }, xaxis: { title: 'epoch' }, yaxis: { title: k } });
    }
    function combined() {
      const c = result.curves.loss;
      plot(chart, [{ type: 'scatter', mode: 'lines', name: 'combined train loss', y: c.train }, { type: 'scatter', mode: 'lines', name: 'combined validation loss', y: c.validation }],
        { height: 360, title: { text: 'combined · loss' }, xaxis: { title: 'epoch' } });
    }
    function confusion() {
      plot(chart, [{ type: 'heatmap', z: result.confusion, x: result.labels, y: result.labels, colorscale: 'Blues', texttemplate: '%{z}', showscale: true }],
        { height: 380, title: { text: 'Confusion Matrix' }, xaxis: { title: 'Predicted' }, yaxis: { title: 'Actual', autorange: 'reversed' } });
    }
    out.replaceChildren(panel('학습 결과', h('pre', { class: 'dl-text' }, result.text),
      h('p', { class: 'muted' }, `학습 epoch 수: ${result.epochs_run}`),
      bar, chart, h('div', { class: 'row gap mt' }, h('button', { class: 'btn primary', onclick: saveModel }, '모델 저장'))));
    curve('loss');
  }
  function saveModel() {
    const inp = h('input', { class: 'inp', value: `${lastCfg.out}_dl` });
    modal('모델 저장', field('모델 이름', inp), [['취소'], ['저장', () => {
      const name = inp.value.trim(); if (!name) return false;
      ctx.store.saveModel({ kind: 'dl', name, type: result.type, cfg: lastCfg, result: { metrics: result.metrics, text: result.text, importance: result.importance } });
      saved = true; toast(`모델 '${name}'이(가) 저장되었습니다.`, 'ok');
    }, 'primary']]);
  }
  drawForm();
  el.append(form, out);
}
