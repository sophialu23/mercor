import json
import base64
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


class SandboxSession:
    def __init__(self, image: str, task_dir: Path, timeout_seconds: int = 600) -> None:
        self.image = image
        self.task_dir = task_dir
        self.timeout_seconds = timeout_seconds
        self.container_id: str | None = None
        self.started_at: float | None = None
        self.working_dir = Path(tempfile.mkdtemp(prefix="mode2_session_"))
        self.task_mount_dir = self.working_dir / "task"

    def start(self) -> None:
        self._prepare_task_mount()
        result = self._run(
            [
                "docker",
                "run",
                "-d",
                "--rm",
                "--network",
                "none",
                "-v",
                f"{self.task_mount_dir}:/task",
                self.image,
            ],
            capture_output=True,
        )
        self.container_id = result.strip()
        if not self.container_id:
            raise RuntimeError("Failed to detect started container id.")
        self.started_at = time.time()
    def _prepare_task_mount(self) -> None:
        self.task_mount_dir.mkdir(parents=True, exist_ok=True)
        for name in ("task.json", "grade.py"):
            src = self.task_dir / name
            if src.exists():
                shutil.copy2(src, self.task_mount_dir / name)
        start_file = self.task_dir / "start.ods"
        oracle_file = self.task_dir / "oracle.ods"
        if start_file.exists() and oracle_file.exists():
            shutil.copy2(start_file, self.task_mount_dir / "spreadsheet.ods")
            shutil.copy2(oracle_file, self.task_mount_dir / "oracle.ods")
            return

        seed_script = self.task_dir / "seed.py"
        if seed_script.exists():
            shutil.copy2(seed_script, self.task_mount_dir / "seed.py")
            proc = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    "none",
                    "-v",
                    f"{self.task_mount_dir}:/task",
                    self.image,
                    "python3",
                    "/task/seed.py",
                ],
                check=False,
                text=True,
                capture_output=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Failed to generate seed artifacts.\nstdout={proc.stdout}\nstderr={proc.stderr}"
                )
            return

        raise RuntimeError(
            f"Task {self.task_dir} must contain either start/oracle ODS files or seed.py"
        )

    def check_timeout(self) -> None:
        if self.started_at is None:
            return
        if time.time() - self.started_at > self.timeout_seconds:
            self.stop()
            raise TimeoutError("Session exceeded max allowed runtime.")

    def call_container_tool(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        self.check_timeout()
        if self.container_id is None:
            raise RuntimeError("No active container.")
        payload = json.dumps(args)
        proc = subprocess.run(
            [
                "docker",
                "exec",
                "-i",
                self.container_id,
                "python3",
                "/opt/mode2/container_tool_runner.py",
                tool_name,
            ],
            input=payload,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Tool `{tool_name}` failed with code {proc.returncode}: {proc.stderr.strip()}"
            )
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Invalid tool response JSON: {proc.stdout}") from exc

    def copy_submission_out(self, destination: Path) -> Path:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.task_mount_dir / "spreadsheet.ods", destination)
        return destination

    def copy_oracle_out(self, destination: Path) -> Path:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.task_mount_dir / "oracle.ods", destination)
        return destination

    def stop(self) -> None:
        if self.container_id:
            subprocess.run(
                ["docker", "stop", self.container_id],
                capture_output=True,
                text=True,
                check=False,
            )
            self.container_id = None
        shutil.rmtree(self.working_dir, ignore_errors=True)

    def open_file(self, path: str = "/task/spreadsheet.ods") -> dict[str, Any]:
        if self.container_id is None:
            raise RuntimeError("No active container.")
        self._run(
            [
                "docker",
                "exec",
                self.container_id,
                "bash",
                "-lc",
                f"DISPLAY=:99 soffice --calc {path} >/tmp/soffice.log 2>&1 &",
            ]
        )
        return {"ok": True, "opened_path": path}

    def take_screenshot(self) -> dict[str, Any]:
        if self.container_id is None:
            raise RuntimeError("No active container.")
        self._run(
            [
                "docker",
                "exec",
                self.container_id,
                "bash",
                "-lc",
                "DISPLAY=:99 scrot /tmp/screen.png",
            ]
        )
        png = self._run_bytes(
            ["docker", "exec", self.container_id, "cat", "/tmp/screen.png"]
        )
        return {"image_base64": base64.b64encode(png).decode("ascii")}

    def click(self, x: int, y: int, button: int = 1, repeat: int = 1) -> dict[str, Any]:
        if self.container_id is None:
            raise RuntimeError("No active container.")
        self._run(
            [
                "docker",
                "exec",
                "-e",
                "DISPLAY=:99",
                self.container_id,
                "xdotool",
                "mousemove",
                str(x),
                str(y),
                "click",
                "--repeat",
                str(repeat),
                str(button),
            ]
        )
        return {"ok": True}

    def type_text(self, text: str) -> dict[str, Any]:
        if self.container_id is None:
            raise RuntimeError("No active container.")
        self._run(
            [
                "docker",
                "exec",
                "-e",
                "DISPLAY=:99",
                self.container_id,
                "xdotool",
                "type",
                "--clearmodifiers",
                text,
            ]
        )
        return {"ok": True}

    def key_press(self, key: str) -> dict[str, Any]:
        if self.container_id is None:
            raise RuntimeError("No active container.")
        self._run(
            [
                "docker",
                "exec",
                "-e",
                "DISPLAY=:99",
                self.container_id,
                "xdotool",
                "key",
                key,
            ]
        )
        return {"ok": True}

    def scroll(self, direction: str) -> dict[str, Any]:
        button = 4 if direction.lower() == "up" else 5
        return self.click(0, 0, button=button, repeat=1)

    def _run(self, cmd: list[str], capture_output: bool = False) -> str:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Command failed: {' '.join(cmd)}\nstdout={proc.stdout}\nstderr={proc.stderr}"
            )
        return proc.stdout if capture_output else ""

    def _run_bytes(self, cmd: list[str]) -> bytes:
        proc = subprocess.run(cmd, capture_output=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Command failed: {' '.join(cmd)}")
        return proc.stdout
