"""회차별 가상 데이터 생성기 (시드 고정, 재현 가능).

python -I tools/gen_data.py  →  rounds/round{1,2}/data.csv, meta.json
"""
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
N = 4000


def _inject_missing(rng, df, cols_ratio):
    for col, ratio in cols_ratio.items():
        idx = rng.choice(len(df), size=int(round(len(df) * ratio)), replace=False)
        df.loc[idx, col] = np.nan
    return df


def gen_round1(seed: int = 20261215) -> pd.DataFrame:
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
    return _inject_missing(rng, df, {"torque_nm": 0.03, "vibration_mm_s": 0.04,
                                     "machine_type": 0.02, "coolant_level": 0.025})


def gen_round2(seed: int = 20261216) -> pd.DataFrame:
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
    df = _inject_missing(rng, df, {"feed_rate": 0.03, "operator_years": 0.04,
                                   "material": 0.02, "diameter_mm": 0.025})
    return df


META = {
    1: {
        "title": "CNC 설비 고장 예측 (분류)",
        "task": "classification",
        "target": "failure",
        "file": "cnc_failure.csv",
        "scenario": "OO정밀의 생산기술팀은 CNC 가공 설비의 센서·운영 데이터를 분석해 설비 고장을 미리 예측하고자 한다. "
                    "설비 종류, 생산 라인, 근무조, 주축 회전수, 토크, 공구 마모 시간, 온도, 진동, 절삭유 잔량, 누적 가동 시간, "
                    "마지막 정비 후 경과일 등이 수집되었다. 이 데이터로 고장 여부(failure)를 예측하는 AI 모델을 만들어 예방 정비 계획에 활용하려 한다.",
        "columns": [
            ["machine_type", "설비 종류: A / B / C"],
            ["line_no", "생산 라인 번호: 1 / 2 / 3"],
            ["shift", "근무조: day / night"],
            ["spindle_rpm", "주축 회전수(rpm)"],
            ["torque_nm", "토크(N·m)"],
            ["tool_wear_min", "공구 마모 누적 시간(분)"],
            ["air_temp_c", "작업장 온도(℃)"],
            ["process_temp_c", "가공부 온도(℃)"],
            ["vibration_mm_s", "진동 속도(mm/s)"],
            ["coolant_level", "절삭유 잔량(%)"],
            ["operating_hours", "누적 가동 시간(시간)"],
            ["maintenance_days", "마지막 정비 후 경과일"],
            ["failure", "고장 여부: 1=고장, 0=정상"],
        ],
    },
    2: {
        "title": "금속 부품 가공 시간 예측 (회귀)",
        "task": "regression",
        "target": "machining_min",
        "file": "part_machining.csv",
        "scenario": "OO금속의 공정관리팀은 주문받은 금속 부품의 가공 시간을 미리 예측해 생산 일정을 세우고자 한다. "
                    "소재, 설비 종류, 라인, 근무조, 부품 길이·지름, 구멍 개수, 공차, 회전수, 이송 속도, 작업자 경력, 공구 마모 시간 데이터가 수집되었다. "
                    "이 데이터로 부품 1개의 가공 시간(machining_min)을 예측하는 AI 모델을 만들려 한다.",
        "columns": [
            ["material", "소재: steel / aluminum / brass / titanium"],
            ["machine_type", "설비 종류: A / B / C"],
            ["line_no", "생산 라인 번호: 1 / 2 / 3"],
            ["shift", "근무조: day / night"],
            ["part_length_mm", "부품 길이(mm)"],
            ["diameter_mm", "부품 지름(mm)"],
            ["hole_count", "구멍 개수"],
            ["tolerance_um", "허용 공차(μm)"],
            ["spindle_rpm", "주축 회전수(rpm)"],
            ["feed_rate", "이송 속도(mm/rev)"],
            ["operator_years", "작업자 경력(년)"],
            ["tool_wear_min", "공구 마모 누적 시간(분)"],
            ["machining_min", "가공 시간(분)"],
        ],
    },
}


def main():
    for n, fn in ((1, gen_round1), (2, gen_round2)):
        df = fn()
        d = ROOT / "rounds" / f"round{n}"
        d.mkdir(parents=True, exist_ok=True)
        df.to_csv(d / "data.csv", index=False, encoding="utf-8", lineterminator="\n")
        meta = dict(META[n], round=n, rows=len(df))
        meta["columns"] = [{"name": a, "desc": b} for a, b in META[n]["columns"]]
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(n, df.shape, df.isna().sum().to_dict())


if __name__ == "__main__":
    main()
