import { h, panel, field, select, table, errorModal, fmt } from '../ui.js';
import { predictLinear, CLS_METRICS, REG_METRICS } from './mlcfg.js';
import { mean, nonNull } from '../../core/stats.js';

export function render(el, ctx) {
  const models = ctx.store.models();
  el.append(h('h2', { class: 'page-t' }, 'AI 모델 활용'));
  if (!models.length) { el.append(panel(null, h('div', { class: 'empty' }, '저장된 모델이 없습니다. [AI 모델 학습]에서 학습 후 [모델 저장]을 누르세요.'))); return; }
  let cur = models[models.length - 1].name;
  const body = h('div');
  function draw() {
    const m = models.find(x => x.name === cur);
    const kids = [h('p', {}, `종류: ${m.kind === 'ml' ? '머신러닝' : '딥러닝'} · 데이터: ${m.cfg.dataset} · 출력: ${m.cfg.out} · ${m.type === 'classification' ? '분류' : '회귀'}`)];
    if (m.kind === 'ml') {
      const metrics = m.type === 'classification' ? CLS_METRICS : REG_METRICS;
      kids.push(panel('모델 결과', table(['Index', 'Model', ...metrics], [[m.row.index, m.row.model, ...metrics.map(k => m.row.metrics[k].toFixed(4))]])));
    } else {
      kids.push(panel('모델 결과', h('pre', { class: 'dl-text' }, m.result.text)));
      kids.push(panel('입력 변수 중요도 (permutation)', table(['컬럼', '중요도'], m.result.importance.map(([c, v]) => [c, v.toFixed(5)]))));
    }
    kids.push(panel('시뮬레이션', simulate(m)));
    body.replaceChildren(...kids);
  }
  function simulate(m) {
    if (m.kind !== 'ml' || m.row.index !== 'lr') return h('div', { class: 'muted' }, '이 연습 환경에서는 Logistic/Linear Regression 모델만 시뮬레이션을 지원합니다.');
    const ds = ctx.store.dataset(m.cfg.dataset);
    const vals = {};
    const inputs = m.cfg.inputs.map(c => {
      const col = ds.columns.find(x => x.name === c);
      if (col.dtype === 'object') { vals[c] = m.row.cat[c][0]; return field(c, select(m.row.cat[c], vals[c], v => { vals[c] = v; })); }
      vals[c] = Number(fmt(mean(nonNull(ds.data[c])), 3));
      return field(c, h('input', { class: 'inp num', type: 'number', value: vals[c], oninput: e => { vals[c] = e.target.value; } }));
    });
    const res = h('div', { class: 'mt' });
    return h('div', {}, h('div', { class: 'row gap wrap' }, inputs), h('button', { class: 'btn primary mt', onclick: () => {
      if (Object.values(vals).some(v => v === '' || Number.isNaN(Number(v)) && typeof v !== 'string')) return errorModal('입력값을 확인하세요.');
      const p = predictLinear(m.row, vals, m.type);
      res.replaceChildren(table(['입력값', '예측 결과'], [[Object.entries(vals).map(([k, v]) => `${k}=${v}`).join(', '),
        m.type === 'classification' ? `${m.cfg.out} = ${p.label} (확률 ${p.proba.toFixed(4)})` : `${m.cfg.out} = ${p.value.toFixed(4)}`]]));
    } }, '예측하기'), res);
  }
  el.append(panel('저장된 모델', field('모델 선택', select(models.map(x => x.name), cur, v => { cur = v; draw(); }))), body);
  draw();
}
