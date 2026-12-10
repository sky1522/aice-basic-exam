import { h, panel, table, toast } from '../ui.js';

export function render(el, ctx) {
  let picked = null;
  const body = h('div');
  const draw = () => {
    const rows = ctx.store.files().map(name => {
      const ds = ctx.store.dataset(name);
      const tr = h('tr', { class: 'pick' + (picked === name ? ' sel' : ''), onclick: () => { picked = name; draw(); } },
        h('td', {}, h('input', { type: 'radio', name: 'f', checked: picked === name })),
        h('td', {}, name), h('td', {}, `${ds.rows} × ${ds.columns.length}`),
        h('td', {}, ctx.store.isImported(name) ? h('span', { class: 'tag ok' }, '가져옴') : h('span', { class: 'tag' }, '-')));
      return tr;
    });
    body.replaceChildren(
      table(['', '파일명', '크기(행×열)', '상태'], rows),
      h('div', { class: 'row gap mt' },
        h('button', { class: 'btn primary', disabled: !picked, onclick: () => { ctx.store.importFile(picked); ctx.state.dataset = picked; toast(`${picked} 데이터를 가져왔습니다.`); draw(); } }, '가져오기')),
    );
  };
  draw();
  el.append(h('h2', { class: 'page-t' }, '데이터 가져오기'), panel('작업공간 파일 목록', body));
}
