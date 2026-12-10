"""회차별 문항 정의 + 정답 자동 산출 → rounds/roundN/questions.json

정답은 모두 data.csv(pyops)와 ml.json/dl.json(사전계산)에서 계산한다. 손으로 적은 숫자 없음.
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pyops  # noqa: E402
from precompute import ml_key, dl_key  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
C = lambda s: f"<code>{s}</code>"  # noqa: E731


def ctx(n):
    d = ROOT / "rounds" / f"round{n}"
    df = pd.read_csv(d / "data.csv")
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    train = json.loads((d / "train.json").read_text(encoding="utf-8"))
    ml = json.loads((d / "ml.json").read_text(encoding="utf-8"))
    dl = json.loads((d / "dl.json").read_text(encoding="utf-8"))
    proc = pyops.apply_ops(df, train["process_ops"])
    mcfg = dict(train["ml"], sig=pyops.relevant_sig(train["process_ops"], train["ml"]["inputs"] + [train["ml"]["out"]]))
    dcfg = dict(train["dl"], sig=pyops.relevant_sig(train["process_ops"], train["dl"]["inputs"] + [train["dl"]["out"]]))
    return df, meta, train, proc, ml[ml_key(mcfg)], dl[dl_key(dcfg)]


def choice(options, correct):
    """options: 보기 리스트, correct: 정답 보기 문자열 → (choices, 1-based answer)."""
    return options, options.index(correct) + 1


def best(rows, metric, lower=False):
    return sorted(rows, key=lambda r: r["metrics"][metric] * (1 if lower else -1))[0]


def ml_bullets(t, fname):
    m = t["ml"]
    return [f"작업 데이터: {C(fname)}",
            f"Output 컬럼: {C(m['out'])} · 데이터 유형 <b>{m['dtype']}</b>",
            "Input 컬럼: " + ", ".join(C(c) for c in m["inputs"]) + " (나머지 컬럼은 제외 컬럼으로 이동)",
            f"학습 데이터 비율 <b>{m['ratio']}</b> · 교차 검증 유형 <b>{m['cv']}</b> · 교차 검증 fold 수 <b>{m['folds']}</b>",
            f"타겟 데이터 불균형 처리 <b>{m['imbalance']}</b> · 이상치 제외 여부 <b>{m['outlier']}</b> · ML 모델 5개 모두 선택 · 그 외 기본값"]


def dl_bullets(t, fname):
    d = t["dl"]
    o = d["outCfg"]
    enc = ", ".join(f"{C(k)}={v}" for k, v in d["encoders"].items() if v != "passthrough")
    return [f"작업 데이터: {C(fname)}",
            f"Output 컬럼: {C(d['out'])} · 데이터 유형 <b>{d['outType']}</b> · 활성함수 <b>{o['activation']}</b> · FC 레이어 수 <b>{o['fcLayers']}</b> · FC 레이어 크기 <b>{o['fcSize']}</b> · 드롭아웃 <b>{o['dropout']}</b>",
            "Input 컬럼: " + ", ".join(C(c) for c in d["inputs"]) + " (나머지 컬럼은 제외 컬럼으로 이동)",
            f"인코더 선택: {enc} (그 외 Input 컬럼은 기본값)",
            f"Epochs <b>{d['epochs']}</b> · Batch Size <b>{d['batch']}</b> · Early Stop <b>{d['earlyStop']}</b> · Optimizer <b>{d['optimizer']}</b> · Learning Rate <b>{d['lr']}</b> · 교차 검증 fold 수 <b>1</b>"]


def process_bullets(ops, fname):
    lines = [f"{C(o['col'])} → 결측값 대체(basic_imputer) · strategy <b>{o['strategy']}</b> → [보기] → [적용]" for o in ops]
    return lines + [f"가공 후 <b>[가공데이터 저장]</b>까지 수행한다. (원본 파일 {C(fname)})"]


def r1():
    df, meta, t, proc, ml, dl = ctx(1)
    f, out = meta["file"], "failure"
    miss_cols = int((df.isna().sum() > 0).sum())
    torque_mean = round(float(df["torque_nm"].mean()), 2)
    num = [c for c in df.columns if pyops.is_numeric(df[c]) and c != out]
    corr = df[num + [out]].corr()[out].drop(out).abs().sort_values(ascending=False)
    top = corr.index[0]
    distract = [c for c in ["air_temp_c", "operating_hours", "spindle_rpm", "coolant_level", "process_temp_c", "line_no"] if c != top][:3]
    ufence = pyops.box_stats(df["vibration_mm_s"])["upperfence"]
    mode_mt = pyops.most_frequent(df["machine_type"])
    vib_sd = round(float(proc["vibration_mm_s_IM"].std(ddof=1)), 2)
    acc_best = best(ml["rows"], "Accuracy")
    auc_best = best(ml["rows"], "AUC")
    dl_acc = round(dl["metrics"]["accuracy"], 3)
    names = {r["index"]: r["model"] for r in ml["rows"]}
    model_opts = [names[k] for k in ("lr", "dt", "rf", "lightgbm")]
    if acc_best["model"] not in model_opts:
        model_opts[1] = acc_best["model"]

    q = []
    q.append(dict(points=5, type="number", text=f"{C(f)} 파일을 가져와 기초정보분석을 수행하려 한다. <b>전체 데이터</b>의 관측치(행) 수(num_of_obs)를 쓰시오.",
                  answer=len(df), tol=0, explain=f"전체 {len(df)}행. 기초정보분석의 데이터 범위 기본값이 <b>1000행</b>이라 그대로 분석하면 1000이 나온다. 범위를 전체 행 수로 바꿔야 한다."))
    q.append(dict(points=5, type="number", text="전체 데이터 기준으로 결측치(missing)가 1개 이상 있는 컬럼은 모두 몇 개인가?",
                  answer=miss_cols, tol=0, explain="기초정보분석(범위 전체)에서 각 컬럼의 missing 값을 확인한다: " + ", ".join(C(c) for c in df.columns if df[c].isna().any()) + "."))
    ch, a = choice([f"{C('line_no')}는 int64이므로 수치형 변수로만 해석해야 한다.",
                    f"{C('line_no')}는 숫자로 표시되지만 생산 라인을 구분하는 범주형 의미의 변수이다.",
                    f"{C('failure')}는 0/1 값이므로 머신러닝 메뉴에서 자동으로 Categorical로 지정된다.",
                    f"{C('machine_type')}에는 결측치가 없다."],
                   f"{C('line_no')}는 숫자로 표시되지만 생산 라인을 구분하는 범주형 의미의 변수이다.")
    q.append(dict(points=10, type="choice", text="데이터의 변수 타입에 대한 설명으로 <b>옳은 것</b>을 고르시오.", choices=ch, answer=a,
                  explain="라인 번호 1·2·3은 크기 의미가 없는 구분값(범주형). failure는 int64라 AIDU가 Numeric으로 자동 지정하므로 분류하려면 Categorical로 바꿔야 한다. machine_type에는 결측치가 있다."))
    q.append(dict(points=5, type="number", text=f"전체 데이터 기준 {C('torque_nm')}의 평균(mean)을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                  answer=torque_mean, tol=0.011, explain=f"기초정보분석(범위 전체) → torque_nm의 mean ≈ {df['torque_nm'].mean():.4f}. 결측치는 평균 계산에서 제외된다."))
    opts = [top] + distract
    opts = sorted(opts)
    ch, a = choice([C(o) for o in opts], C(top))
    q.append(dict(points=5, type="choice", text=f"시각화분석의 히트맵(전체 데이터, 수치형 컬럼 전체)에서 {C(out)}와의 상관계수 <b>절댓값</b>이 가장 큰 컬럼은?",
                  choices=ch, answer=a, explain=f"{C(top)}와 failure의 상관계수 ≈ {df[[top, out]].corr().iloc[0, 1]:.3f}. 히트맵 각 칸은 피어슨 상관계수(소수 셋째 자리)."))
    q.append(dict(points=5, type="number", text=f"전체 데이터로 {C('vibration_mm_s')}의 박스차트를 그렸을 때 <b>upper fence</b> 값을 차트에 마우스를 올렸을 때 표시되는 그대로(소수 셋째 자리) 쓰시오.",
                  answer=ufence, tol=0.0011, explain="박스차트에 마우스를 올리면 upper fence가 표시된다. Q3+1.5×IQR 이하인 실제 데이터 중 최댓값이다."))
    ch, a = choice([f"원본 {C('torque_nm')} 컬럼의 결측치가 직접 채워진다.",
                    f"{C('torque_nm_IM')} 컬럼이 새로 추가되고, 원본 {C('torque_nm')} 컬럼은 결측치가 있는 상태로 그대로 남는다.",
                    "결측치가 있는 행이 삭제된다.",
                    "가공데이터를 저장하지 않아도 머신러닝 메뉴에서 _IM 컬럼을 사용할 수 있다."],
                   f"{C('torque_nm_IM')} 컬럼이 새로 추가되고, 원본 {C('torque_nm')} 컬럼은 결측치가 있는 상태로 그대로 남는다.")
    q.append(dict(points=10, type="choice", text="데이터 가공 메뉴에서 아래와 같이 결측치를 처리하려 한다. 이에 대한 설명으로 <b>옳은 것</b>은?",
                  bullets=process_bullets(t["process_ops"], f), choices=ch, answer=a,
                  explain="imputer는 원본을 바꾸지 않고 <code>컬럼명_IM</code> 컬럼을 추가한다. 행 삭제는 missing_filter. 가공 결과는 [가공데이터 저장]을 해야 학습 메뉴에서 쓸 수 있다."))
    q.append(dict(points=5, type="text", text=f"위 가공에서 {C('machine_type')}의 결측치를 most_frequent로 처리할 때 채워지는 값을 쓰시오.",
                  answer=str(mode_mt), explain=f"기초정보분석의 최빈값 상위 5(top 5)에서 1위 값 = {mode_mt}."))
    q.append(dict(points=10, type="number", text=f"위 가공을 마친 데이터에서 {C('vibration_mm_s_IM')}의 표준편차(sd)를 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오. (전체 데이터 기준)",
                  answer=vib_sd, tol=0.0011, explain=f"평균으로 결측치를 채우면 평균은 그대로지만 표준편차는 원본({df['vibration_mm_s'].std():.4f})보다 작아진다. 가공 데이터 sd ≈ {proc['vibration_mm_s_IM'].std():.4f}."))
    q.append(dict(points=5, type="text", text=f"위 가공 후 [가공데이터 저장]을 누르면 만들어지는 파일 이름을 쓰시오.",
                  answer=f.replace(".csv", "_processed.csv"), accept=[f.replace(".csv", "_processed")], explain="저장 파일명은 <code>원본이름_processed.csv</code>."))
    ch, a = choice([f"{C(out)}는 0/1이므로 Categorical로 자동 지정되어 그대로 분류 모델로 학습된다.",
                    f"{C(out)}는 int64라 Numeric으로 자동 지정되므로, 데이터 유형을 Categorical로 바꿔야 분류 모델로 학습된다.",
                    "Output 컬럼의 데이터 유형은 학습 결과에 영향을 주지 않는다.",
                    "데이터 유형을 Categorical로 바꾸면 교차 검증 유형은 timeseries로 고정된다."],
                   f"{C(out)}는 int64라 Numeric으로 자동 지정되므로, 데이터 유형을 Categorical로 바꿔야 분류 모델로 학습된다.")
    q.append(dict(points=10, type="choice", text=f"머신러닝 메뉴에서 Output 컬럼으로 {C(out)}를 선택했을 때에 대한 설명으로 <b>옳은 것</b>은?", choices=ch, answer=a,
                  explain="숫자형 Output 컬럼은 Numeric(회귀)으로 자동 지정된다. Categorical로 바꾸면 교차 검증 유형 기본값이 stratifiedkfold가 되고 분류 모델(LR·KNN·DT·RF·LightGBM)로 학습된다."))
    ch, a = choice(model_opts, acc_best["model"])
    bl = ml_bullets(t, f.replace(".csv", "_processed.csv"))
    q.append(dict(points=10, type="choice", text="아래 조건으로 머신러닝 학습을 수행했을 때 <b>Accuracy</b>가 가장 높은 모델은?", bullets=bl, choices=ch, answer=a,
                  explain=f"결과 표(정렬 기준 Accuracy) 1위: {acc_best['model']} ({acc_best['metrics']['Accuracy']:.4f})."))
    q.append(dict(points=10, type="number", text="위 문항과 같은 학습 결과에서 <b>AUC</b>가 가장 높은 모델의 AUC 값을 결과 표에 나온 그대로(소수 넷째 자리) 쓰시오.",
                  answer=auc_best["metrics"]["AUC"], tol=0.00011, explain=f"정렬 기준을 AUC로 바꾸면 1위는 {auc_best['model']} ({auc_best['metrics']['AUC']:.4f}). Accuracy 1위 모델과 다를 수 있다."))
    q.append(dict(points=5, type="number", text=f"아래 조건으로 딥러닝 학습을 수행했다. 결과의 {C('===== failure =====')} 아래 <b>accuracy</b> 값을 소수점 넷째 자리에서 반올림하여 셋째 자리까지 쓰시오.",
                  bullets=dl_bullets(t, f.replace(".csv", "_processed.csv")), answer=dl_acc, tol=0.0011,
                  explain=f"accuracy ≈ {dl['metrics']['accuracy']:.4f}. 출력 타입을 Category로 바꿔야 분류(softmax)로 학습된다."))
    return q


def r2():
    df, meta, t, proc, ml, dl = ctx(2)
    f, out = meta["file"], "machining_min"
    miss_op = int(df["operator_years"].isna().sum())
    med = round(float(np.quantile(df[out], 0.5)), 2)
    skew = float(df[out].skew())
    num = [c for c in df.columns if pyops.is_numeric(df[c]) and c != out]
    corr = df[num + [out]].corr()[out].drop(out).sort_values(ascending=False)
    top = corr.index[0]
    q3 = round(pyops.box_stats(df[out])["q3"], 2)
    fr_med = float(np.quantile(df["feed_rate"].dropna(), 0.5))
    mode_mat = pyops.most_frequent(df["material"])
    r2_best = best(ml["rows"], "R2")
    dl_r2 = round(dl["metrics"]["r2"], 3)
    names = {r["index"]: r["model"] for r in ml["rows"]}
    model_opts = [names[k] for k in ("lr", "knn", "rf", "lightgbm")]
    if r2_best["model"] not in model_opts:
        model_opts[1] = r2_best["model"]
    fp = f.replace(".csv", "_processed.csv")

    q = []
    q.append(dict(points=5, type="number", text=f"{C(f)} 파일을 가져와 기초정보분석을 수행했다. <b>전체 데이터</b> 기준 {C('operator_years')}의 결측치(missing) 개수를 쓰시오.",
                  answer=miss_op, tol=0, explain="데이터 범위를 전체 행 수로 바꿔야 한다. 기본값 1000행으로 분석하면 앞 1000행의 결측치만 센다."))
    q.append(dict(points=5, type="number", text=f"전체 데이터 기준 {C(out)}의 중앙값(median)을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                  answer=med, tol=0.011, explain=f"기초정보분석 → median ≈ {np.quantile(df[out], 0.5):.4f}."))
    right = "오른쪽(큰 값 쪽)으로 꼬리가 긴 분포이다." if skew > 0 else "왼쪽(작은 값 쪽)으로 꼬리가 긴 분포이다."
    ch, a = choice(["오른쪽(큰 값 쪽)으로 꼬리가 긴 분포이다.", "왼쪽(작은 값 쪽)으로 꼬리가 긴 분포이다.", "완전한 좌우 대칭 분포이다.", "모든 값이 같은 상수 분포이다."], right)
    q.append(dict(points=5, type="choice", text=f"전체 데이터 기준 {C(out)}의 왜도(skewness) 값으로 판단한 분포의 모양으로 옳은 것은?", choices=ch, answer=a,
                  explain=f"skewness ≈ {skew:.3f}. 양수면 오른쪽 꼬리(큰 값 일부가 평균을 끌어올림), 음수면 왼쪽 꼬리."))
    distract = [c for c in ["spindle_rpm", "operator_years", "tolerance_um", "line_no", "tool_wear_min"] if c != top][:3]
    opts = sorted([top] + distract)
    ch, a = choice([C(o) for o in opts], C(top))
    q.append(dict(points=10, type="choice", text=f"히트맵(전체 데이터, 수치형 컬럼 전체)에서 {C(out)}와 <b>양의 상관계수가 가장 큰</b> 컬럼은?", choices=ch, answer=a,
                  explain=f"{C(top)} ≈ {corr.iloc[0]:.3f}."))
    q.append(dict(points=5, type="number", text=f"전체 데이터로 {C(out)}의 박스차트를 그렸을 때 <b>q3</b>(3사분위수) 값을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                  answer=q3, tol=0.011, explain="박스차트에 마우스를 올리면 q3가 표시된다. 기초정보분석의 q3와 같은 값이다."))
    q.append(dict(points=10, type="number", text=f"데이터 가공 메뉴에서 아래와 같이 결측치를 처리하려 한다. {C('feed_rate')}의 결측치에 채워지는 값을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                  bullets=process_bullets(t["process_ops"], f), answer=round(fr_med, 2), tol=0.0011,
                  explain=f"median 전략은 결측치를 제외한 중앙값({fr_med:.4f})으로 채워 {C('feed_rate_IM')} 컬럼을 만든다."))
    q.append(dict(points=5, type="text", text=f"위 가공에서 {C('material')}의 결측치를 most_frequent로 처리할 때 채워지는 값을 쓰시오.",
                  answer=str(mode_mat), explain=f"최빈값 1위 = {mode_mat}."))
    ch, a = choice(["원본 컬럼을 넣어도 AIDU가 자동으로 결측치를 채우고 학습한다.",
                    "결측치가 있는 원본 컬럼을 입력으로 넣으면 학습 오류가 나므로, 가공으로 만든 _IM 컬럼을 입력으로 써야 한다.",
                    "_IM 컬럼은 학습 입력으로 사용할 수 없다.",
                    "결측치는 딥러닝에서만 문제가 되고 머신러닝에서는 상관없다."],
                   "결측치가 있는 원본 컬럼을 입력으로 넣으면 학습 오류가 나므로, 가공으로 만든 _IM 컬럼을 입력으로 써야 한다.")
    q.append(dict(points=10, type="choice", text=f"가공 후 저장한 {C(fp)}로 학습할 때, Input 컬럼 선택에 대한 설명으로 <b>옳은 것</b>은?", choices=ch, answer=a,
                  explain="가공 데이터에는 원본(결측 포함)과 _IM(결측 없음)이 함께 있다. 원본 컬럼을 같이 선택하면 오류가 난다."))
    q.append(dict(points=5, type="text", text="위 가공 후 [가공데이터 저장]을 누르면 만들어지는 파일 이름을 쓰시오.",
                  answer=fp, accept=[fp.replace(".csv", "")], explain="저장 파일명은 <code>원본이름_processed.csv</code>."))
    ch, a = choice(["Categorical · 분류 · stratifiedkfold", "Numeric · 회귀 · kfold", "Numeric · 분류 · stratifiedkfold", "Categorical · 회귀 · kfold"], "Numeric · 회귀 · kfold")
    q.append(dict(points=5, type="choice", text=f"머신러닝 메뉴에서 Output 컬럼으로 {C(out)}를 선택하면 자동으로 지정되는 <b>데이터 유형 · 문제 유형 · 교차 검증 유형</b>의 조합은?", choices=ch, answer=a,
                  explain="숫자형 출력은 Numeric(회귀), 교차 검증 유형 기본값 kfold. 가공 시간은 연속값이므로 그대로 회귀로 학습한다."))
    ch, a = choice(model_opts, r2_best["model"])
    q.append(dict(points=10, type="choice", text="아래 조건으로 머신러닝 학습을 수행했을 때 <b>R2</b>가 가장 높은 모델은?", bullets=ml_bullets(t, fp), choices=ch, answer=a,
                  explain=f"정렬 기준 R2 1위: {r2_best['model']} ({r2_best['metrics']['R2']:.4f})."))
    q.append(dict(points=10, type="number", text="위 문항에서 R2가 가장 높은 모델의 <b>MAE</b> 값을 결과 표에 나온 그대로(소수 넷째 자리) 쓰시오.",
                  answer=r2_best["metrics"]["MAE"], tol=0.00011, explain=f"{r2_best['model']}의 MAE = {r2_best['metrics']['MAE']:.4f}. MAE는 작을수록 좋다."))
    q.append(dict(points=10, type="number", text=f"아래 조건으로 딥러닝 학습을 수행했다. 결과의 {C('===== machining_min =====')} 아래 <b>r2</b> 값을 소수점 넷째 자리에서 반올림하여 셋째 자리까지 쓰시오.",
                  bullets=dl_bullets(t, fp), answer=dl_r2, tol=0.0011, explain=f"r2 ≈ {dl['metrics']['r2']:.4f}."))
    ch, a = choice(["MAE", "MSE", "RMSE", "R2"], "R2")
    q.append(dict(points=5, type="choice", text="회귀 모델 평가지표 중 <b>값이 클수록(1에 가까울수록) 좋은</b> 지표는?", choices=ch, answer=a,
                  explain="MAE·MSE·RMSE는 오차라 작을수록 좋고, R2(결정계수)는 1에 가까울수록 좋다."))
    return q


def main():
    for n, fn in ((1, r1), (2, r2)):
        qs = fn()
        rng = np.random.default_rng(1000 + n)
        for i, q in enumerate(qs):
            q["id"] = f"q{i + 1}"
            if q["type"] == "choice":
                correct = q["choices"][q["answer"] - 1]
                order = rng.permutation(len(q["choices"]))
                q["choices"] = [q["choices"][j] for j in order]
                q["answer"] = q["choices"].index(correct) + 1
            if isinstance(q.get("answer"), (np.floating, np.integer)):
                q["answer"] = q["answer"].item()
        assert len(qs) == 14
        assert sum(q["points"] for q in qs) == 100
        assert sum(1 for q in qs if q["points"] == 10) == 6
        (ROOT / "rounds" / f"round{n}" / "questions.json").write_text(
            json.dumps({"round": n, "questions": qs}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(n, [(q["id"], q["answer"]) for q in qs])


if __name__ == "__main__":
    main()
