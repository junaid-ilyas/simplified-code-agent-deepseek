# Technical & Research Report: Simplified Code Agent

**Evaluation Context:** Wuhan University — CSC Type B Evaluation Task  
**Target Model:** `deepseek-v4-pro` (via official DeepSeek API: `https://api.deepseek.com`)  
**Deliverable:** Standalone Windows Desktop Application ([`CodeAgent.exe` — Release v1.0.0](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/releases/latest))

---

## 1. Research on Open-Source Claude Code Mechanisms

To ground our Code Agent design in real-world coding-agent engineering rather than a naive single-shot prompt wrapper, we analyzed three reference repositories specified in [Task1-EN.docx](Task1-EN.docx):

1. **`anthropics/claude-code`** — Anthropic's terminal coding agent emphasizing an interactive ReAct tool loop, hierarchical instruction guidance, strict permission boundaries, and repository-grounded editing.
2. **`ultraworkers/claw-code`** — A clean-room agent harness pairing a fast runtime with a **Provider Router** (normalizing OpenAI/Anthropic-compatible tool-calling endpoints) and **tiered workspace access control**.
3. **`Windy3f3f3f3f/how-claude-code-works`** — Structural reverse-engineering of Claude Code's internal runtime layers: the asynchronous `queryLoop`, multi-stage **context compaction pipeline**, and **JSONL transcript ground truth**.

### Architectural Mapping to Our Simplified Code Agent

| Claude Code Mechanism | Design Principle | Implemented Module in `src/` |
| :--- | :--- | :--- |
| **Turn-based ReAct `queryLoop`** | Iterative Reason → Tool Call → Observe → Verify cycle up to `max_turns = 50`, with cooperative cancellation. Hitting the turn limit is reported as **incomplete**, not success | [loop.py](src/agent/loop.py) (`CodeAgentRunner.run`) |
| **Provider Abstraction** | OpenAI-compatible client targeting `https://api.deepseek.com` with `deepseek-v4-pro`, tool schemas, retry/backoff, and token accounting | [llm_client.py](src/agent/llm_client.py) (`DeepSeekClient`) |
| **Streaming responses** | `stream=True` with `include_usage`; reasoning, answer text, and tool-call argument deltas are accumulated and forwarded live to the GUI | [llm_client.py](src/agent/llm_client.py) (`_consume_stream`), [app.py](src/gui/app.py) |
| **Thinking-mode compliance** | `deepseek-v4-pro` thinks by default; with tools, every prior assistant turn must carry its `reasoning_content` back to the API (otherwise HTTP 400). The context manager stores and resends it | [context.py](src/agent/context.py) (`add_assistant_turn`) |
| **Project memory (`CLAUDE.md`)** | `AGENT.md` files from the input folder and the output workspace are injected into the system prompt; the agent writes/updates `AGENT.md` at the end of each run | [memory.py](src/agent/memory.py), [AGENT.md](AGENT.md) |
| **Context Engineering & Compaction** | Micro-compaction of large tool outputs (`MAX_TOOL_RESULT_CHARS = 6000`) and **truncation-based** budget pruning (`MAX_HISTORY_CHARS = 420_000`) preserving system + initial spec + deterministic `written_files` manifest + last 16 messages. (Claude Code summarizes old turns with the LLM; this simplified agent preserves a deterministic file manifest and lets the model re-read files on demand.) | [context.py](src/agent/context.py) (`ContextManager`) |
| **JSONL Transcript Ground Truth** | Append-only audit trail recording `session_start`, `assistant_turn`, `tool_result`, `context_compacted`, and `session_complete` | [context.py](src/agent/context.py) (`TranscriptLogger` → `.agent_logs/transcript.jsonl`) |
| **Deny-First Workspace Sandboxing** | Canonical path resolution rejecting `../` or external paths (`PathSecurityError`), plus command blocklist (`BLOCKED_COMMAND_PATTERNS`) scoped to `cwd = output_dir` | [tools.py](src/agent/tools.py) (`WorkspaceToolkit`) |
| **Phased Coding Blueprint** | System instructions guiding Inspect → Scaffold → Implement → Infra/Docs → Test/Verify | [prompts.py](src/agent/prompts.py) (`SYSTEM_PROMPT`) |

---

## 2. System Architecture & Execution Flow

```mermaid
flowchart TD
    UI["Desktop GUI (src/gui/app.py)<br/>API Key, Input Pickers, Output Dir, Live Log"] --> Runner["CodeAgentRunner (src/agent/loop.py)<br/>Background Worker + Cooperative Cancel"]
    Runner --> DocP["parse_architecture_doc<br/>(src/parsers/doc_parser.py)"]
    Runner --> UmlP["parse_architecture_views<br/>(src/parsers/uml_parser.py)"]
    DocP --> Cache[".agent_input/architecture_spec.json"]
    UmlP --> Cache2[".agent_input/architecture_views.json"]
    Runner <--> Ctx["ContextManager & TranscriptLogger<br/>(src/agent/context.py)"]
    Mem["AGENT.md project memory<br/>(src/agent/memory.py)"] --> Runner
    LLM -. "streamed reasoning / content deltas" .-> UI
    Runner <--> LLM["DeepSeekClient<br/>deepseek-v4-pro @ api.deepseek.com"]
    Runner <--> Tools["WorkspaceToolkit (src/agent/tools.py)<br/>list_dir, read_file, write_file,<br/>edit_file, search_text, run_command"]
    Tools --> Out["Selected Output Directory<br/>src/, manifests, Dockerfile, README.md, tests/"]
    Ctx --> Log[".agent_logs/transcript.jsonl"]
```

### Multi-Turn Execution Sequence
1. **Preprocessing Stage:** Before making any LLM request, `CodeAgentRunner` parses both Markdown inputs deterministically into structured JSON and writes `.agent_input/architecture_spec.json` and `.agent_input/architecture_views.json` inside the target output folder.
2. **Initial Context Assembly:** `SYSTEM_PROMPT` and `build_initial_user_prompt(doc_json, views_json)` supply the complete normalized specification in Turn 1, enabling DeepSeek's automatic prefix cache on subsequent turns.
3. **Tool Loop:** On each turn, `DeepSeekClient.complete()` sends the conversation and 6 OpenAI-format tool definitions. Each requested tool call is validated and executed by `WorkspaceToolkit`, compacted if oversized, appended to `ContextManager`, and logged to `transcript.jsonl`.
4. **Termination:** The loop finishes cleanly when the model emits a final response with no tool calls, when the user clicks **Stop** (`threading.Event`), or when `max_turns` is reached.

---

## 3. Input Preprocessing Pipeline

### 3.1 `Architecture_Documentation.md` → `architecture_spec.json`
Implemented in [doc_parser.py](src/parsers/doc_parser.py):
- Extracts hierarchical headings (`#`–`####`) with breadcrumb paths (`path`) and `Key: Value` metadata.
- Converts Markdown pipe tables into structured row dictionaries (`traceability_matrix`, `risks`, `qa_coverage`).
- Extracts and classifies fenced code blocks into `extracted_artifacts` (`openapi`, `proto`, `sql`, `kubernetes`, `csv`, `other`).
- On the provided Space Fractions specification, parses **40 sections**, **3 components** (`GameComponent`, `QuestionComponent`, `UserComponent`), **3 traceability rows** (`FR-1`, `NFR-1`, `ASR-1`), and embedded OpenAPI, gRPC `.proto`, SQL DDL, and Kubernetes manifests.

### 3.2 `Architecture_View.md` → `architecture_views.json`
Implemented in [uml_parser.py](src/parsers/uml_parser.py):
- Groups diagrams under the 4+1 Architectural Views (`ScenarioView`, `LogicView`, `ProcessView`, `DevelopmentView`, `PhysicalView`).
- Extracts all `@startuml ... @enduml` blocks (**13 diagram blocks** across the 11 numbered views in Space Fractions), preserving raw PlantUML alongside parsed `actors`, `use_cases`, `classes` (fields & methods), `participants`, `states`, `packages`, `artifacts`, `nodes`, `messages`, and `relationships`.

---

## 4. Sandboxing & Security Guardrails

Implemented in [tools.py](src/agent/tools.py):
- **Path-Jail Enforcement (`resolve_safe_path`):** Every relative or absolute path argument is resolved canonically (`Path.resolve()`) and checked via `resolved.relative_to(self.root)`. Any traversal attempt (`../`) or external absolute path raises `PathSecurityError`. Writes/edits to `.agent_logs/` are also blocked.
- **Read/Output Bounds:** `read_file` caps reads to `MAX_READ_LINES = 400` lines per call; `run_command` caps combined stdout/stderr to `MAX_CMD_OUTPUT_CHARS = 8000` with a 60-second timeout.
- **Command Guardrails:** `run_command` can be toggled off in the GUI (`allow_commands`). When enabled, commands execute with `cwd=output_dir` and a 60 s timeout (using `subprocess.Popen` + `taskkill /F /T` on Windows timeout so orphaned child processes cannot hold stdout pipes open), and are checked against a **best-effort** deny-list (`BLOCKED_COMMAND_PATTERNS`: recursive deletes such as `rm -rf`, `rd /s`, `Remove-Item -Recurse`, `shutil.rmtree`; disk/system tools; registry edits; encoded PowerShell; remote download-and-execute; and `..` path traversal). A deny-list is not a true security boundary, since shell commands can be obfuscated; the hard guarantees come from the path-jailed file tools and the option to disable commands entirely.

---

## 5. Desktop GUI & Standalone Packaging

### 5.1 Light-Mode Minimal Grid Desktop Interface
Implemented in [app.py](src/gui/app.py):
- **Visual Design:** Uses Windows high-DPI awareness (`SetProcessDpiAwareness(1)`), a custom geometric `</>` icon (`_build_app_icon`), and a full-viewport `tk.Canvas` rendering a light-mode architectural grid (`#F8FAFC` base, `24px` minor lines `#E8EEF5`, `120px` major lines `#DCE5F0`).
- **Layout & Surface Polish:** Floating white cards (`#FFFFFF`) with 2-layer elevation shadows, shared `172px` label and `168px` trailing action columns across cards, flat `clam` button/input focus states, borderless `● Ready` status pill, monospaced `Consolas` turn/token counter (preventing horizontal digit jitter), semantic color-tagged console output, and scrollable resize support.
- **Non-Blocking Threading:** The agent loop executes in a daemon worker thread and pushes status/log/token events to the Tkinter main thread via `queue.Queue` polled every `100ms`.

### 5.2 Standalone Executable Build
Implemented in [build_exe.ps1](build_exe.ps1):
- Uses `PyInstaller --noconfirm --clean --onefile --windowed --name CodeAgent --paths . src/main.py`.
- Output binary: [`CodeAgent.exe`](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/releases/latest) (built locally to `dist\CodeAgent.exe` and published via GitHub Actions Releases), bundling Python 3.12, Tkinter/Tcl, `openai`, and `PyYAML` so target Windows machines require no pre-installed Python runtime.
- **Configuration & Secret Management:** Implemented in [config.py](src/config.py); `DEEPSEEK_API_KEY` and workspace settings are persisted exclusively in `.env` (or read from process environment variables) with no `config.json` file.
- **Executable-relative Auto-Detection:** (`candidate_app_dirs`) checks both the executable folder (e.g., `dist\`) and its parent folder (the repository root) to locate `.env` and pre-fill input Markdown paths cleanly.

---

## 6. API Cost & Token Budget Analysis (≤ \$1.00 Compliance)

Official `deepseek-v4-pro` API rates (USD per 1M tokens):

| Tier | Fresh Input (Cache Miss) | Cached Input (Cache Hit) | Output |
| :--- | :--- | :--- | :--- |
| **Off-Peak** *(outside Mon–Fri 01:00–04:00 & 06:00–10:00 UTC)* | \$0.66 | \$0.022 | \$1.98 |
| **Peak** *(Mon–Fri 01:00–04:00 & 06:00–10:00 UTC)* | \$1.32 | \$0.044 | \$3.96 |

**Estimated Spend per Full Generation Run (~15–25 turns):**
- Turn 1 sends the system prompt (with AGENT.md) and the preprocessed JSON specifications, about 61K characters or **~15K–18K input tokens**. Code blocks that appear in both `sections` and `extracted_artifacts` are de-duplicated in the prompt (the full JSON is still saved to `.agent_input/`). Later turns reuse the same prefix, so DeepSeek's automatic context caching applies (**\$0.022–\$0.044 / 1M**).
- Total estimated usage across 15–25 turns (~350K–550K mostly cached input tokens + ~30K–60K output tokens including reasoning) is approximately **\$0.10 – \$0.25 off-peak** (or **\$0.20 – \$0.50 peak**), within the **\$1.00** budget. The exact per-turn `prompt_tokens` / `completion_tokens` are recorded in `.agent_logs/transcript.jsonl`.

---

## 7. Verification & Test Results

All automated checks were executed after the final source changes:

```powershell
python -m pytest tests/ -v
```

| Test Case | Scope Verified | Result |
| :--- | :--- | :--- |
| `tests/test_doc_parser.py::test_parse_real_architecture_doc` | Parses `Architecture_Documentation.md` sections, components, traceability matrix, OpenAPI, `.proto`, SQL, K8s blocks | **PASSED** |
| `tests/test_uml_parser.py::test_parse_real_architecture_views` | Extracts all 13 `@startuml` blocks across 5 views and class/sequence entities from `Architecture_View.md` | **PASSED** |
| `tests/test_tools_security.py::test_path_traversal_blocked` | Rejects `../` and external absolute paths via `PathSecurityError` | **PASSED** |
| `tests/test_tools_security.py::test_write_read_edit_search` | Verifies workspace `write_file`, `edit_file`, `read_file`, and `search_text` | **PASSED** |
| `tests/test_tools_security.py::test_blocked_dangerous_command` | Blocks destructive shell patterns in `run_command` | **PASSED** |
| `tests/test_tools_security.py::test_context_micro_compaction` | Verifies head+tail compaction of oversized tool outputs | **PASSED** |
| `tests/test_agent_loop_mock.py::test_agent_loop_mocked_end_to_end` | Runs multi-turn mocked DeepSeek tool loop writing files, `.agent_input/*.json`, and `transcript.jsonl` | **PASSED** |
| `tests/test_config_env.py::test_all_config_saved_and_loaded_via_env` | Verifies `DEEPSEEK_API_KEY` and settings persist in `.env` with no `config.json` | **PASSED** |
| `tests/test_gui_smoke.py::test_gui_layout_alignment_and_resize` | Verifies Tkinter grid rendering, layered shadows, shared input alignment, `760×660` & `1600×900` resize, and prefill | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_reasoning_content_is_passed_back` | Mock client enforcing DeepSeek's thinking-mode rule (400 if `reasoning_content` missing); 3-turn run succeeds | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_streaming_deltas_are_emitted_to_ui` | Reasoning/content deltas and turn boundaries reach the GUI event stream without duplicate logging | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_stream_accumulation` | Reassembles streamed reasoning, content, fragmented tool-call arguments, and usage | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_build_request_shape` | Request includes `model`, `tools`, `tool_choice`, `stream`, `stream_options` | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_max_turns_reported_as_incomplete` | Turn-limit exhaustion is `success=False, incomplete=True` with a deliverables report | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_agent_md_memory_injected_into_system_prompt` | Input-folder and workspace `AGENT.md` reach the system prompt | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_prompt_dedupes_code_blocks` | Duplicated code blocks are removed from the prompt | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_extended_command_blocklist` | Blocks `Remove-Item -Recurse`, `rd /s`, `shutil.rmtree`, `iwr \| iex`; allows `echo` | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_list_dir_skips_node_modules` | Ensures `list_dir` ignores `node_modules` / `.git` / `.venv` | **PASSED** |
| `tests/test_thinking_stream_memory.py::test_compaction_preserves_written_files_manifest` | Verifies compaction notice retains the deterministic `written_files` manifest | **PASSED** |

**Total: 19/19 passing.** CI runs the same suite on `windows-latest` on every push ([build.yml](.github/workflows/build.yml)).

- **PyInstaller Packaging Verification:** `powershell -ExecutionPolicy Bypass -File .\build_exe.ps1` exited with code `0`, producing `dist\CodeAgent.exe` (~33.6 MB), verified to launch and remain active cleanly on Windows.
- **Verified Live `deepseek-v4-pro` End-to-End Run ([examples/space_fractions_run/](examples/space_fractions_run/)):**
  - **Generated output:** **Playable Python Tkinter Desktop Game** (**34 files** generated cleanly in **17 turns**, **0 compactions**, `session_complete`) covering all 6 deliverables (`src/main.py`, `src/ui/`, `src/domain/`, `src/components/`, `src/storage/`, `requirements.txt`, `Dockerfile` + `docker-compose.yml`, `openapi.yaml`, `proto/internal.proto`, SQL DDLs, Kubernetes deployment, `architecture.md`, `traceability_matrix.csv`, `README.md`, `AGENT.md`, and 5 `pytest` test modules).
  - **Generated project verification:** `python -m pytest tests/ -v` (**45/45 tests passing**, 0 failures — covering domain models, `GameStateMachine`, all 4 components, SQLite + in-memory persistence, and Tkinter GUI smoke tests), plus live interactive gameplay verified on Windows (Intro → Main Menu → Fraction Quiz → Pause/Resume → Score → Admin panel).
  - **Empirical engineering fixes discovered during live testing:**
    1. *Thinking-mode `reasoning_content` passback:* required by `deepseek-v4-pro` on multi-turn tool calls (HTTP 400 otherwise).
    2. *Compaction-amnesia loop:* raised `MAX_HISTORY_CHARS` from `220_000` to `420_000`, expanded preserved tail to 16 messages, and injected the deterministic `written_files` manifest into compaction notices (cutting a 50-turn run with 3 compactions down to 17 turns with 0 compactions).
    3. *Windows process-tree timeout:* replaced `subprocess.run` with `Popen` + `taskkill /F /T` on timeout so hung child servers cannot block stdout pipes.
    4. *`list_dir` filtering:* excluded `node_modules/` and cache folders so workspace listings stay readable.
  - **Full audit trail & cost:** recorded in [examples/space_fractions_run/.agent_logs/transcript.jsonl](examples/space_fractions_run/.agent_logs/transcript.jsonl) (`1,063,199` mostly-cached prompt tokens + `61,592` completion tokens = `1,124,791` total tokens; **~\$0.20 off-peak**, well within the **\$1.00** budget).
