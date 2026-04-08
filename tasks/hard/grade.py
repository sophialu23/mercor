import json
import sys

import pandas as pd


def main() -> None:
    submission_path = sys.argv[1]
    oracle_path = sys.argv[2]
    task_json_path = sys.argv[3]
    _ = task_json_path

    sub_cf = pd.read_excel(submission_path, sheet_name="Cashflows", engine="odf")
    ora_cf = pd.read_excel(oracle_path, sheet_name="Cashflows", engine="odf")
    sub_curve = pd.read_excel(submission_path, sheet_name="Curve", engine="odf")
    ora_curve = pd.read_excel(oracle_path, sheet_name="Curve", engine="odf")

    curve_unchanged = sub_curve.equals(ora_curve)

    sub_reserve = pd.to_numeric(sub_cf["Reserve"], errors="coerce")
    ora_reserve = pd.to_numeric(ora_cf["Reserve"], errors="coerce")
    diffs = (sub_reserve - ora_reserve).abs()
    tol = 0.01
    matches = diffs <= tol
    base_score = float(matches.mean()) if len(matches) else 0.0
    score = base_score if curve_unchanged else max(0.0, base_score - 0.3)

    result = {
        "score": round(score, 4),
        "passed": bool(score == 1.0 and curve_unchanged),
        "feedback": (
            f"Reserve matched {int(matches.sum())}/{len(matches)} rows at tol={tol}; "
            f"Curve preserved={curve_unchanged}."
        ),
        "details": {
            "curve_unchanged": curve_unchanged,
            "max_abs_error": float(diffs.max()),
        },
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
