# AGENT.md — Project Memory for Space Fractions

## Stack

- **Application type:** standalone Python 3 desktop app with a polished Tkinter GUI
  (`python src/main.py`). No web server is required to play.
- **Runtime dependencies:** Python standard library only (`tkinter`, `sqlite3`,
  `hashlib`, `json`, `uuid`, `datetime`, `threading`).
- **Test dependency:** `pytest>=7.4`.
- **Persistence:** SQLite via `src/storage/repository.py` (schema mirrors
  `sql/game_ddl.sql` and `sql/question_ddl.sql`).
- **Packaging:** `Dockerfile` + `docker-compose.yml`; Kubernetes manifests in `k8s/`.

## Directory Layout

```text
src/
  main.py                    # entry point
  domain/models.py           # Game, Question, User, Admin, GameStateMachine
  components/                # GameComponent, QuestionComponent, UserComponent, AdminComponent
  storage/repository.py      # Repository ABC, InMemoryRepository, SQLiteRepository
  ui/app.py                  # Tkinter scenes (intro, menu, gameplay, ending, admin, help, history)
sql/                         # PostgreSQL DDL artifacts
proto/internal.proto         # internal gRPC-style contracts
openapi.yaml                 # external REST contract
k8s/                         # deployment + service manifests
tests/                       # pytest suite
```

## Conventions

- Use absolute imports (`from domain.models import ...`) with `src` on `sys.path`.
  `pytest.ini` sets `pythonpath = src`.
- Domain models own behavior; components own orchestration; the repository
  contract decouples persistence.
- The game state machine is strict: `None -> Playing`, `Playing -> Paused`,
  `Paused -> Playing`, `Playing -> GameOver`. Illegal transitions raise
  `InvalidTransitionError`.
- Correct answers award `Game.POINTS_PER_CORRECT` (10) points.
- Keep the GUI logic thin; pure helpers (`build_feedback`, `ending_feedback`,
  `parse_options`) live at module level in `src/ui/app.py` so they can be tested
  headlessly.

## Commands

```bash
pip install -r requirements.txt
python src/main.py                  # run the game
python -m pytest tests/ -v          # run the test suite
python -m compileall src tests      # syntax check
docker compose run --rm test        # run tests in a container
```

## Notes for Future Sessions

- Default seeded admin credentials: `admin` / `admin123`. Default questions are
  seeded automatically when the repository is empty.
- The GUI smoke test skips gracefully when `$DISPLAY` is unavailable; component
  and persistence tests are fully headless.
- Specification artifacts (`openapi.yaml`, `proto/internal.proto`, `sql/*.sql`,
  `k8s/*.yaml`, `traceability_matrix.csv`) are kept at the repository root and
  must remain in sync with `src/` changes.
