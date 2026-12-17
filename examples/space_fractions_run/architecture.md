# Space Fractions — Architecture

## 1. Executive summary

Space Fractions is a web-based interactive learning tool for sixth-grade
fraction skills. It uses a microservices architecture with:

- **GameComponent** — game logic and user interaction
- **QuestionComponent** — question management and data persistence
- **UserComponent** — authentication and authorization
- **AdminComponent** — administrative question/user management

Deployment topology: cloud-based infrastructure with Kubernetes.

## 2. Components

### GameComponent

- Responsibility: game logic and user interaction.
- Stack: Node.js 18, Express 4, PostgreSQL 14, Redis 6, RabbitMQ 3.
- External API: REST (`GET /play`, `GET /games/{gameId}`, `POST /games/{gameId}/answers`, pause/resume/complete).
- Internal contract: `proto/internal.proto`.
- Data model: `sql/game_ddl.sql`.

### QuestionComponent

- Responsibility: question management and data persistence.
- Stack: Node.js 18, Express 4, PostgreSQL 14, Redis 6.
- External API: REST (`GET /questions`, `GET /questions/{questionId}`).
- Internal contract: `proto/question_service.proto`.
- Data model: `sql/question_ddl.sql`.

### UserComponent

- Responsibility: user authentication and authorization.
- Stack: Node.js 18, Express 4, PostgreSQL 14, OAuth2 bearer tokens.
- External API: REST (`POST /auth/register`, `POST /auth/login`, `GET /auth/me`).
- Internal contract: `proto/user_service.proto`.
- Data model: `sql/user_ddl.sql`.

### AdminComponent

- Responsibility: administrative surface for question and user management.
- External API: REST (`/admin/questions`, `/admin/users`) with admin RBAC.
- Flows: `SequenceDiagram2` (Admin -> Question: update()).

## 3. Key diagrams mapped to code

- **UseCaseDiagram** -> `/play`, `/games/{gameId}/score`, `/help`, `/admin/questions`.
- **ClassDiagram** -> `src/domain/Game.js`, `Question.js`, `User.js`, `Admin.js`.
- **StateDiagram** -> `src/domain/GameStateMachine.js` (`Playing`, `Paused`, `GameOver`).
- **ActivityDiagram** -> `GameService.submitAnswer` progression/score flow.
- **SequenceDiagram1** -> `GameService.play` and `GameService.submitAnswer`.
- **SequenceDiagram2** -> `QuestionService.createQuestion/updateQuestion/bulkUpsert`.
- **DeploymentDiagram** -> `k8s/` manifests.

## 4. Operations & deployment

- Kubernetes Deployment: 3 replicas (`k8s/spacefractions-deployment.yaml`).
- PostgreSQL StatefulSet: 1 replica with a persistent volume (`k8s/postgres-statefulset.yaml`).
- DB HA: PostgreSQL replication and regular backups (RTO/RPO: 1 hour).

## 5. Security design

- OAuth2 bearer authentication.
- PBKDF2-SHA256 password hashing.
- Role-based authorization (`admin` vs `user`).
- Secrets managed via Kubernetes `Secret` (`k8s/spacefractions-secrets.yaml`).

## 6. Observability & SRE

- SLO: 99.99% uptime; error budget 1%.
- Metrics endpoint `/metrics` exposes game start/completion and answer
  accuracy counters plus request latency histograms.

## 7. Testing strategy

- Unit tests: domain models, state machine, services.
- Integration tests: REST endpoints over an in-process HTTP server.
- Persistence tests: in-memory repositories.
- Test data isolation: in-memory repositories and seed data in
  `src/data/seed-questions.js`.
