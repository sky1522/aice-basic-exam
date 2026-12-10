// 머신러닝 설정 규칙 (순수 함수, 테스트 대상)
import { relevantSig } from '../../core/ops.js';

export const CLS_METRICS = ['Accuracy', 'AUC', 'Recall', 'Prec.', 'F1', 'Kappa', 'MCC'];
export const REG_METRICS = ['MAE', 'MSE', 'RMSE', 'R2', 'RMSLE', 'MAPE'];
export const LOWER_BETTER = new Set(['MAE', 'MSE', 'RMSE', 'RMSLE', 'MAPE']);

// AIDU: 수치형(int/float) 출력 → Numeric(회귀)·kfold, 문자형 → Categorical(분류)·stratifiedkfold
export function mlDefaults(dtype) {
  const numeric = dtype !== 'object';
  return { dtype: numeric ? 'Numeric' : 'Categorical', cv: numeric ? 'kfold' : 'stratifiedkfold', sort: numeric ? 'R2' : 'Accuracy' };
}

export function buildMlCfg(ds, f) {
  return {
    sig: relevantSig(ds.ops || [], [...f.inputs, f.out]), out: f.out, dtype: f.dtype, inputs: f.inputs,
    ratio: f.ratioPct / 100, cv: f.cv, folds: Number(f.folds), imbalance: f.dtype === 'Categorical' ? f.imbalance : '없음', outlier: f.outlier, outlierPct: f.outlierPct ?? 0.01,
  };
}

export function sortRows(rows, metric) {
  const asc = LOWER_BETTER.has(metric);
  return rows.slice().sort((a, b) => (asc ? a.metrics[metric] - b.metrics[metric] : b.metrics[metric] - a.metrics[metric]));
}

export function hasMissing(ds, cols) {
  return cols.some(c => ds.data[c].some(v => v === null || v === undefined || Number.isNaN(v)));
}

// 저장된 lr 모델로 예측 (one-hot: coef["col_값"], 수치형: coef[col])
export function predictLinear(row, values, task) {
  let z = row.intercept;
  for (const [k, v] of Object.entries(values)) {
    if (row.cat && row.cat[k]) z += row.coef[`${k}_${v}`] ?? 0;
    else z += (row.coef[k] ?? 0) * Number(v);
  }
  if (task === 'classification') {
    const p = 1 / (1 + Math.exp(-z));
    return { label: p >= 0.5 ? row.classes[1] : row.classes[0], proba: p };
  }
  return { value: z };
}
