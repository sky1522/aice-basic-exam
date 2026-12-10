"""교재 실전형 B-4 — 부동산 월세 (회귀). 이패스 교재 실전 모의고사 4회의 출제 구조를 따라 자체 데이터로 재구성."""
import numpy as np
import pandas as pd

from .base import (C, inject_missing, process_bullets, ml_bullets, dl_bullets, pyops, best, op_line,  # noqa: F401
                   q_num, q_choice, q_text, hist_q, st_basic, st_box, st_dist, st_heat, st_proc, st_ml, st_dl)

INFO = {"label": "교재 B · 4회", "group": "교재 실전형 B",
        "source": "이패스 AICE BASIC 교재 실전 모의고사 4회 유형 재구성 · 데이터와 문장은 자체 제작"}
FILE = "housing_rent.csv"
OUT = "monthly_rent_10k"
META = {
    "title": "부동산 월세 예측 (회귀)", "task": "regression", "target": OUT, "file": FILE,
    "scenario": "부동산 중개 플랫폼이 매물의 위치·건물 특성으로 적정 월세(만원)를 추천하려 한다. "
                "지역, 건물 유형, 면적, 층, 준공연도, 주차, 주변 환경, 역세권 여부로 월세를 예측하는 모델을 만든다.",
    "columns": [
        ["region", "지역(서울/경기/인천/부산/대구/대전)"], ["building_type", "건물 유형(빌라/오피스텔/아파트/단독주택)"],
        ["area_m2", "전용면적(㎡)"], ["supply_area_m2", "공급면적(㎡, 공용 부분 포함)"], ["floor", "층수"],
        ["build_year", "준공연도"], ["parking_cnt", "세대당 주차 대수(0~4)"], ["env_score", "주변 환경 점수(0~100)"],
        ["near_subway", "역세권 여부(Y/N)"], ["monthly_rent_10k", "월세(만원) — 타깃"],
    ],
}
BT = ["빌라", "오피스텔", "아파트", "단독주택"]
OH = [f"building_type_{b}" for b in sorted(BT)]
OPS = [{"type": "drop", "col": "supply_area_m2"},
       {"type": "impute", "col": "near_subway", "strategy": "constant", "fill": "N"},
       {"type": "impute", "col": "env_score", "strategy": "median"},
       {"type": "drop", "col": "floor"},
       {"type": "encode", "col": "building_type", "method": "onehot"},
       {"type": "drop", "col": "building_type"}]
INPUTS = ["region", "area_m2", "build_year", "env_score_IM", "near_subway_IM"] + OH
CATS = ["region", "near_subway_IM"]
TRAIN = {
    "process_ops": OPS,
    "ml": {"out": OUT, "dtype": "Numeric", "inputs": INPUTS, "ratio": 0.75, "cv": "kfold", "folds": 5,
           "imbalance": "없음", "outlier": "포함"},
    "dl": {"out": OUT, "outType": "Numerical", "inputs": INPUTS,
           "outCfg": {"activation": "linear", "fcLayers": 3, "fcSize": 128, "dropout": 0.2},
           "encoders": {c: ("sparse" if c in CATS else "passthrough") for c in INPUTS},
           "epochs": 10, "batch": 32, "earlyStop": 5, "optimizer": "adam", "lr": 0.001},
}


def gen(seed: int = 3401) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = 6500
    region = rng.choice(["서울", "경기", "인천", "부산", "대구", "대전"], n, p=[0.28, 0.27, 0.12, 0.13, 0.11, 0.09])
    bt = rng.choice(BT, n, p=[0.32, 0.25, 0.30, 0.13])
    s = pd.Series(bt)
    mu = s.map({"빌라": 52, "오피스텔": 28, "아파트": 78, "단독주택": 95}).to_numpy()
    sd = s.map({"빌라": 12, "오피스텔": 7, "아파트": 17, "단독주택": 24}).to_numpy()
    area = np.round(np.clip(rng.normal(mu, sd), 14, 200), 1)
    ratio = s.map({"빌라": 1.25, "오피스텔": 1.45, "아파트": 1.30, "단독주택": 1.15}).to_numpy()
    supply = np.round(area * ratio + rng.normal(0, 12, n), 1)
    fmax = s.map({"빌라": 5, "오피스텔": 20, "아파트": 25, "단독주택": 3}).to_numpy()
    floor = (rng.random(n) * fmax).astype(int) + 1
    year = np.clip(np.round(rng.normal(2006, 10, n)), 1985, 2024).astype(int)
    p_new = pd.Series(region).map({"서울": 0.30, "경기": 0.16, "인천": 0.14, "부산": 0.12, "대구": 0.12, "대전": 0.10}).to_numpy()
    new = rng.random(n) < p_new
    year[new] = rng.integers(2018, 2025, new.sum())
    pk_mu = s.map({"빌라": 0.7, "오피스텔": 0.6, "아파트": 1.4, "단독주택": 1.2}).to_numpy()
    parking = np.clip(rng.poisson(pk_mu), 0, 4).astype(float)
    r_env = pd.Series(region).map({"서울": 3, "경기": 2, "인천": 0, "부산": 1, "대구": -1, "대전": 0}).to_numpy()
    env = rng.normal(50 + r_env, 16, n)
    env = np.round(np.clip(np.where(env < 4, 4 + rng.random(n) * 8, env), 4, 100), 1)
    py = pd.Series(region).map({"서울": 0.75, "경기": 0.55, "인천": 0.5, "부산": 0.5, "대구": 0.45, "대전": 0.45}).to_numpy()
    near = np.where(rng.random(n) < py, "Y", "N")
    r_b = pd.Series(region).map({"서울": 85, "경기": 45, "인천": 30, "부산": 30, "대구": 22, "대전": 18}).to_numpy()
    t_b = s.map({"빌라": 0, "오피스텔": 12, "아파트": 18, "단독주택": -12}).to_numpy()
    rent = (10 + r_b + 2.2 * area + t_b + (year - 2000) * 1.1 + (near == "Y") * 18 + env * 0.3 + parking * 4
            + rng.normal(0, 38, n))
    rent = np.clip(np.round(rent), 30, None).astype(int)
    df = pd.DataFrame({"region": region, "building_type": bt, "area_m2": area, "supply_area_m2": supply, "floor": floor,
                       "build_year": year, "parking_cnt": parking, "env_score": env, "near_subway": near, OUT: rent})
    # 대구 단독주택 한 곳: 환경 점수가 극단적으로 낮은 매물 (박스차트 최저 이상치)
    idx = df.index[(df["region"] == "대구") & (df["building_type"] == "단독주택")][0]
    df.loc[idx, "env_score"] = 0.4
    df = inject_missing(rng, df, {"parking_cnt": 0.0246, "env_score": 0.0187, "near_subway": 0.0154})
    assert df["env_score"].isna()[idx] == False  # noqa: E712
    return df


def questions(c):
    df, meta, t, proc, ml, dl = c
    fp = FILE.replace(".csv", "_processed.csv")
    q = []
    # 1 문제 유형
    q.append(q_choice(5, f"이 데이터로 {C(OUT)}를 예측하는 문제는 어떤 유형의 머신러닝 문제인가?",
                      ["분류", "회귀", "군집", "연관규칙"], "회귀", "문제 이해", keep_order=True,
                      explain="월세는 연속된 금액(숫자)이므로 회귀다. 군집·연관규칙은 정답(타깃) 없이 패턴을 찾는 비지도 학습이다."))
    # 2 결측 변수 개수
    miss = {k: int(v) for k, v in df.isna().sum().items() if v}
    q.append(q_num(5, "결측값이 하나라도 있는 변수는 모두 몇 개인가? (범주형 포함)", len(miss), 0, "기초정보분석",
                   explain="missing > 0: " + ", ".join(f"{k}({v}개)" for k, v in miss.items()) + " — 범주형 near_subway도 센다.",
                   steps=["데이터 분석 › 기초정보분석 → 전체 컬럼 선택, 데이터 범위 = 전체 행 수 → [분석하기]",
                          "각 카드의 <b>missing</b>이 0보다 큰 변수를 센다"]))
    # 3 2023년 준공 매물의 지역별 건수 (분포차트 + Hue)
    hb = pyops.histogram(df["build_year"], df["region"])
    assert hb["width"] == 1
    i = int(2023 - hb["start"])
    cnt = {k: int(v[i]) for k, v in hb["by"].items()}
    reg = max(cnt, key=cnt.get)
    srt = sorted(cnt.values())
    assert srt[-1] > srt[-2], cnt
    k = cnt[reg]
    q.append(q_text(5, f"분포차트(X={C('build_year')}, Hue={C('region')})에서 <b>2023년 준공</b> 매물이 가장 많은 지역과 그 매물 수를 쓰시오. (예: 부산, 12)",
                    f"{reg}, {k}", "데이터 시각화", accept=[f"{reg} {k}", f"{reg},{k}개", f"{reg}, {k}개"],
                    explain="2023 이상 2024 미만 막대의 지역별 count: " + ", ".join(f"{a} {b}" for a, b in sorted(cnt.items(), key=lambda kv: -kv[1]))
                            + f" → {reg}, {k}. 구간 폭이 1이라 막대 하나가 준공연도 하나다.",
                    steps=st_dist(FILE, "build_year", hue="region") + ["2023 막대에서 지역별 count 비교"]))
    # 4 타깃 중앙값
    med = pyops.col_stats(df[OUT])["median"]
    q.append(q_num(5, f"{C(OUT)}의 <b>중앙값(median)</b>을 쓰시오. (소수점이 있으면 소수점 셋째 자리에서 반올림하여 둘째 자리까지)", med, 2, "기초정보분석",
                   explain=f"median = {med:g} (mean {df[OUT].mean():.2f}과 다르다).", steps=st_basic(FILE, OUT, "median")))
    # 5 히트맵: 타깃과 양의 상관 최대
    num = [x for x in df.columns if pyops.is_numeric(df[x])]
    corr = df[num].corr()[OUT].drop(OUT)
    opts = ["area_m2", "build_year", "parking_cnt", "region"]
    top = corr.idxmax()
    assert top == "area_m2" and corr.drop(top).max() < corr[top] - 0.03, corr
    q.append(q_choice(5, f"히트맵(전체 데이터, 수치형 컬럼 전체)에서 {C(OUT)}와 <b>양(+)의 상관계수가 가장 큰</b> 변수는?",
                      [C(o) for o in opts], C(top), "데이터 시각화",
                      explain=f"{OUT}과의 상관계수: " + ", ".join(f"{o} {corr[o]:+.3f}" for o in corr.sort_values(ascending=False).index)
                              + ". region은 범주형이라 히트맵에 없다.", steps=st_heat(FILE)))
    # 6 박스 2중 조건 (10)
    g = df[(df["region"] == "경기") & (df["building_type"] == "아파트")][OUT]
    b = pyops.box_stats(g)
    q.append(q_num(10, f"박스차트에서 Y={C(OUT)}, X={C('region')}, Hue={C('building_type')}로 놓았을 때 <b>경기 지역의 아파트</b> 월세 중앙값을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                   b["median"], 2, "데이터 시각화",
                   explain=f"경기 × 아파트 상자({len(g)}건)의 median = {b['median']:g}. 경기 전체 median({df.loc[df['region'] == '경기', OUT].median():g})과 다르다.",
                   steps=st_box(FILE, OUT, "region", "building_type", item="median") + ["X=경기 위치의 '아파트' 색 상자 확인"]))
    # 7 분포차트 Hue=Y 최빈 막대 건수
    q.append(hist_q(5, df["area_m2"], f"분포차트(X={C('area_m2')}, Hue={C('near_subway')})에서 <b>near_subway=Y</b> 매물만 보았을 때 가장 높은 막대의 건수(count)를 쓰시오.",
                    "데이터 시각화", groups=df["near_subway"], key="Y", ask="count",
                    steps=st_dist(FILE, "area_m2", hue="near_subway")))
    # 8 산점도 해석
    r = df["area_m2"].corr(df["env_score"])
    assert abs(r) < 0.05
    opts8 = ["뚜렷한 양(+)의 선형 관계", "뚜렷한 음(−)의 선형 관계", "선형 상관관계가 거의 없음", "U자형 비선형 관계"]
    q.append(q_choice(5, f"산점도로 {C('area_m2')}와 {C('env_score')}의 관계를 보았을 때 가장 알맞은 설명은?",
                      opts8, opts8[2], "데이터 시각화", keep_order=True,
                      explain=f"점들이 방향 없이 흩어져 있고 상관계수도 {r:+.3f}로 0에 가깝다 → 선형 상관관계가 거의 없다.",
                      steps=["데이터 분석 › 시각화 분석 → 시각화 유형 <b>산점도</b>, 데이터 범위 = 전체 행 수",
                             f"컬럼 {C('area_m2')}, {C('env_score')} 선택 → [분석하기] → 점의 흩어진 방향 확인"]))
    # 9 다중공선성 → 삭제 (10)
    inp = [x for x in num if x != OUT]
    cm = df[inp].corr().abs()
    pairs = [(a, b2, cm.loc[a, b2]) for ii, a in enumerate(inp) for b2 in inp[ii + 1:] if cm.loc[a, b2] >= 0.9]
    assert len(pairs) == 1, pairs
    a, b2, rr = pairs[0]
    drop = a if corr[a] < corr[b2] else b2
    keep = b2 if drop == a else a
    assert drop == OPS[0]["col"]
    second = cm.where(~np.eye(len(inp), dtype=bool)).stack().sort_values(ascending=False)
    q.append(q_choice(10, f"히트맵에서 <b>입력 변수끼리</b> 상관계수가 0.9 이상인 쌍을 찾아, 다중공선성을 줄이기 위해 그중 <b>타깃과의 상관이 더 낮은</b> 변수를 삭제하려 한다. 삭제할 변수는?",
                      [C(x) for x in ["area_m2", "supply_area_m2", "floor", "build_year"]], C(drop), "데이터 가공",
                      explain=f"입력 변수 쌍 중 {a}–{b2}의 상관계수가 {rr:.3f}로 유일하게 0.9 이상이다(다음으로 큰 쌍은 {second.iloc[2]:.3f}). "
                              f"타깃과의 상관: {keep} {corr[keep]:+.3f}, {drop} {corr[drop]:+.3f} → 정보가 겹치는 둘 중 {drop}를 삭제한다. "
                              "다중공선성은 '입력 변수끼리' 강하게 얽힌 것이지 타깃과의 상관이 높은 것이 아니다.",
                      steps=st_heat(FILE) + ["입력 변수끼리의 칸에서 0.9 이상인 쌍 찾기", f"데이터 가공 → {op_line(OPS[0])}"]))
    # 10 박스 최저 이상치의 지역·유형
    rows = []
    for (rg, bt), s in df.groupby(["region", "building_type"])["env_score"]:
        bs = pyops.box_stats(s)
        low = s[s < bs["lowerfence"]]
        if len(low):
            rows.append((float(low.min()), rg, bt))
    rows.sort()
    assert rows[0][0] < rows[1][0] - 1, rows[:3]
    ans = f"{rows[0][1]} · {rows[0][2]}"
    decoys = [f"{x[1]} · {x[2]}" for x in rows[1:]]
    decoys = list(dict.fromkeys(d for d in decoys if d != ans))[:3]
    q.append(q_choice(5, f"박스차트(Y={C('env_score')}, X={C('region')}, Hue={C('building_type')})에서 아래쪽 이상치 중 <b>가장 작은 값</b>을 가진 매물의 지역과 건물 유형은?",
                      [ans] + decoys, ans, "데이터 시각화",
                      explain=f"맨 아래 점은 {rows[0][1]} × {rows[0][2]} 상자의 env_score = {rows[0][0]:g}. 그다음 낮은 이상치: "
                              + ", ".join(f"{x[1]}·{x[2]} {x[0]:g}" for x in rows[1:4]) + ".",
                      steps=st_box(FILE, "env_score", "region", "building_type", item="min") + ["가장 아래에 찍힌 점의 툴팁에서 그룹 확인"]))
    # 11 constant 대체 → N 비율
    p2 = pyops.apply_ops(df, OPS[:2])
    tops = {x[0]: x for x in pyops.top5(p2["near_subway_IM"])}
    n0 = int((df["near_subway"] == "N").sum())
    q.append(q_num(5, f"데이터 가공에서 아래처럼 처리했다. 새로 생긴 {C('near_subway_IM')}에서 <b>N의 비율(%)</b>을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                   tops["N"][2], 2, "데이터 가공", bullets=[op_line(o) for o in OPS[:2]],
                   explain=f"결측 {miss['near_subway']}개가 모두 N으로 채워진다: ({n0} + {miss['near_subway']}) / {len(df)} × 100 ≈ {tops['N'][2]:.4f}%. "
                           f"원본 near_subway의 N 비율({n0 / len(df) * 100:.2f}%)과 다르다.",
                   steps=st_proc(FILE, OPS[:2])[:-1] + [f"기초정보분석 → {C('near_subway_IM')} 최빈값 표에서 N의 비율"]))
    # 12 median 대체 → Q1
    p3 = pyops.apply_ops(df, OPS[:3])
    q1n, q1o = pyops.col_stats(p3["env_score_IM"])["q1"], pyops.col_stats(df["env_score"])["q1"]
    q.append(q_num(5, f"이어서 {C('env_score')}의 결측을 <b>median</b>으로 대체했다. {C('env_score_IM')}의 <b>Q1</b>을 소수점 셋째 자리에서 반올림하여 둘째 자리까지 쓰시오.",
                   q1n, 2, "데이터 가공", bullets=[op_line(OPS[2])],
                   explain=f"중앙값({pyops.col_stats(df['env_score'])['median']:g})이 결측 개수만큼 늘어나 분위수가 가운데로 당겨진다: 원본 q1 {q1o:.4f} → 대체 후 q1 {q1n:.4f}.",
                   steps=[op_line(OPS[2]), f"기초정보분석 → {C('env_score_IM')}의 q1"]))
    # 13 누적 컬럼 수 (10)
    q.append(q_num(10, f"이어서 아래 작업을 하고 [가공데이터 저장]했다. 저장된 {C(fp)}의 <b>전체 컬럼 수</b>는? (앞 문항의 가공 결과를 모두 포함)",
                   len(proc.columns), 0, "데이터 가공", bullets=[op_line(o) for o in OPS[3:]],
                   explain=f"원본 {len(df.columns)}개 → supply_area_m2 삭제 −1 → near_subway_IM·env_score_IM +2 → floor 삭제 −1 → "
                           f"building_type 원-핫 +{len(OH)} → building_type 삭제 −1 = {len(proc.columns)}개. "
                           f"(원본 컬럼은 _IM이 생겨도 남아 있으므로 빼지 않는다)",
                   steps=st_proc(FILE, OPS) + [f"기초정보분석 → {C(fp)}의 <b>num_of_var</b>"]))
    # 14 ML RMSE (10)
    picks = ["lr", "dt", "rf"]
    rws = [x for x in ml["rows"] if x["index"] in picks]
    bst = best(rws, "RMSE", lower=True)
    mae_b = best(rws, "MAE", lower=True)
    bl = ml_bullets(t, fp)
    bl[2] = bl[2].replace("(나머지", f"({C('parking_cnt')}는 결측을 처리하지 않았으므로 제외, 나머지")
    q.append(q_choice(10, "아래 조건으로 머신러닝 학습을 했을 때, 다음 세 모델 중 <b>RMSE</b>가 가장 좋은 모델은?",
                      [x["model"] for x in rws], bst["model"], "머신러닝", bullets=bl,
                      explain="RMSE는 오차 지표라 <b>작을수록</b> 좋다. RMSE: " + ", ".join(f"{x['model']} {x['metrics']['RMSE']:.4f}" for x in rws)
                              + f". 기본 정렬은 MAE(1위 {mae_b['model']})이고, 학습 데이터 비율 0.75·교차 검증 kfold를 지시대로 바꿔야 같은 결과가 나온다. "
                              "결측이 남은 parking_cnt를 넣으면 학습이 되지 않는다.",
                      steps=st_ml(fp, OUT, "RMSE") + ["학습 데이터 비율 <b>0.75</b>, 교차 검증 유형 kfold, fold 수 <b>5</b>"]))
    # 15 DL loss (10)
    loss = dl["metrics"]["loss"]
    q.append(q_num(10, "가공 데이터로 아래 조건의 딥러닝 학습을 했다. 결과 리포트의 <b>loss</b> 값을 소수점 다섯째 자리에서 반올림하여 넷째 자리까지 쓰시오.",
                   loss, 4, "딥러닝", bullets=dl_bullets(t, fp),
                   explain=f"회귀에서 loss는 MSE(평균제곱오차)다: loss ≈ {loss:.4f} (MAE {dl['metrics']['mean_absolute_error']:.4f}, r2 {dl['metrics']['r2']:.4f}). "
                           "Output 컬럼의 활성함수는 linear, 범주형 Input(region, near_subway_IM)의 인코더는 sparse로 바꾼다.",
                   steps=st_dl(fp, OUT, ["Output 데이터 유형 <b>Numerical</b>, Output 활성함수 <b>linear</b>, FC 레이어 수 3, 크기 128, 드롭아웃 0.2",
                                         "범주형 Input 2개의 인코더 <b>sparse</b>", "Epochs 10, Batch Size 32"])))
    return q
