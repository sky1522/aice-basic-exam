"""JS 계산 모듈 검증용 기대값 픽스처 생성."""
import json
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pyops  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "tests" / "fixtures"

OPS = [
    {"type": "impute", "col": "torque_nm", "strategy": "mean"},
    {"type": "impute", "col": "vibration_mm_s", "strategy": "median"},
    {"type": "impute", "col": "machine_type", "strategy": "most_frequent"},
    {"type": "scale", "col": "spindle_rpm", "method": "minmax"},
    {"type": "scale", "col": "air_temp_c", "method": "standard"},
    {"type": "quantile", "col": "coolant_level", "n_quantiles": 10},
    {"type": "encode", "col": "shift", "method": "ordinal"},
]


def clean(o):
    return json.loads(json.dumps(o, allow_nan=True).replace("NaN", "null"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rounds = json.loads((ROOT / "rounds" / "index.json").read_text(encoding="utf-8"))
    for n in [r["r"] for r in rounds]:
        df = pd.read_csv(ROOT / "rounds" / f"round{n}" / "data.csv")
        num = [c for c in df.columns if pyops.is_numeric(df[c])]
        stats = {
            "all": {c: pyops.col_stats(df[c]) for c in df.columns},
            "head1000": {c: pyops.col_stats(df[c].head(1000)) for c in df.columns},
            "corr": pyops.corr_matrix(df, num),
            "box": {c: pyops.box_stats(df[c]) for c in num},
            "dtypes": {c: str(df[c].dtype) for c in df.columns},
            "hist": {c: {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in pyops.histogram(df[c]).items() if k != "n"} for c in num},
        }
        (OUT / f"round{n}_stats.json").write_text(json.dumps(clean(stats), ensure_ascii=False), encoding="utf-8")
        train = json.loads((ROOT / "rounds" / f"round{n}" / "train.json").read_text(encoding="utf-8"))
        proc = pyops.apply_ops(df, train["process_ops"])
        pnum = [c for c in proc.columns if pyops.is_numeric(proc[c])]
        pfx = {"ops": train["process_ops"], "rows": len(proc), "columns": list(proc.columns),
               "stats": {c: pyops.col_stats(proc[c]) for c in proc.columns},
               "box": {c: pyops.box_stats(proc[c]) for c in pnum if proc[c].notna().any()}}
        (OUT / f"round{n}_proc.json").write_text(json.dumps(clean(pfx), ensure_ascii=False), encoding="utf-8")
    df = pd.read_csv(ROOT / "rounds" / "round1" / "data.csv")
    ops = []
    for op in OPS:
        out = pyops.apply_op(df, op)
        new = [c for c in out.columns if c not in df.columns]
        ops.append({"op": op, "new": new,
                    "values": {c: out[c].head(40).tolist() for c in new}})
    for f in ({"type": "filter", "col": "torque_nm", "method": "missing"},
              {"type": "filter", "col": "vibration_mm_s", "method": "iqr"}):
        ops.append({"op": f, "rows": len(pyops.apply_op(df, f))})
    (OUT / "round1_ops.json").write_text(json.dumps(clean(ops), ensure_ascii=False), encoding="utf-8")
    print("fixtures written")


if __name__ == "__main__":
    main()
