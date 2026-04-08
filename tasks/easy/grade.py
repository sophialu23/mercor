import json
import sys

import pandas as pd


def main() -> None:
    submission_path = sys.argv[1]
    oracle_path = sys.argv[2]
    task_json_path = sys.argv[3]

    task = json.loads(open(task_json_path, "r", encoding="utf-8").read())
    tol = float(task.get("tolerance", 0.01))

    sub = pd.read_excel(submission_path, sheet_name="Sheet1", engine="odf")
    ora = pd.read_excel(oracle_path, sheet_name="Sheet1", engine="odf")

    sub_total = pd.to_numeric(sub["Total"], errors="coerce")
    ora_total = pd.to_numeric(ora["Total"], errors="coerce")

    diffs = (sub_total - ora_total).abs()
    pass_mask = diffs <= tol
    passed_rows = int(pass_mask.sum())
    total_rows = int(len(ora_total))
    score = passed_rows / total_rows if total_rows else 0.0

    result = {
        "score": round(score, 4),
        "passed": bool(score == 1.0),
        "feedback": f"Matched {passed_rows}/{total_rows} rows within tolerance {tol}.",
        "details": {"passed_rows": passed_rows, "total_rows": total_rows, "max_abs_error": float(diffs.max())},
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
