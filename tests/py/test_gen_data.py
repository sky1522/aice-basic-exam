import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
import gen_data  # noqa: E402


def _common(df, target):
    assert len(df) == 4000
    assert 13 <= df.shape[1] <= 15
    miss = df.drop(columns=[target]).isna().mean()
    missing_cols = miss[miss > 0]
    assert len(missing_cols) >= 3
    assert ((missing_cols >= 0.02) & (missing_cols <= 0.05)).all()
    assert df[target].isna().sum() == 0
    assert set(df["line_no"].unique()) == {1, 2, 3}
    assert str(df["line_no"].dtype).startswith("int")
    assert (df.dtypes == object).sum() >= 2


def test_round1_shape():
    df = gen_data.gen_round1()
    _common(df, "failure")
    assert set(df["failure"].unique()) == {0, 1}
    assert abs(df["failure"].mean() - 0.12) <= 0.03


def test_round2_shape():
    df = gen_data.gen_round2()
    _common(df, "machining_min")
    assert (df["machining_min"] > 0).all()


def test_deterministic():
    assert gen_data.gen_round1().equals(gen_data.gen_round1())
    assert gen_data.gen_round2().equals(gen_data.gen_round2())
