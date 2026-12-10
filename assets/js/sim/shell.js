// AIDU 화면 골격: 좌측 메뉴 + 본문. 페이지 모듈은 render(el, ctx)
import { h } from './ui.js';
import * as home from './pages/home.js';
import * as imp from './pages/import.js';
import * as basicinfo from './pages/basicinfo.js';
import * as viz from './pages/viz.js';
import * as sample from './pages/sample.js';
import * as process from './pages/process.js';
import * as ml from './pages/ml.js';
import * as dl from './pages/dl.js';
import * as use from './pages/use.js';

const MENU = [
  { id: 'home', label: '홈', icon: '⌂', page: home },
  { id: 'import', label: '데이터 가져오기', icon: '⇩', page: imp },
  { group: '데이터 분석', icon: '▤', items: [
    { id: 'basicinfo', label: '기초정보분석', page: basicinfo },
    { id: 'viz', label: '시각화분석', page: viz },
    { id: 'unsup', label: '비지도학습분석', disabled: true },
    { id: 'sample', label: '데이터샘플보기', page: sample },
  ] },
  { id: 'process', label: '데이터 가공', icon: '⚙', page: process },
  { group: 'AI 모델 학습', icon: '◈', items: [
    { id: 'ml', label: '머신러닝', page: ml },
    { id: 'dl', label: '딥러닝', page: dl },
  ] },
  { id: 'use', label: 'AI 모델 활용', icon: '▶', page: use },
  { id: 'settings', label: '설정', icon: '☰', disabled: true },
];

export function mountShell(root, ctx) {
  const pages = {};
  const navEls = {};
  const content = h('main', { class: 'aidu-main' });
  const nav = h('nav', { class: 'aidu-nav' }, h('div', { class: 'aidu-logo' }, 'AIDU', h('small', {}, ' ez · 연습용')));
  const item = (it, sub) => {
    const el = h('button', {
      class: 'nav-i' + (sub ? ' sub' : '') + (it.disabled ? ' dis' : ''), title: it.disabled ? '시험 범위 외' : it.label,
      onclick: () => (it.disabled ? null : go(it.id)),
    }, it.icon ? h('span', { class: 'ic' }, it.icon) : null, h('span', {}, it.label), it.disabled ? h('em', {}, '시험 범위 외') : null);
    if (it.page) pages[it.id] = it.page;
    navEls[it.id] = el;
    return el;
  };
  for (const m of MENU) {
    if (m.group) {
      nav.append(h('div', { class: 'nav-g' }, h('span', { class: 'ic' }, m.icon), m.group));
      m.items.forEach(it => nav.append(item(it, true)));
    } else nav.append(item(m));
  }
  root.replaceChildren(h('div', { class: 'aidu' }, nav, content));

  let cleanup = null;
  function go(id) {
    if (ctx.state.leaveGuard && ctx.state.page !== id && !ctx.state.leaveGuard()) return;
    ctx.state.leaveGuard = null;
    if (cleanup) { try { cleanup(); } catch { /* noop */ } cleanup = null; }
    ctx.state.page = id;
    Object.entries(navEls).forEach(([k, el]) => el.classList.toggle('on', k === id));
    content.replaceChildren();
    content.scrollTop = 0;
    const r = pages[id].render(content, ctx);
    if (typeof r === 'function') cleanup = r;
  }
  ctx.go = go;
  go('home');
}
