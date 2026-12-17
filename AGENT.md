# AGENT.md — Project Memory for the Code Agent

This file works like Claude Code's `CLAUDE.md`. When you run the agent, it loads `AGENT.md`
from both the input folder (this file) and the output folder into the system prompt.
Edit the rules below to steer code generation — no rebuild is needed.

## Generation rules

- **Desktop Application (not a web app):** Implement **Space Fractions** as a runnable,
  standalone **Python 3 Desktop Application with a polished Tkinter GUI** (`python src/main.py`)
  so the user can launch and play the game directly in a desktop window with zero external
  server setup.
- **Complete Playable Game UI & Flow** (matching the Executive Summary & 4+1 Views):
  1. **Intro Scene / Splash Screen:** Space-themed animated or stylized intro ("Space Fractions —
     6th Grade Fraction Mission") with a **Start / Main Menu** button.
  2. **Main Menu:** Username entry/login, **Play Game**, **View Score / History**, **Help**,
     and **Admin: Manage Questions**.
  3. **Gameplay Screen:** Displays fraction questions (`Question.getPrompt()`, `Question.getOptions()`),
     multiple-choice answer buttons, instant feedback, live score & progress counter, and
     **Pause / Resume / End Game** controls wired to an explicit `GameStateMachine`
     (`Playing`, `Paused`, `GameOver` from `StateDiagram`).
  4. **Ending Scene:** Final score, accuracy percentage, encouraging feedback, and buttons to
     **Play Again** or return to **Main Menu**.
  5. **Admin Panel:** Allows an `Admin` to add, edit, and delete fraction questions
     (`SequenceDiagram2` / `UpdateQuestions` use case) persisted locally (SQLite or JSON file).
- **Architecture & 4+1 View Alignment:**
  - Keep the codebase clean, modular, and cohesive (**~12–18 files total** so generation finishes
    efficiently in ~15–22 turns without unnecessary boilerplate).
  - Domain models (`src/domain/`): `Game`, `Question`, `User`, `Admin`, `GameStateMachine`.
  - Components (`src/components/`): `GameComponent`, `QuestionComponent`, `UserComponent`,
    `AdminComponent`.
  - Persistence (`src/storage/`): local SQLite (using Python's built-in `sqlite3`, implementing
    the `games` and `questions` schemas) with an in-memory option for fast tests.
  - Copy/include the specification artifacts (`openapi.yaml`, `proto/internal.proto`,
    `sql/game_ddl.sql`, `sql/question_ddl.sql`, `k8s/spacefractions-deployment.yaml`,
    `traceability_matrix.csv`) alongside `requirements.txt`, `Dockerfile`, `README.md`, and `AGENT.md`.
- **Verification:** Write `pytest` tests (`tests/`) covering domain models, the state machine,
  all 4 components/sequence flows, persistence, and a headless GUI smoke test. Run
  `python -m pytest tests/ -v` via `run_command` and fix any failures before finishing.
- No placeholder `TODO` bodies.
