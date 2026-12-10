import { h, pageHeader, emptyState } from '../ui.js';
export function render(el) {
  el.append(h('div', { class: 'pg' }, pageHeader('gear', '설정', 'AIDU 환경 설정을 확인합니다'),
    h('div', { class: 'pg-body' }, h('section', { class: 'card res-card' }, h('div', { class: 'card-t' }, h('span', {}, '설정')), emptyState('모의고사 환경에서는 설정을 변경할 수 없습니다')))));
}
