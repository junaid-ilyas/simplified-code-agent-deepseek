# Space Fractions — Architecture Document

## 1. Executive Summary

Space Fractions is an interactive learning tool that improves fraction-solving
skills for sixth-grade students. It presents an intro scene, a main menu, a
series of multiple-choice fraction questions, and an ending scene with score
feedback.

The codebase is implemented as a standalone Python 3 desktop application with a
Tkinter GUI (`python src/main.py`). The internal architecture mirrors the
documented microservice decomposition through four cohesive components.

- Chosen architectural style: component-based (mirroring the documented microservices)
- Deployment topology: local desktop application; container/k8s artifacts included
  for a cloud deployment of the companion API surface

## 2. Component Overview

| Component | Responsibility |
| --- | --- |
| `GameComponent` | Game logic and user interaction (start, answer, pause/resume, score) |
| `QuestionComponent` | Question management and data persistence (CRUD + answer checking) |
| `UserComponent` | User authentication and authorization (PBKDF2-SHA256 password hashing) |
| `AdminComponent` | Administrator-only question management (`UpdateQuestions` use case) |

## 3. 4+1 Views Mapping

- **Scenario view** — Use Case Diagram: Play Game, View Score, View Help, Update Questions.
- **Logic view** — Class Diagram (`Game`, `Question`, `User`, `Admin`) and State Diagram
  (`Playing`, `Paused`, `GameOver`).
- **Process view** — Sequence/Collaboration diagrams implemented by `GameComponent`
  (play flow) and `AdminComponent` (update flow).
- **Development view** — Package/Component diagrams map to `src/domain`,
  `src/components`, `src/storage`, and `src/ui`.
- **Physical view** — Deployment/Container diagrams map to the Docker/Kubernetes artifacts.

## 4. Recommended Stack

- Python 3.10+ (standard library only at runtime)
- Tkinter for the desktop GUI
- SQLite for durable local persistence (`games`, `questions`, `users` tables)
- PBKDF2-SHA256 for secure password hashing
- Docker for packaging; Kubernetes manifests included for a cloud deployment
- PostgreSQL DDL artifacts included for a managed database topology

## 5. Data Schema

- `sql/game_ddl.sql` — `games` table (game state, score, totals).
- `sql/question_ddl.sql` — `questions` table (prompt, options, correct index).
- SQLite mirror schema is defined in `src/storage/repository.py`.

## 6. Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Scalability issues | Load balancing and autoscaling (k8s replicas, resource limits) |
| Security vulnerabilities | PBKDF2 password hashing, secure authentication, TLS-ready API design |
| Data loss | Durable SQLite/PostgreSQL persistence, schema backups |

## 7. Open Questions & Assumptions

- A1: The game is played by 1000 concurrent users.
- A2: A game session lasts about 1 hour.
- Open: expected user growth rate; expected session length.

## 8. Testing Strategy

- Unit tests for domain models and the explicit state machine.
- Component tests covering all four components and both sequence flows.
- Persistence tests for in-memory and SQLite repositories.
- Headless GUI smoke tests (skipped automatically when no display is available).
