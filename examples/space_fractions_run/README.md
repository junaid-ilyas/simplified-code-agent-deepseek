# Space Fractions

A runnable, standalone **Python 3 desktop application** that teaches 6th-grade
fraction skills through a space-themed, multiple-choice mission.

## Quick Start

```bash
# 1. (Optional but recommended) create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install test dependencies
pip install -r requirements.txt

# 3. Launch the game
python src/main.py
```

The game opens a Tkinter window with an animated intro scene, a main menu,
gameplay, an ending scene, and an admin panel.

## Playing the Game

1. Enter a username on the Main Menu (or press **Play Game** to play as a guest).
2. Answer each multiple-choice fraction question. Each correct answer is worth 10 points.
3. Use **Pause / Resume / End Game** to control the game state machine.
4. Finish the mission to see your final score and accuracy.
5. Return later and choose **View Score / History** to review past games.

## Admin Panel

The admin panel manages questions (add, edit, delete), persisted locally in SQLite.

- Default credentials: username `admin`, password `admin123`
- Change this default immediately for any real deployment.

## Running Tests

```bash
python -m pytest tests/ -v
```

The suite covers domain models, the `Playing -> Paused -> GameOver` state
machine, all four components and both sequence flows, in-memory and SQLite
persistence, and a headless GUI smoke test. The GUI smoke test is skipped
automatically when no display is available.

## Project Layout

```text
src/
  main.py                    # Tkinter entry point
  domain/models.py           # Game, Question, User, Admin, GameStateMachine
  components/                # GameComponent, QuestionComponent, UserComponent, AdminComponent
  storage/repository.py      # InMemoryRepository + SQLiteRepository
  ui/app.py                  # Polished Tkinter scenes (intro/menu/game/ending/admin)
sql/                         # PostgreSQL DDL artifacts
proto/internal.proto         # Internal RPC contracts
openapi.yaml                 # External REST API contract
k8s/                         # Kubernetes deployment + service
traceability_matrix.csv      # Requirement -> component -> artifact mapping
tests/                       # pytest test suite
Dockerfile / docker-compose.yml
```

## Running with Docker

```bash
docker compose run --rm test          # run the test suite in a container
docker compose run --rm app           # launch the GUI (requires an X server on Linux)
```

## Architecture

The application mirrors the documented microservice decomposition through four
cohesive components wired over a shared repository contract. See
`architecture.md` for the full 4+1 view mapping, risks, and testing strategy.
