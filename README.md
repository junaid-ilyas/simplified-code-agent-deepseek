# Simplified Code Agent (`deepseek-v4-pro`)

[![CI & Windows Build](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/actions/workflows/build.yml/badge.svg)](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/actions/workflows/build.yml)
[![Latest Release](https://img.shields.io/github/v/release/junaid-ilyas/simplified-code-agent-deepseek?label=CodeAgent.exe)](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/releases/latest)

> **Evaluation context:** Wuhan University CSC Type B evaluation task  
> **Task specification:** [Task1-EN.docx](Task1-EN.docx)  
> **Technical and research report:** [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md)  
> **Windows Executable:** [Download `CodeAgent.exe` (v1.0.0)](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/releases/latest)

`CodeAgent.exe` is a Windows desktop **code agent**. Its design follows how the open-source
**Claude Code** projects work, and it uses **`deepseek-v4-pro`** through the official DeepSeek API.

You give it two inputs: the architecture documentation (`Architecture_Documentation.md`) and the
PlantUML 4+1 views (`Architecture_View.md`). The agent converts both into structured JSON, then
runs a multi-turn tool-calling loop (ReAct style) that writes a complete software project into
the output folder you choose. The model's reasoning and answers stream live into the window.

---

## 1. Requirements compliance

| Requirement (`Task1-EN.docx`) | How it is met | Where |
| :--- | :--- | :--- |
| Research the open-source Claude Code projects (`claw-code`, `how-claude-code-works`, `claude-code`) | Rebuilt the main ideas: the ReAct `query_loop`, a provider client, context compaction, JSONL transcripts, path sandboxing, **AGENT.md project memory** and **streaming** | [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md), [src/agent/](src/agent/) |
| The LLM must be `deepseek-v4-pro` through the official API | OpenAI-compatible client pointed at `https://api.deepseek.com`, `model="deepseek-v4-pro"`. It supports thinking mode by passing back `reasoning_content` | [llm_client.py](src/agent/llm_client.py), [context.py](src/agent/context.py) |
| A double-click Windows `.exe` that needs no Python | Single-file PyInstaller build (`--onefile --windowed`), also built by GitHub Actions | [build_exe.ps1](build_exe.ps1), [.github/workflows/build.yml](.github/workflows/build.yml) |
| A minimal GUI for the API key, input files, starting the task and the output folder | Tkinter desktop app with file pickers, Run/Stop buttons, a live streaming console and a deliverables check | [app.py](src/gui/app.py) |
| Convert inputs to structured JSON (recommended) | Markdown and PlantUML parsers write `.agent_input/*.json` | [doc_parser.py](src/parsers/doc_parser.py), [uml_parser.py](src/parsers/uml_parser.py) |
| Agent output: source tree, manifest, Dockerfile, README and tests | Phased system prompt plus workspace tools. After each run the agent checks which deliverables exist | [prompts.py](src/agent/prompts.py), [loop.py](src/agent/loop.py) |
| Test cases | 19 automated tests (parsers, security, thinking mode, streaming, memory, compaction, loop, config, GUI) | [tests/](tests/) |

---

## 2. Quick start (Windows `.exe`)

No Python installation is needed.

1. **Download:** get `CodeAgent.exe` from the [**Releases (v1.0.0)**](https://github.com/junaid-ilyas/simplified-code-agent-deepseek/releases/latest) page, or from the
   **Actions → CI & Windows Build** artifacts. Put it in the repository folder (or in a `dist\`
   subfolder of it) so it can find the two input `.md` files automatically.
2. **API key:** enter your DeepSeek API key (from `platform.deepseek.com/api_keys`) and click
   **Save**. The key is stored in a local `.env` file that git ignores. See
   [.env.example](.env.example).
3. **Inputs and output:** the two input files are filled in automatically, and the output folder
   defaults to `generated_project\`. Click **Preview Parsed JSON** to see the structured JSON
   without spending any API tokens.
4. **Run:** click **Run Code Agent**. The console streams:
   - `[thinking]`: the model's reasoning (`reasoning_content`), in grey italics
   - `[assistant]`: the model's reply
   - `-> Tool` / `<-`: each tool call and its result
   - a running count of turns and tokens
5. **Check the output:** when the run finishes, the console shows a **deliverables check**
   (source, manifest, README, tests, Dockerfile, AGENT.md). Click **Open Output Folder** to
   browse the files.

Sample output from a verified live `deepseek-v4-pro` run (**playable Python Tkinter Desktop Game**, **17 turns**, **34 generated files**, **45/45 generated pytest tests passing**, ~$0.20 off-peak) is in [examples/space_fractions_run/](examples/space_fractions_run/), with the full turn-by-turn audit log in [transcript.jsonl](examples/space_fractions_run/.agent_logs/transcript.jsonl). Run it with `python examples/space_fractions_run/src/main.py` (default admin login: `admin` / `admin123`).

---

## 3. AGENT.md project memory

Claude Code reads `CLAUDE.md` files for project instructions. This agent does the same with
`AGENT.md` ([src/agent/memory.py](src/agent/memory.py)):

- **[AGENT.md](AGENT.md)** in the folder that holds the input docs contains rules you write, such
  as the preferred stack and testing rules. Edit it to steer generation; no rebuild is needed.
- **`<output>/AGENT.md`** is written by the agent at the end of each run. It records the chosen
  stack, layout and the commands to run and test the project, so a later run in the same folder
  can pick up where the last one stopped.

Both files are added to the system prompt, and the log shows which files were loaded.

---

## 4. Project layout

```text
├── Architecture_Documentation.md   # Input 1: Space Fractions architecture spec
├── Architecture_View.md            # Input 2: 11 PlantUML views (13 @startuml blocks)
├── AGENT.md                        # Project-memory rules (like CLAUDE.md)
├── Task1-EN.docx                   # Assignment specification
├── README.md / TECHNICAL_REPORT.md
├── requirements.txt                # openai, PyYAML, pytest, pyinstaller
├── build_exe.ps1 / CodeAgent.spec  # PyInstaller build
├── .github/workflows/build.yml     # CI: tests + exe build + release
├── examples/                       # Real generated output (sample run)
├── src/
│   ├── main.py                     # GUI entry point
│   ├── config.py                   # .env settings and API key
│   ├── parsers/                    # doc_parser.py, uml_parser.py → structured JSON
│   ├── agent/
│   │   ├── llm_client.py           # Streaming DeepSeek client (reasoning, tool-call deltas, usage)
│   │   ├── loop.py                 # ReAct query_loop, cancellation, deliverables check
│   │   ├── context.py              # reasoning_content passback, compaction, JSONL transcript
│   │   ├── memory.py               # AGENT.md loading
│   │   ├── prompts.py              # Phased system prompt and de-duplicated spec prompt
│   │   └── tools.py                # Path-jailed file tools and command blocklist
│   └── gui/app.py                  # Tkinter desktop app with streaming console
└── tests/                          # 19 pytest tests
```

---

## 5. Run from source, test and build

```powershell
python -m pip install -r requirements.txt
python src/main.py                                         # run the GUI from source
python -m pytest tests/ -v                                 # run all 19 tests
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1   # rebuild dist\CodeAgent.exe
```

Automated builds: [.github/workflows/build.yml](.github/workflows/build.yml) runs the 19-test suite and compiles `CodeAgent.exe` on `windows-latest` on every push and release tag.
