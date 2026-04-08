import io
import json
import re
import signal
import sys
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import pandas as pd

TASK_FILE = Path("/task/task.json")
SPREADSHEET_FILE = Path("/task/spreadsheet.ods")


def a1_to_indexes(cell_ref: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Za-z]+)([1-9][0-9]*)", cell_ref.strip())
    if not match:
        raise ValueError(f"Invalid cell reference: {cell_ref}")
    col_label, row_str = match.groups()
    row_idx = int(row_str) - 1
    col_idx = 0
    for c in col_label.upper():
        col_idx = col_idx * 26 + (ord(c) - ord("A") + 1)
    return row_idx, col_idx - 1


def load_book() -> dict[str, pd.DataFrame]:
    sheets = pd.read_excel(SPREADSHEET_FILE, sheet_name=None, engine="odf")
    return {
        name: df.copy()
        for name, df in sheets.items()
    }


def write_book(book: dict[str, pd.DataFrame]) -> None:
    with pd.ExcelWriter(SPREADSHEET_FILE, engine="odf") as writer:
        for name, df in book.items():
            df.to_excel(writer, sheet_name=name, index=False)


def get_task(_: dict[str, Any]) -> dict[str, Any]:
    return json.loads(TASK_FILE.read_text())


def list_sheets(_: dict[str, Any]) -> dict[str, Any]:
    sheets = list(load_book().keys())
    return {"sheets": sheets}


def read_cell(args: dict[str, Any]) -> dict[str, Any]:
    sheet = args["sheet_name"]
    cell = args["cell_reference"]
    row_idx, col_idx = a1_to_indexes(cell)
    book = load_book()
    df = book[sheet]
    if row_idx >= len(df.index):
        raise ValueError(f"Row index out of range for {cell}")
    if col_idx >= len(df.columns):
        raise ValueError(f"Column index out of range for {cell}")
    value = df.iat[row_idx, col_idx]
    if pd.isna(value):
        value = None
    return {"value": value}


def get_cell_value(args: dict[str, Any]) -> dict[str, Any]:
    return read_cell(args)


def write_cell(args: dict[str, Any]) -> dict[str, Any]:
    sheet = args["sheet_name"]
    cell = args["cell_reference"]
    value = args["value"]
    row_idx, col_idx = a1_to_indexes(cell)
    book = load_book()
    df = book[sheet]
    if row_idx >= len(df.index):
        raise ValueError(f"Row index out of range for {cell}")
    if col_idx >= len(df.columns):
        raise ValueError(f"Column index out of range for {cell}")
    df.iat[row_idx, col_idx] = value
    book[sheet] = df
    write_book(book)
    return {"ok": True}


def get_cell_coordinates(args: dict[str, Any]) -> dict[str, Any]:
    # Approximate Calc grid mapping for default zoom/layout.
    # This helper makes GUI agents substantially more reliable than raw visual guessing.
    cell = args["cell_reference"]
    row_idx, col_idx = a1_to_indexes(cell)
    origin_x = 78
    origin_y = 120
    col_width = 85
    row_height = 22
    return {
        "x": origin_x + col_idx * col_width + col_width // 2,
        "y": origin_y + row_idx * row_height + row_height // 2,
    }


class TimeoutErrorInRunPython(Exception):
    pass


def _alarm_handler(signum: int, frame: Any) -> None:
    raise TimeoutErrorInRunPython("run_python timed out")


def run_python(args: dict[str, Any]) -> dict[str, Any]:
    code = args["code"]
    # Expose only a small useful namespace.
    globals_dict: dict[str, Any] = {
        "__builtins__": __builtins__,
        "pd": pd,
        "SPREADSHEET_FILE": SPREADSHEET_FILE,
        "TASK_FILE": TASK_FILE,
    }
    stdout_buffer = io.StringIO()
    old_handler = signal.signal(signal.SIGALRM, _alarm_handler)
    signal.alarm(12)
    try:
        with redirect_stdout(stdout_buffer):
            # Use a single shared namespace so user-defined functions can
            # reference variables created in the same code block.
            exec(code, globals_dict)
        output = stdout_buffer.getvalue()
        return {"ok": True, "stdout": output}
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)


TOOLS = {
    "get_task": get_task,
    "list_sheets": list_sheets,
    "read_cell": read_cell,
    "get_cell_value": get_cell_value,
    "get_cell_coordinates": get_cell_coordinates,
    "write_cell": write_cell,
    "run_python": run_python,
}


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: container_tool_runner.py <tool_name>")
    tool_name = sys.argv[1]
    raw = sys.stdin.read().strip()
    args = json.loads(raw) if raw else {}
    if tool_name not in TOOLS:
        raise SystemExit(f"Unknown tool: {tool_name}")
    result = TOOLS[tool_name](args)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
