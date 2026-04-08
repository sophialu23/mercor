import subprocess
import tempfile
from pathlib import Path


def generate_one(task_dir: Path, image: str) -> None:
    seed_path = task_dir / "seed.py"
    if not seed_path.exists():
        return

    with tempfile.TemporaryDirectory(prefix=f"taskgen_{task_dir.name}_") as tmp:
        tmp_path = Path(tmp)
        subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "-v",
                f"{task_dir}:/seed",
                "-v",
                f"{tmp_path}:/task",
                image,
                "bash",
                "-lc",
                (
                    "cp /seed/seed.py /task/seed.py && "
                    "python3 /task/seed.py && "
                    "cp /task/spreadsheet.ods /seed/start.ods && "
                    "cp /task/oracle.ods /seed/oracle.ods"
                ),
            ],
            check=True,
            text=True,
            capture_output=True,
        )
        if not (task_dir / "start.ods").exists() or not (task_dir / "oracle.ods").exists():
            raise RuntimeError(f"Seed did not generate expected files for task {task_dir.name}")


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    tasks_root = project_root / "tasks"
    image = "mcp-rl-sandbox:latest"
    for task_dir in sorted(p for p in tasks_root.iterdir() if p.is_dir()):
        generate_one(task_dir, image)
        print(f"Generated artifacts for {task_dir.name}")


if __name__ == "__main__":
    main()
