import json
import subprocess
from pathlib import Path
from typing import Any


def run_grader(task_dir: Path, submission_path: Path, oracle_path: Path, task_json_path: Path) -> dict[str, Any]:
    grade_script = task_dir / "grade.py"
    proc = subprocess.run(
        [
            "python3",
            str(grade_script),
            str(submission_path),
            str(oracle_path),
            str(task_json_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {
            "score": 0.0,
            "passed": False,
            "feedback": f"Grader crashed: {proc.stderr.strip()}",
            "details": {},
        }
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {
            "score": 0.0,
            "passed": False,
            "feedback": f"Grader returned invalid JSON: {proc.stdout}",
            "details": {},
        }
