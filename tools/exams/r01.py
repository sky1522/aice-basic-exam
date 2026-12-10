"""CNC 설비 고장 예측 (분류) — 자체 제작 1회."""
import numpy as np
import pandas as pd

from .base import N, C, inject_missing, choice, best, ml_bullets, dl_bullets, process_bullets, pyops  # noqa: F401

INFO = {"label": "자체 1회", "group": "자체 제작", "source": "자체 제작 문항"}
META = {
    "title": "CNC 설비 고장 예측 (분류)",
    "task": "classification",
    "target": "failure",
    "file": "cnc_failure.csv",
    "scenario": "OO정밀의 생산기술팀은 CNC 가공 설비의 센서·운영 데이터를 분석해 설비 고장을 미리 예측하고자 한다. 설비 종류, 생산 라인, 근무조, 주축 회전수, 토크, 공구 마모 시간, 온도, 진동, 절삭유 잔량, 누적 가동 시간, 마지막 정비 후 경과일 등이 수집되었다. 이 데이터로 고장 여부(failure)를 예측하는 AI 모델을 만들어 예방 정비 계획에 활용하려 한다.",
    "columns": [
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
            "spindle_rpm",
            "주축 회전수(rpm)"
        ],
        [
            "torque_nm",
            "토크(N·m)"
        ],
        [
            "tool_wear_min",
            "공구 마모 누적 시간(분)"
        ],
        [
            "air_temp_c",
            "작업장 온도(℃)"
        ],
        [
            "process_temp_c",
            "가공부 온도(℃)"
        ],
        [
            "vibration_mm_s",
            "진동 속도(mm/s)"
        ],
        [
            "coolant_level",
            "절삭유 잔량(%)"
        ],
        [
            "operating_hours",
            "누적 가동 시간(시간)"
        ],
        [
            "maintenance_days",
            "마지막 정비 후 경과일"
        ],
        [
            "failure",
            "고장 여부: 1=고장, 0=정상"
        ]
    ]
}
TRAIN = {
    "process_ops": [
        {
            "type": "impute",
            "col": "torque_nm",
            "strategy": "mean"
        },
        {
            "type": "impute",
            "col": "vibration_mm_s",
            "strategy": "mean"
        },
        {
            "type": "impute",
            "col": "coolant_level",
            "strategy": "mean"
        },
        {
            "type": "impute",
            "col": "machine_type",
            "strategy": "most_frequent"
        }
    ],
    "ml": {
        "out": "failure",
        "dtype": "Categorical",
        "inputs": [
            "machine_type_IM",
            "line_no",
            "shift",
            "spindle_rpm",
            "torque_nm_IM",
            "tool_wear_min",
            "air_temp_c",
            "process_temp_c",
            "vibration_mm_s_IM",
            "coolant_level_IM",
            "operating_hours",
            "maintenance_days"
        ],
        "ratio": 0.8,
        "cv": "stratifiedkfold",
        "folds": 5,
        "imbalance": "없음",
        "outlier": "포함"
    },
    "dl": {
        "out": "failure",
        "outType": "Category",
        "inputs": [
            "machine_type_IM",
            "line_no",
            "shift",
            "spindle_rpm",
            "torque_nm_IM",
            "tool_wear_min",
            "air_temp_c",
            "process_temp_c",
            "vibration_mm_s_IM",
            "coolant_level_IM",
            "operating_hours",
            "maintenance_days"
        ],
        "outCfg": {
            "activation": "softmax",
            "fcLayers": 1,
            "fcSize": 128,
            "dropout": 0.2
        },
        "encoders": {
            "machine_type_IM": "sparse",
            "line_no": "passthrough",
            "shift": "sparse",
            "spindle_rpm": "passthrough",
            "torque_nm_IM": "passthrough",
            "tool_wear_min": "passthrough",
            "air_temp_c": "passthrough",
            "process_temp_c": "passthrough",
            "vibration_mm_s_IM": "passthrough",
            "coolant_level_IM": "passthrough",
            "operating_hours": "passthrough",
            "maintenance_days": "passthrough"
        },
        "epochs": 20,
        "batch": 256,
        "earlyStop": 5,
        "optimizer": "adam",
        "lr": 0.001
    }
}


def gen(seed: int = 20261215) -> pd.DataFrame:
    """CNC 설비 고장 예측 (분류)."""
    rng = np.random.default_rng(seed)
    machine = rng.choice(["A", "B", "C"], size=N, p=[0.5, 0.3, 0.2])
    line = rng.choice([1, 2, 3], size=N, p=[0.4, 0.35, 0.25])
    shift = rng.choice(["day", "night"], size=N, p=[0.6, 0.4])
    rpm = rng.normal(1500, 220, N)
    torque = 40 - 0.018 * (rpm - 1500) + rng.normal(0, 6, N)
    wear = rng.integers(0, 251, N)
    air = rng.normal(25, 2, N)
    proc = air + 10 + rng.normal(0, 1.0, N)
    vib = 2 + 0.008 * wear + rng.normal(0, 0.45, N)
    coolant = rng.uniform(20, 100, N)
    hours = rng.integers(500, 20001, N)
    maint = rng.integers(0, 366, N)

    z = (-5.4 + 0.012 * wear + 0.05 * np.abs(torque - 40) + 0.55 * (vib - 3)
         + 0.004 * maint + 0.6 * (machine == "C") + 0.35 * (shift == "night")
         - 0.012 * (coolant - 60))
    p = 1 / (1 + np.exp(-z))
    failure = (rng.uniform(0, 1, N) < p).astype(int)

    df = pd.DataFrame({
        "machine_type": machine,
        "line_no": line,
        "shift": shift,
        "spindle_rpm": np.round(rpm, 1),
        "torque_nm": np.round(torque, 2),
        "tool_wear_min": wear,
        "air_temp_c": np.round(air, 2),
        "process_temp_c": np.round(proc, 2),
        "vibration_mm_s": np.round(vib, 3),
        "coolant_level": np.round(coolant, 1),
        "operating_hours": hours,
        "maintenance_days": maint,
        "failure": failure,
    })
    # 이상치 1%: 진동 급증, 회전수 급증
    out = rng.choice(N, size=N // 100, replace=False)
    df.loc[out[: len(out) // 2], "vibration_mm_s"] = np.round(rng.uniform(9, 14, len(out) // 2), 3)
    df.loc[out[len(out) // 2:], "spindle_rpm"] = np.round(rng.uniform(2600, 3200, len(out) - len(out) // 2), 1)
    df = df.astype({"machine_type": object, "shift": object})
    return inject_missing(rng, df, {"torque_nm": 0.03, "vibration_mm_s": 0.04,
                                     "machine_type": 0.02, "coolant_level": 0.025})



def questions(c):
    df, meta, t, proc, ml, dl = c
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

