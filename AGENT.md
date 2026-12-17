# AGENT.md — Project Memory for the Code Agent

This file works like Claude Code's `CLAUDE.md`. When you run the agent, it looks for `AGENT.md`
in two places and adds what it finds to the system prompt:

1. the folder that contains the input `Architecture_Documentation.md` (this file), and
2. the output folder. At the end of each run the agent writes its own `AGENT.md` there,
   recording the chosen stack, layout, and commands, so a later run can continue the work.

Edit the rules below to steer code generation. No code changes or rebuild are needed.

## Generation rules

- Use the **recommended default stack** from the architecture documentation where it is practical
  (for Space Fractions: Node.js 18 + Express 4, PostgreSQL DDL in `sql/`).
- Keep the generated project **runnable and testable without external services**. Put
  PostgreSQL, Redis and RabbitMQ behind small interfaces and provide in-memory implementations
  for tests and local runs.
- Make every class, state and sequence in `Architecture_View.md` appear in code:
  - Class diagram → domain models (`Game`, `Question`, `User`, `Admin`).
  - State diagram → an explicit game state machine (`Playing`, `Paused`, `GameOver`).
  - Sequence diagrams → REST endpoints and service methods that follow the same call order.
- Copy the OpenAPI, proto, SQL and Kubernetes snippets from the documentation into
  `openapi.yaml`, `proto/`, `sql/` and `k8s/`, and extend them to match the implemented endpoints.
- Write tests for the domain models, the state machine and the REST endpoints. Run them with
  `run_command` and fix failures before you finish.
- Write `README.md`, a `Dockerfile` and `docker-compose.yml`, and a `traceability_matrix.csv` that
  maps each FR, NFR and ASR to the files that implement it.
- No placeholder `TODO` bodies.
