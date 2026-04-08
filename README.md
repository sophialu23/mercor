# MCP Sandbox RL Environment (Mode 1 + Mode 2)

This project implements a spreadsheet RL sandbox with both interaction styles:

- **Mode 1 (GUI/computer-use):** screenshot + mouse/keyboard tools over virtual display
- **Mode 2 (programmatic/tool-use):** direct sheet operations + `run_python`
- all spreadsheet operations execute inside an isolated Docker container
- each attempt gets a fresh sandbox
- `submit` runs task-specific grading and returns score/feedback

## What is implemented

- Docker image with Python, LibreOffice, `pandas`, `odfpy`, `openpyxl`, `xvfb`, `xdotool`, `scrot`
- Host-side MCP server built with the official Python MCP library (`FastMCP`)
- Tool execution inside container (`docker exec`)
- Session lifecycle management (start container with `/task` volume mount, timeout, teardown)
- Three tasks (`easy`, `medium`, `hard`) with:
  - `task.json`
  - `start.ods` and `oracle.ods` (preferred static fixtures)
  - `seed.py` (optional generator for reproducible fixture creation)
  - `grade.py`

## Repository layout

- `Dockerfile` - base sandbox image
- `mode2/mcp_server.py` - main MCP server process
- `mode2/session.py` - Docker sandbox lifecycle
- `mode2/container_tool_runner.py` - spreadsheet tools executed inside container
- `mode2/mode1_entrypoint.sh` - starts X virtual display for GUI tools
- `mode2/host_grader.py` - host-side grading orchestrator
- `tasks/*` - task definitions

## Quick start

1. Create and activate local Python environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Build image:

```bash
docker build -t mcp-rl-sandbox:latest .
```

3. Generate static artifacts once (recommended for deliverables):

```bash
python3 scripts/generate_task_artifacts.py
```

4. Run server (example task `easy`):

```bash
python3 -m mode2.mcp_server --task-id easy --image mcp-rl-sandbox:latest
```

5. Connect any MCP-compatible client over stdio and call tools.

## Run all three tasks

Start one server per task:

```bash
python3 -m mode2.mcp_server --task-id easy --image mcp-rl-sandbox:latest
python3 -m mode2.mcp_server --task-id medium --image mcp-rl-sandbox:latest
python3 -m mode2.mcp_server --task-id hard --image mcp-rl-sandbox:latest
```

Smoke-check verifiers directly:

```bash
python3 tasks/easy/grade.py tasks/easy/oracle.ods tasks/easy/oracle.ods tasks/easy/task.json
python3 tasks/medium/grade.py tasks/medium/oracle.ods tasks/medium/oracle.ods tasks/medium/task.json
python3 tasks/hard/grade.py tasks/hard/oracle.ods tasks/hard/oracle.ods tasks/hard/task.json
```

## Core tools (Mode 2)

- `get_task()`
- `list_sheets()`
- `read_cell(sheet_name, cell_reference)`
- `write_cell(sheet_name, cell_reference, value)`
- `run_python(code)`
- `submit()`

## GUI tools (Mode 1)

- `open_file(path="/task/spreadsheet.ods")`
- `take_screenshot()`
- `click(x, y)`
- `double_click(x, y)`
- `type_text(text)`
- `key_press(key)`
- `scroll(direction)` where direction is `up` or `down`
- `get_cell_value(sheet_name, cell_reference)`
- `get_cell_coordinates(sheet_name, cell_reference)`

## Task contract

Each task folder should contain:

- `task.json` - prompt + metadata
- `start.ods` - initial spreadsheet for agent
- `oracle.ods` - expected answer used by grader
- `seed.py` - optional deterministic generator for `start.ods` and `oracle.ods`
- `grade.py` - receives `submission_path`, `oracle_path`, `task_json_path`, prints JSON result

`grade.py` output JSON shape:

```json
{"score":0.0,"passed":false,"feedback":"...","details":{}}
```

## Task calibration and verifier design

### Easy task

- **Task intent:** single-step arithmetic transformation (`Total = Principal + Interest`) in one sheet.
- **Verifier design:** row-wise numeric comparison with tolerance `0.01` over a single target column.
- **Why this difficulty is easy:** no multi-sheet dependency, no immutable-input penalties, minimal reasoning depth.
- **Training value:** establishes base competence in reading/writing cells and simple deterministic computation.

### Medium task

- **Task intent:** weighted score computation using multiple input columns and one output column.
- **Verifier design:** 
  - checks numeric correctness for `FinalScore` with tolerance `0.01`
  - checks that non-target columns are preserved exactly
  - applies a score penalty when immutable columns are modified
- **Why this difficulty is medium:** requires multi-feature aggregation and correct handling of untouched data.
- **Training value:** encourages controlled edits and discourages destructive spreadsheet rewrites.

### Hard task

- **Task intent:** interpolation-based reserve calculation using two sheets (`Cashflows`, `Curve`) and cross-sheet logic.
- **Verifier design:**
  - validates interpolated reserve values with tolerance `0.01`
  - enforces `Curve` sheet immutability
  - penalizes score on unintended edits
- **Why this difficulty is hard:** requires algorithmic reasoning (piecewise interpolation) and structural consistency.
- **Training value:** rewards higher-order reasoning and robust state management under multi-table dependencies.

## Why this verifier is effective for post-training

- **Dense signal, not binary only:** graders return score + feedback + details, enabling gradient-like reward shaping for RL fine-tuning loops.
- **Behavioral constraints included:** correctness is necessary but not sufficient; preserving immutable inputs is explicitly rewarded.
- **Tolerance-aware numeric checks:** avoids over-penalizing floating-point noise while still enforcing target accuracy.
- **Difficulty ladder is intentional:** easy -> medium -> hard isolates failure modes (basic arithmetic, controlled editing, algorithmic inference).
- **Mode-agnostic grading:** same verifier logic works whether the agent uses GUI actions (Mode 1) or APIs/tools (Mode 2), preventing interface-specific overfitting.

## Submission checklist

- Repo includes Dockerized sandbox + MCP server + three tasks + graders.
- README includes setup/run instructions and explicit test commands.
- Easy/Medium/Hard task calibration rationale and verifier methodology are documented.
- Add your GitHub repository link in your submission form or email.

## Design choices

- The MCP server runs on host for orchestration and security boundaries.
- The spreadsheet and Python execution happen in-container only.
- Mode 1 virtual display is provided by `Xvfb` at `:99`.
- Grading runs on host to simplify evaluation and aggregation logic.
- `run_python` uses a restricted global namespace and execution timeout.
- Session loader prefers static fixtures (`start.ods` and `oracle.ods`) and falls back to `seed.py`.
- Each attempt uses an isolated `/task` volume mount and becomes immutable after `submit()`.

## Notes

- The implementation supports `.ods` workflows using pandas `engine="odf"`.
- Containers are always removed after server shutdown or session timeout.
