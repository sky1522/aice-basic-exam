import sys, pathlib
import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
import pyops  # noqa: E402


def df():
    return pd.DataFrame({"x": [1.0, np.nan, 3.0, 4.0, 100.0], "c": ["a", "b", None, "b", "a"]})


def test_impute_mean_creates_IM():
    out = pyops.apply_op(df(), {"type": "impute", "col": "x", "strategy": "mean"})
    assert "x" in out and out["x"].isna().sum() == 1
    assert out["x_IM"].isna().sum() == 0
    assert out["x_IM"][1] == np.mean([1, 3, 4, 100])


def test_most_frequent_tie_takes_smallest():
    out = pyops.apply_op(df(), {"type": "impute", "col": "c", "strategy": "most_frequent"})
    assert out["c_IM"][2] == "a"


def test_reapply_overwrites():
    op = {"type": "impute", "col": "x", "strategy": "median"}
    once = pyops.apply_op(df(), op)
    twice = pyops.apply_op(once, op)
    assert list(once.columns) == list(twice.columns)


def test_box_fence_clamped():
    s = pd.Series([1.0, 2, 3, 4, 5, 6, 7, 8, 9, 100, np.nan])
    b = pyops.box_stats(s)
    assert (b["q1"], b["q3"]) == (3.0, 8.0)
    assert b["upperfence"] == 9.0 and b["max"] == 100.0 and b["lowerfence"] == 1.0


def test_box_quartile_matches_plotly():
    # Plotly.js Lib.interp: 위치 = p*n - 0.5 (numpy 기본 (n-1)*p 와 다름)
    b = pyops.box_stats(pd.Series([1.0, 3.0, 4.0, 100.0]))
    assert (b["q1"], b["median"], b["q3"]) == (2.0, 3.5, 52.0)


def test_box_fence_includes_boundary_value():
    # 수학적으로 Q3+1.5*IQR과 같은 값은 부동소수 오차가 있어도 수염 안에 포함
    v = pd.Series([0.1 * i for i in range(1, 9)] + [1.6])
    b = pyops.box_stats(v)
    fence = b["q3"] + 1.5 * (b["q3"] - b["q1"])
    assert b["upperfence"] <= fence + 1e-9


def test_signature_order():
    assert pyops.ops_signature([]) == "raw"
    a = {"type": "impute", "col": "x", "strategy": "mean"}
    b = {"type": "scale", "col": "x", "method": "minmax"}
    assert pyops.ops_signature([a, b]) == "impute:x:mean|scale:x:minmax"


def test_stats_size_includes_missing():
    s = pyops.col_stats(df()["x"])
    assert s["size"] == 5 and s["missing"] == 1 and s["missing_pct"] == 20.0
