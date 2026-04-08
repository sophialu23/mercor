import json
import sys

import pandas as pd


def main() -> None:
    submission_path = sys.argv[1]
    oracle_path = sys.argv[2]
    task_json_path = sys.argv[3]

    task = json.loads(open(task_json_path, "r", encoding="utf-8").read())
    tol = float(task.get("tolerance", 0.01))

    sub = pd.read_excel(submission_path, sheet_name="Applicants", engine="odf")
    ora = pd.read_excel(oracle_path, sheet_name="Applicants", engine="odf")

    static_cols = ["Name", "CreditScore", "IncomeScore", "StabilityScore"]
    immutable_ok = sub[static_cols].equals(ora[static_cols])

    sub_score = pd.to_numeric(sub["FinalScore"], errors="coerce")
    ora_score = pd.to_numeric(ora["FinalScore"], errors="coerce")
    diffs = (sub_score - ora_score).abs()
    match_mask = diffs <= tol

    content_score = float(match_mask.mean()) if len(match_mask) else 0.0
    score = content_score if immutable_ok else max(0.0, content_score - 0.25)

    result = {
        "score": round(score, 4),
        "passed": bool(score == 1.0 and immutable_ok),
        "feedback": (
            f"FinalScore matched {int(match_mask.sum())}/{len(match_mask)} rows; "
            f"immutable columns preserved={immutable_ok}."
        ),
        "details": {
            "immutable_columns_ok": immutable_ok,
            "max_abs_error": float(diffs.max()),
        },
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
