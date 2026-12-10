"""금속 부품 가공 시간 예측 (회귀) — 자체 제작 2회."""
import numpy as np
import pandas as pd

from .base import N, C, inject_missing, choice, best, ml_bullets, dl_bullets, process_bullets, pyops  # noqa: F401

INFO = {"label": "자체 2회", "group": "자체 제작", "source": "자체 제작 문항"}
META = {
    "title": "금속 부품 가공 시간 예측 (회귀)",
    "task": "regression",
    "target": "machining_min",
    "file": "part_machining.csv",
    "scenario": "OO금속의 공정관리팀은 주문받은 금속 부품의 가공 시간을 미리 예측해 생산 일정을 세우고자 한다. 소재, 설비 종류, 라인, 근무조, 부품 길이·지름, 구멍 개수, 공차, 회전수, 이송 속도, 작업자 경력, 공구 마모 시간 데이터가 수집되었다. 이 데이터로 부품 1개의 가공 시간(machining_min)을 예측하는 AI 모델을 만들려 한다.",
    "columns": [
        [
            "material",
            "소재: steel / aluminum / brass / titanium"
        ],
        [
            "machine_type",
            "설비 종류: A / B / C"
        ],
        [
            "line_no",
            "생산 라인 번호: 1 / 2 / 3"
        ],
        [
            "shift",
            "근무조: day / night"
        ],
        [
            "part_length_mm",
            "부품 길이(mm)"
        ],
        [
            "diameter_mm",
            "부품 지름(mm)"
        ],
        [
            "hole_count",
            "구멍 개수"
        ],
        [
            "tolerance_um",
            "허용 공차(μm)"
        ],
        [
            "spindle_rpm",
            "주축 회전수(rpm)"
        ],
        [
            "feed_rate",
            "이송 속도(mm/rev)"
        ],
        [
            "operator_years",
            "작업자 경력(년)"
        ],
        [
            "tool_wear_min",
            "공구 마모 누적 시간(분)"
        ],
        [
            "machining_min",
            "가공 시간(분)"
        ]
    ]
}
TRAIN = {
    "process_ops": [
        {
            "type": "impute",
            "col": "feed_rate",
            "strategy": "median"
        },
        {
            "type": "impute",
            "col": "operator_years",
            "strategy": "median"
        },
        {
            "type": "impute",
            "col": "diameter_mm",
            "strategy": "median"
        },
        {
            "type": "impute",
            "col": "material",
            "strategy": "most_frequent"
        }
    ],
    "ml": {
        "out": "machining_min",
        "dtype": "Numeric",
        "inputs": [
            "material_IM",
            "machine_type",
            "line_no",
            "shift",
            "part_length_mm",
            "diameter_mm_IM",
            "hole_count",
            "tolerance_um",
            "spindle_rpm",
            "feed_rate_IM",
            "operator_years_IM",
            "tool_wear_min"
        ],
        "ratio": 0.75,
        "cv": "kfold",
        "folds": 5,
        "imbalance": "없음",
        "outlier": "포함"
    },
    "dl": {
        "out": "machining_min",
        "outType": "Numerical",
        "inputs": [
            "material_IM",
            "machine_type",
            "line_no",
            "shift",
            "part_length_mm",
            "diameter_mm_IM",
            "hole_count",
            "tolerance_um",
            "spindle_rpm",
            "feed_rate_IM",
            "operator_years_IM",
            "tool_wear_min"
        ],
        "outCfg": {
            "activation": "linear",
            "fcLayers": 2,
            "fcSize": 64,
            "dropout": 0.1
        },
        "encoders": {
            "material_IM": "sparse",
            "machine_type": "sparse",
            "line_no": "passthrough",
            "shift": "sparse",
            "part_length_mm": "passthrough",
            "diameter_mm_IM": "passthrough",
            "hole_count": "passthrough",
            "tolerance_um": "passthrough",
            "spindle_rpm": "passthrough",
            "feed_rate_IM": "passthrough",
            "operator_years_IM": "passthrough",
            "tool_wear_min": "passthrough"
        },
        "epochs": 30,
        "batch": 128,
        "earlyStop": 5,
        "optimizer": "adam",
        "lr": 0.001
    }
}


def gen(seed: int = 20261216) -> pd.DataFrame:
    """금속 부품 가공 시간 예측 (회귀)."""
    rng = np.random.default_rng(seed)
    material = rng.choice(["steel", "aluminum", "brass", "titanium"], size=N, p=[0.4, 0.3, 0.15, 0.15])
    machine = rng.choice(["A", "B", "C"], size=N, p=[0.45, 0.35, 0.2])
    line = rng.choice([1, 2, 3], size=N, p=[0.4, 0.35, 0.25])
    shift = rng.choice(["day", "night"], size=N, p=[0.6, 0.4])
    length = rng.uniform(20, 300, N)
    diam = rng.uniform(5, 80, N)
    holes = rng.integers(0, 13, N)
    tol = rng.choice([5, 10, 20, 50], size=N, p=[0.15, 0.3, 0.35, 0.2])
    rpm = rng.normal(2400, 350, N)
    feed = rng.uniform(0.05, 0.4, N)
    exp_years = rng.integers(0, 26, N)
    wear = rng.integers(0, 301, N)
    mat_f = pd.Series(material).map({"titanium": 1.8, "steel": 1.3, "brass": 0.9, "aluminum": 0.7}).to_numpy()
    mach_f = pd.Series(machine).map({"A": 1.0, "B": 1.1, "C": 0.9}).to_numpy()

    t = (4 + mat_f * mach_f * (length * diam / 900) * (0.2 / feed) ** 0.6
         + 1.4 * holes + 40 / tol - 0.18 * exp_years + 0.012 * wear
         - 0.0015 * (rpm - 2400) + 0.8 * (shift == "night") + rng.normal(0, 2.2, N))
    t = np.clip(t, 1.5, None)

    df = pd.DataFrame({
        "material": material,
        "machine_type": machine,
        "line_no": line,
        "shift": shift,
        "part_length_mm": np.round(length, 1),
        "diameter_mm": np.round(diam, 1),
        "hole_count": holes,
        "tolerance_um": tol,
        "spindle_rpm": np.round(rpm, 1),
        "feed_rate": np.round(feed, 3),
        "operator_years": exp_years,
        "tool_wear_min": wear,
        "machining_min": np.round(t, 2),
    })
    out = rng.choice(N, size=N // 100, replace=False)
    df.loc[out, "machining_min"] = np.round(df.loc[out, "machining_min"] * rng.uniform(2.5, 3.5, len(out)), 2)
    df = df.astype({"material": object, "machine_type": object, "shift": object})
    df = inject_missing(rng, df, {"feed_rate": 0.03, "operator_years": 0.04,
                                   "material": 0.02, "diameter_mm": 0.025})
    return df



def questions(c):
    df, meta, t, proc, ml, dl = c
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

