// 시뮬레이터 상태: 작업공간 파일(원본 + 저장된 가공데이터 = ops 목록), 저장 모델. localStorage에 보존.
import { toDataset } from '../core/csv.js';
import { applyOp } from '../core/ops.js';

export function createStore(round, meta, rawText) {
  const KEY = `aicebasic.r${round}.sim`;
  const raw = toDataset(meta.file, rawText);
  let st;
  try { st = JSON.parse(localStorage.getItem(KEY)); } catch { st = null; }
  if (!st || !Array.isArray(st.files)) st = { files: [{ name: meta.file, ops: [] }], imported: [], models: [] };
  const cache = new Map();
  const save = () => localStorage.setItem(KEY, JSON.stringify(st));
  const listeners = new Set();
  const emit = () => listeners.forEach(f => f());

  function build(ops, name) {
    let ds = raw;
    for (const op of ops) ds = applyOp(ds, op);
    return { ...ds, name, ops };
  }

  return {
    raw,
    files: () => st.files.map(f => f.name),
    imported: () => st.imported.filter(n => st.files.some(f => f.name === n)),
    isImported: n => st.imported.includes(n),
    importFile(name) { if (!st.imported.includes(name)) { st.imported.push(name); save(); emit(); } },
    dataset(name) {
      if (!cache.has(name)) {
        const f = st.files.find(x => x.name === name);
        if (!f) return null;
        cache.set(name, build(f.ops, name));
      }
      return cache.get(name);
    },
    build,
    saveProcessed(baseName, ops) {
      const name = baseName.replace(/\.csv$/i, '') + '_processed.csv';
      const i = st.files.findIndex(f => f.name === name);
      if (i >= 0) st.files[i].ops = ops; else st.files.push({ name, ops });
      cache.delete(name);
      if (!st.imported.includes(name)) st.imported.push(name);
      save(); emit();
      return name;
    },
    models: () => st.models,
    saveModel(m) {
      const i = st.models.findIndex(x => x.name === m.name);
      if (i >= 0) st.models[i] = m; else st.models.push(m);
      save(); emit();
    },
    on(f) { listeners.add(f); return () => listeners.delete(f); },
    reset() { localStorage.removeItem(KEY); },
  };
}
