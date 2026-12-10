import { h, panel } from '../ui.js';

export function render(el, ctx) {
  const m = ctx.meta;
  el.append(
    h('h2', { class: 'page-t' }, '홈'),
    panel('프로젝트', h('p', {}, h('b', {}, m.title)), h('p', { class: 'muted' }, '작업공간 파일: ', ctx.store.files().join(', '))),
    panel('진행 순서',
      h('ol', { class: 'steps' },
        h('li', {}, '데이터 가져오기 — 작업공간의 CSV 파일을 불러옵니다.'),
        h('li', {}, '데이터 분석 — 기초정보분석·시각화분석으로 데이터를 파악합니다. (기본 범위 1000행에 주의)'),
        h('li', {}, '데이터 가공 — 결측치 처리·스케일링 등을 적용한 뒤 반드시 [가공데이터 저장]을 누릅니다.'),
        h('li', {}, 'AI 모델 학습 — 머신러닝/딥러닝으로 학습하고 결과를 확인합니다.'),
        h('li', {}, 'AI 모델 활용 — 저장한 모델의 결과를 보고 예측합니다.'),
      ),
      h('button', { class: 'btn primary', onclick: () => ctx.go('import') }, '데이터 가져오기로 이동')),
  );
}
