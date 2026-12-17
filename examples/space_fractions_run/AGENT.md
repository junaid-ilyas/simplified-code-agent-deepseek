# AGENT.md — Space Fractions Project Memory

This file is the project memory for future agent sessions. It records the
chosen stack, layout, conventions, and the exact commands to install, run, and
test the project.

## Stack

- Runtime: Node.js 18+ (developed/verified on Node.js 22)
- Web framework: Express 4
- Language: JavaScript (CommonJS, `'use strict'`)
- Persistence: PostgreSQL 14 (`pg` pool, lazy loaded) with in-memory
  repositories for local runs and tests
- Cache: Redis 6 behind a `Cache` interface; in-memory implementation is the
  default
- Messaging: RabbitMQ 3 behind a `Broker` interface; in-memory implementation
  is the default
- Auth: OAuth2-style bearer tokens (zero-dependency HMAC-SHA256 JWT-like
  tokens) + PBKDF2-SHA256 password hashing
- Observability: lightweight Prometheus text metrics at `/metrics`
- Tests: Node built-in `node:test` + `node:assert/strict`
- Containers: Dockerfile + docker-compose (app + postgres)
- Orchestration: Kubernetes manifests in `k8s/`

## Layout

- `src/server.js` — process entry point (starts HTTP listener)
- `src/app.js` — Express app factory; wires components and routes
- `src/components/game` — GameComponent (game lifecycle, play, score)
- `src/components/question` — QuestionComponent (questions, answers, caching)
- `src/components/user` — UserComponent (auth service, middleware, routes)
- `src/components/admin` — AdminComponent (admin question/user routes)
- `src/domain` — `Game`, `Question`, `User`, `Admin`, `GameStateMachine`
- `src/infrastructure` — cache, broker, security, metrics, logger, http
- `src/persistence` — repository interfaces + in-memory/postgres backends
- `tests/` — node:test suites
- `openapi.yaml`, `proto/`, `sql/`, `k8s/` — contract and deployment artifacts

## Conventions

- CommonJS modules with `'use strict'`.
- Constructor dependency injection: services take `{ repository }` objects.
- Repositories implement the interfaces in
  `src/persistence/repository-interfaces.js`.
- Use `src/errors.js` error classes; the central handler in `src/app.js` maps
  them to HTTP statuses.
- Domain models mirror the class diagram; `GameStateMachine` mirrors the state
  diagram (`Playing`, `Paused`, `GameOver`).
- Defaults use `PERSISTENCE=memory`, `CACHE_PROVIDER=memory`,
  `BROKER_PROVIDER=memory` so no external services are required.
- No placeholder `TODO` bodies.

## Commands

```bash
npm install
npm run syntax   # node --check on every JS file (does not execute files)
npm test         # node:test auto-discovery (do not pass a directory argument)
npm start        # start API on http://localhost:3000
npm run dev      # start with node --watch

docker compose up --build
kubectl apply -f k8s/
```

## Verification notes

- `node --test tests/` fails on some platforms; use `node --test` (auto-discovery).
- Do not `require('src/server.js')` inside tooling scripts — it starts a
  listener and keeps the event loop alive.
