import argparse
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from mode2.host_grader import run_grader
from mode2.session import SandboxSession


def build_server(session: SandboxSession, task_dir: Path) -> FastMCP:
    mcp = FastMCP("spreadsheet-sandbox")
    attempt_closed = {"value": False}

    def _ensure_open() -> None:
        if attempt_closed["value"]:
            raise RuntimeError("Attempt already submitted. Start a new session/container.")

    @mcp.tool()
    def get_task() -> dict[str, Any]:
        _ensure_open()
        return session.call_container_tool("get_task", {})

    @mcp.tool()
    def list_sheets() -> dict[str, Any]:
        _ensure_open()
        return session.call_container_tool("list_sheets", {})

    @mcp.tool()
    def read_cell(sheet_name: str, cell_reference: str) -> dict[str, Any]:
        _ensure_open()
        return session.call_container_tool(
            "read_cell",
            {"sheet_name": sheet_name, "cell_reference": cell_reference},
        )

    @mcp.tool()
    def write_cell(sheet_name: str, cell_reference: str, value: Any) -> dict[str, Any]:
        _ensure_open()
        return session.call_container_tool(
            "write_cell",
            {"sheet_name": sheet_name, "cell_reference": cell_reference, "value": value},
        )

    @mcp.tool()
    def run_python(code: str) -> dict[str, Any]:
        _ensure_open()
        return session.call_container_tool("run_python", {"code": code})

    @mcp.tool()
    def open_file(path: str = "/task/spreadsheet.ods") -> dict[str, Any]:
        _ensure_open()
        return session.open_file(path)

    @mcp.tool()
    def take_screenshot() -> dict[str, Any]:
        _ensure_open()
        return session.take_screenshot()

    @mcp.tool()
    def click(x: int, y: int) -> dict[str, Any]:
        _ensure_open()
        return session.click(x, y, button=1, repeat=1)

    @mcp.tool()
    def double_click(x: int, y: int) -> dict[str, Any]:
        _ensure_open()
        return session.click(x, y, button=1, repeat=2)

    @mcp.tool()
    def type_text(text: str) -> dict[str, Any]:
        _ensure_open()
        return session.type_text(text)

    @mcp.tool()
    def key_press(key: str) -> dict[str, Any]:
        _ensure_open()
        return session.key_press(key)

    @mcp.tool()
    def scroll(direction: str) -> dict[str, Any]:
        _ensure_open()
        return session.scroll(direction)

    @mcp.tool()
    def get_cell_value(sheet_name: str, cell_reference: str) -> dict[str, Any]:
        _ensure_open()
        return session.call_container_tool(
            "get_cell_value",
            {"sheet_name": sheet_name, "cell_reference": cell_reference},
        )

    @mcp.tool()
    def get_cell_coordinates(sheet_name: str, cell_reference: str) -> dict[str, Any]:
        _ensure_open()
        _ = sheet_name
        return session.call_container_tool(
            "get_cell_coordinates",
            {"cell_reference": cell_reference},
        )

    @mcp.tool()
    def submit() -> dict[str, Any]:
        _ensure_open()
        submission_path = session.copy_submission_out(session.working_dir / "submission.ods")
        oracle_path = session.copy_oracle_out(session.working_dir / "oracle.ods")
        result = run_grader(
            task_dir=task_dir,
            submission_path=submission_path,
            oracle_path=oracle_path,
            task_json_path=task_dir / "task.json",
        )
        attempt_closed["value"] = True
        session.stop()
        return result

    return mcp


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True, help="Task folder name under tasks/")
    parser.add_argument("--image", default="mcp-rl-sandbox:latest")
    parser.add_argument("--timeout-seconds", type=int, default=600)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    task_dir = project_root / "tasks" / args.task_id
    if not task_dir.exists():
        raise SystemExit(f"Task not found: {task_dir}")

    session = SandboxSession(
        image=args.image,
        task_dir=task_dir,
        timeout_seconds=args.timeout_seconds,
    )
    session.start()
    mcp = build_server(session, task_dir)

    try:
        mcp.run(transport="stdio")
    finally:
        session.stop()


if __name__ == "__main__":
    main()
