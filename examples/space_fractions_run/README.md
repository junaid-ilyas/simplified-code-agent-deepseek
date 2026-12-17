# Space Fractions

A web-based, interactive learning tool that helps sixth-grade students improve
fraction-solving skills. This repository contains a complete, runnable
implementation of the Space Fractions architecture:

- **Microservices architecture** with GameComponent, QuestionComponent,
  UserComponent, and AdminComponent.
- **Node.js 18 + Express 4** REST API (no compiled build step).
- **PostgreSQL** persistence with **in-memory fallbacks** so tests and local
  runs work without external services.
- Redis cache, RabbitMQ messaging, and Prometheus metrics behind small
  interfaces with in-memory implementations for local development.
- OAuth2-style bearer authentication using zero-dependency HMAC-signed tokens.

## Project layout

```
.
├── openapi.yaml                  # External REST contract
├── proto/                        # Internal gRPC contracts
│   ├── internal.proto            # GameService
│   ├── question_service.proto    # QuestionService
│   └── user_service.proto        # UserService
├── sql/                          # PostgreSQL DDLs
│   ├── game_ddl.sql
│   ├── question_ddl.sql
│   ├── user_ddl.sql
│   └── schema.sql                # Combined schema + seed data
├── k8s/                          # Kubernetes manifests
├── src/
│   ├── server.js                 # Entry point
│   ├── app.js                    # Express app factory + route wiring
│   ├── config.js                 # Environment configuration
│   ├── errors.js                 # Domain/HTTP error types
│   ├── components/
│   │   ├── game/                 # GameComponent (logic + interaction)
│   │   ├── question/             # QuestionComponent (management + persistence)
│   │   ├── user/                 # UserComponent (authn/authz)
│   │   └── admin/                # AdminComponent (question/user admin API)
│   ├── domain/                   # Class diagram models + state machine
│   ├── infrastructure/           # Cache, broker, security, metrics, logging
│   ├── persistence/
│   │   ├── in-memory/            # Default local/test repositories
│   │   └── postgres/             # PostgreSQL repositories
│   └── data/seed-questions.js    # Starter fraction questions
├── tests/                        # node:test suites
├── scripts/syntax-check.js
├── Dockerfile
├── docker-compose.yml
├── traceability_matrix.csv
└── AGENT.md
```

## Requirements mapping

| Requirement | Where implemented |
| --- | --- |
| FR-1 Play game | `src/components/game/*`, `openapi.yaml` `GET /play` |
| Use Case View Score | `GET /games/{gameId}/score` |
| Use Case Update Questions | `POST/PUT/DELETE /admin/questions` |
| Use Case View Help | `GET /help` |
| NFR-1 Performance | Redis/InMemory cache, Prometheus metrics, lazy connection pools |
| ASR-1 Data durability | PostgreSQL DDLs + postgres repositories |
| ASR-2 Security | OAuth2 bearer auth, PBKDF2 password hashing, admin RBAC |

See `traceability_matrix.csv` for the full mapping.

## Quick start (no external services required)

```bash
npm install
npm test          # runs the node:test suite
npm start         # starts the API on http://localhost:3000
```

With PostgreSQL and Docker:

```bash
docker compose up --build
```

The API is served on `http://localhost:3000`.

## Configuration

Environment variables are documented in `.env.example`. The important ones:

| Variable | Default | Purpose |
| --- | --- | --- |
| `PORT` | `3000` | HTTP listen port |
| `PERSISTENCE` | `memory` | `memory` or `postgres` |
| `DATABASE_URL` | local postgres URL | PostgreSQL connection string |
| `CACHE_PROVIDER` | `memory` | `memory` or `redis` |
| `REDIS_URL` | `redis://localhost:6379` | Redis URL when using Redis |
| `BROKER_PROVIDER` | `memory` | `memory` or `rabbitmq` |
| `RABBITMQ_URL` | `amqp://localhost` | RabbitMQ URL when using RabbitMQ |
| `AUTH_SECRET` | dev value | HMAC secret for bearer tokens |
| `TOKEN_TTL_SECONDS` | `3600` | Token lifetime |

## API quick tour

All endpoints are documented in `openapi.yaml`.

```bash
# Register / log in (returns a bearer token)
curl -s -X POST localhost:3000/auth/register \
  -H 'content-type: application/json' \
  -d '{"username":"student1","password":"secret123"}'

# Start a game
curl -s localhost:3000/play -H "authorization: Bearer $TOKEN"

# Submit an answer
curl -s -X POST localhost:3000/games/$GAME_ID/answers \
  -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -d '{"answer":"3/4"}'

# View the score
curl -s localhost:3000/games/$GAME_ID/score -H "authorization: Bearer $TOKEN"
```

Admin endpoints require an `admin` role token. In local development, the
seeded `admin` user in `sql/schema.sql` has password `admin123`.

## Testing

```bash
npm run syntax   # node --check on every JS file
npm test         # node:test suites (domain, state machine, services, REST)
```

The test suite covers:

- Domain models from the class diagram (`Game`, `Question`, `User`, `Admin`).
- The explicit game state machine (`Playing`, `Paused`, `GameOver`).
- Service flows from `SequenceDiagram1` and `SequenceDiagram2`.
- REST endpoints including auth guards and admin RBAC.
- In-memory persistence repositories.

## Containers & Kubernetes

```bash
docker build -t spacefractions:latest .
docker compose up --build

kubectl apply -f k8s/
```

Kubernetes resources:

- `spacefractions-deployment.yaml` — 3-replica API deployment with probes and resources.
- `spacefractions-service.yaml` — LoadBalancer service.
- `spacefractions-secrets.yaml` — opaque secrets for DB URL, password, and auth secret.
- `postgres-statefulset.yaml` — PostgreSQL StatefulSet with persistent volume.
- `postgres-service.yaml` — PostgreSQL cluster service.
