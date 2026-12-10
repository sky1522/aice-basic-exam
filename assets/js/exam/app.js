// 시험 화면: 입장 확인 → 데이터 로드 → AIDU 시뮬레이터 + 문제/답안지 + 60분 타이머 → 제출·채점
import { createStore } from '../sim/store.js';
import { mountShell } from '../sim/shell.js';
import { h, modal } from '../sim/ui.js';
import { score, timeLeft, fmtClock, DURATION_MS } from '../core/grade.js';

const ENTRY_KEY = 'aicebasic.entry';
if (sessionStorage.getItem(ENTRY_KEY) !== 'ok') location.replace('index.html');

const round = Number(new URLSearchParams(location.search).get('r')) || 1;
const K = k => `aicebasic.r${round}.${k}`;
const get = k => { try { return JSON.parse(localStorage.getItem(K(k))); } catch { return null; } };
const put = (k, v) => localStorage.setItem(K(k), JSON.stringify(v));

async function load(path, json = true) {
  const r = await fetch(`rounds/round${round}/${path}`, { cache: 'no-cache' });
  if (!r.ok) throw new Error(path);
  return json ? r.json() : r.text();
}

async function main() {
  const [meta, qs, csv, ml, dl] = await Promise.all([load('meta.json'), load('questions.json'), load('data.csv', false), load('ml.json'), load('dl.json')]);
  document.title = `AICE BASIC 실전 모의고사 ${round}회`;
  const questions = qs.questions;
  let answers = get('answers') || {};
  let startedAt = get('startedAt');
  if (!startedAt) { startedAt = Date.now(); put('startedAt', startedAt); }

  document.getElementById('round-t').textContent = `${round}회 · ${meta.title}`;
  if (get('submitted')) return showResult(meta, questions, answers);

  // 오른쪽 문제 패널 (펼치기/접기)
  const qd = document.getElementById('qd');
  const setOpen = o => { qd.classList.toggle('open', o); qd.querySelector('.arr').textContent = o ? '▶' : '◀'; sessionStorage.setItem('aicebasic.qd', o ? '1' : '0'); setTimeout(() => window.dispatchEvent(new Event('resize')), 260); };
  setOpen(sessionStorage.getItem('aicebasic.qd') !== '0');
  document.getElementById('qd-tab').onclick = () => setOpen(!qd.classList.contains('open'));
  document.getElementById('qd-close').onclick = () => setOpen(false);

  const d = new Date(startedAt), p2 = n => String(n).padStart(2, '0');
  const ws = `New_Workspace_${d.getFullYear()}${p2(d.getMonth() + 1)}${p2(d.getDate())}_${p2(d.getHours())}${p2(d.getMinutes())}${p2(d.getSeconds())}`;
  const store = createStore(round, meta, csv);
  const ctx = { store, meta, ml, dl, round, ws, startedAt, state: {} };
  mountShell(document.getElementById('aidu-root'), ctx);
  const slotTimer = h('b', {}, '60:00');
  const slotBox = h('span', { class: 'a-timer' }, '남은 시간', slotTimer);
  ctx.slot.append(slotBox, h('button', { type: 'button', class: 'a-qbtn', onclick: () => setOpen(!qd.classList.contains('open')) }, '문제'));

  const cnt = document.getElementById('qd-cnt');
  const setCnt = () => { cnt.textContent = `${questions.filter(q => answers[q.id] !== undefined && String(answers[q.id]).trim() !== '').length}/${questions.length}`; };
  renderSheet(meta, questions, answers, a => { answers = a; put('answers', a); setCnt(); });
  setCnt();

  const timerEl = document.getElementById('timer');
  const submit = () => { put('submitted', true); clearInterval(tick); showResult(meta, questions, answers); };
  document.getElementById('submit').onclick = () => {
    const blank = questions.filter(q => answers[q.id] === undefined || String(answers[q.id]).trim() === '').length;
    modal('답안 제출', h('p', {}, blank ? `답하지 않은 문항이 ${blank}개 있습니다. ` : '', '제출하면 답안을 수정할 수 없습니다. 제출하시겠습니까?'),
      [['취소'], ['제출', submit, 'primary']]);
  };
  const tickFn = () => {
    const left = timeLeft(startedAt, Date.now(), DURATION_MS);
    const t = fmtClock(left), warn = left <= 10 * 60 * 1000;
    timerEl.textContent = t; slotTimer.textContent = t;
    document.getElementById('qd-timer').classList.toggle('warn', warn); slotBox.classList.toggle('warn', warn);
    if (left <= 0) { submit(); modal('시험 종료', h('p', {}, '시험 시간이 끝나 답안이 자동 제출되었습니다.'), [['확인', null, 'primary']]); }
  };
  const tick = setInterval(tickFn, 1000);
  tickFn();
}

function renderSheet(meta, questions, answers, onChange) {
  const root = document.getElementById('sheet');
  const nav = h('div', { class: 'q-nav' });
  const setNav = () => nav.replaceChildren(...questions.map((q, i) => h('a', {
    href: `#${q.id}`, class: answers[q.id] !== undefined && String(answers[q.id]).trim() !== '' ? 'done' : '',
    onclick: e => { e.preventDefault(); document.getElementById(q.id).scrollIntoView({ behavior: 'smooth', block: 'start' }); },
  }, i + 1)));
  const update = (id, v) => { answers = { ...answers, [id]: v }; onChange(answers); setNav(); };
  const scen = h('details', { class: 'scenario', open: true }, h('summary', {}, '문제 상황 · 데이터 설명'),
    h('p', {}, meta.scenario),
    h('p', {}, h('b', {}, '데이터 파일: '), meta.file, ` (${meta.rows}행)`),
    h('table', { class: 'tbl' }, h('tbody', {}, meta.columns.map(c => h('tr', {}, h('td', {}, h('code', {}, c.name)), h('td', {}, c.desc))))));
  const list = questions.map((q, i) => {
    let input;
    if (q.type === 'choice') {
      input = h('div', { class: 'choices' }, q.choices.map((c, j) => h('label', { class: 'choice' },
        h('input', { type: 'radio', name: q.id, value: j + 1, checked: Number(answers[q.id]) === j + 1, onchange: () => update(q.id, j + 1) }),
        h('span', { class: 'cn' }, '①②③④⑤'[j]), h('span', { html: c }))));
    } else {
      input = h('div', { class: 'ans-line' }, h('span', {}, '답: '), h('input', {
        class: 'inp ans', type: 'text', inputmode: q.type === 'number' ? 'decimal' : 'text', value: answers[q.id] ?? '', placeholder: q.type === 'number' ? '숫자 입력' : '답 입력',
        oninput: e => update(q.id, e.target.value),
      }));
    }
    return h('article', { class: 'q', id: q.id },
      h('div', { class: 'q-h' }, h('b', {}, `문제 ${i + 1}`), h('span', { class: 'pts' }, `${q.points}점`)),
      h('div', { class: 'q-text', html: q.text }),
      q.bullets ? h('ul', { class: 'q-b' }, q.bullets.map(b => h('li', { html: b }))) : null,
      input);
  });
  setNav();
  root.replaceChildren(nav, scen, ...list);
}

function showResult(meta, questions, answers) {
  const r = score(questions, answers);
  document.body.classList.add('result-mode');
  document.documentElement.classList.remove('exam');
    const esc = t => t.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const shown = a => (a === undefined || String(a).trim() === '' ? '(무응답)' : esc(String(a)));
  const ans = q => (q.type === 'choice' ? `${'①②③④⑤'[q.answer - 1]} ${q.choices[q.answer - 1]}` : String(q.answer));
  const mine = q => (q.type === 'choice' && answers[q.id] ? `${'①②③④⑤'[answers[q.id] - 1]} ${q.choices[answers[q.id] - 1]}` : shown(answers[q.id]));
  const root = document.getElementById('result');
  root.replaceChildren(
    h('div', { class: 'score ' + (r.pass ? 'pass' : 'fail') },
      h('div', { class: 'big' }, `${r.total}점`), h('div', {}, r.pass ? '합격 (80점 이상)' : '불합격 (합격 기준 80점)'),
      h('div', { class: 'muted' }, `${r.per.filter(p => p.ok).length} / ${questions.length} 문항 정답`)),
    ...questions.map((q, i) => {
      const ok = r.per[i].ok;
      return h('article', { class: 'q res ' + (ok ? 'ok' : 'no') },
        h('div', { class: 'q-h' }, h('b', {}, `문제 ${i + 1} ${ok ? '○' : '✕'}`), h('span', { class: 'pts' }, `${ok ? q.points : 0} / ${q.points}점`)),
        h('div', { class: 'q-text', html: q.text }),
        h('p', {}, h('b', {}, '내 답: '), h('span', { html: mine(q) })),
        h('p', {}, h('b', {}, '정답: '), h('span', { html: ans(q) })),
        q.explain ? h('div', { class: 'explain', html: q.explain }) : null);
    }),
    h('div', { class: 'row gap center mt' },
      h('a', { class: 'btn', href: 'index.html' }, '처음으로'),
      h('button', { class: 'btn primary', onclick: () => {
        modal('다시 풀기', h('p', {}, '답안과 AIDU 작업 내용(가공 데이터·저장 모델)이 모두 지워지고 60분이 새로 시작됩니다.'), [['취소'], ['다시 풀기', () => {
          ['answers', 'startedAt', 'submitted', 'sim'].forEach(k => localStorage.removeItem(K(k)));
          location.reload();
        }, 'primary']]);
      } }, '다시 풀기')),
  );
}

main().catch(e => {
  document.getElementById('aidu-root').textContent = '데이터를 불러오지 못했습니다. 새로고침해 주세요. (' + e.message + ')';
});
