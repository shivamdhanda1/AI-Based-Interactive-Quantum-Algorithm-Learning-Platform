# TECH_STACK.md — AI-Based Interactive Quantum Algorithm Learning Platform

> Team: 6 devs · Env: Docker Dev Containers · Budget: free-tier only
> Rule for AI agents: this file is the source of truth. Do not add, swap, or upgrade dependencies without an explicit instruction.

## 1. Architecture Overview
- Monorepo, two deployables: `apps/web` (Next.js) and `apps/engine` (FastAPI).
- Web handles UI, auth sessions, and BFF routes; engine handles simulation and AI.
- Web → Engine over REST + SSE (streaming); contracts defined in OpenAPI.
- Redis: cache, rate limiting, simulation job queue, AI response cache.
- PostgreSQL: users, roles, lessons, progress, saved circuits, tutor history.
- One `docker-compose.yml` brings up web, engine, postgres, redis.

## 2. Frontend (`apps/web`)
- Framework: Next.js 15 (App Router), React 19, Server Components by default.
- Language: TypeScript `strict: true`; `any` is banned (`@typescript-eslint/no-explicit-any: error`).
- Styling: Tailwind CSS + Shadcn UI (Radix primitives); no other component libraries.
- Code editor: Monaco Editor (`@monaco-editor/react`) for Qiskit/Cirq/PennyLane; lazy-loaded, client-only.
- Circuit builder: React Flow (default) for drag-and-drop gates; custom SVG only if React Flow can't meet a requirement.
- Visualization: Three.js (`@react-three/fiber`) for Bloch spheres; Plotly.js (`react-plotly.js`) for probability histograms.
- State: Zustand (client), TanStack Query (server state).
- Validation: Zod on every form, route handler, and API response.
- Testing: Vitest + React Testing Library; Playwright for E2E smoke tests.

## 3. Backend (`apps/engine`)
- Runtime: Python 3.11, FastAPI, Uvicorn, fully async endpoints.
- Quantum SDKs: Qiskit + Qiskit Aer, PennyLane, Cirq (pinned versions in `requirements.lock`).
- Validation: Pydantic v2 for every request, response, and config (`pydantic-settings`).
- Package management: `uv` (or pip-tools) with a locked dependency file.
- Simulation: statevector and QASM-style shot simulation; hard limits on qubits (≤ 20), shots, and wall time.
- User code execution: isolated subprocess in a restricted container; no network, CPU/memory/time caps, import allowlist.
- Never `exec`/`eval` user code inside the API process.
- Lint/format: Ruff + mypy (strict).
- Testing: Pytest + pytest-asyncio + httpx; algorithm tests assert known results (Bell, GHZ, Grover, QFT, Shor-small).

## 4. AI Tutoring Engine
- Location: `apps/engine/features/tutor/`.
- SDK: official `openai` Python SDK (OpenAI-compatible interface) for all providers.
- Providers: Google AI Studio (Gemini Flash) primary; OpenRouter `:free` models as fallback.
- Router: priority order with health checks, per-provider rate limits, retry with backoff, circuit breaker.
- Fall through to the next provider on 429, 5xx, or timeout.
- Streaming: SSE token streaming from provider → FastAPI → browser (`text/event-stream`).
- Context injection: current lesson, user's circuit/code, last simulation result, last N messages.
- Pedagogy: Socratic hints first; full solutions only when explicitly requested.
- Caching: Redis cache for identical prompt+context hashes.
- Safety: strip secrets from logs, cap input/output tokens, never send PII to providers.
- Testing: mock provider clients; test router fallback order and stream termination.

## 5. Database & Auth
- Local: PostgreSQL 16 + Redis 7 via Docker Compose.
- Production: Neon or Supabase Postgres (free tier); Upstash Redis (free tier).
- ORM (web): Prisma; owns schema and migrations for application tables.
- ORM (engine): SQLAlchemy 2.0 (async) mapped read-mostly to the same tables; no schema changes from the engine.
- Migrations: Prisma Migrate only; never hand-edit the DB.
- Auth: NextAuth (Auth.js) or Supabase Auth; choose one per environment, never both.
- Roles: `STUDENT` and `INSTRUCTOR`; enforced server-side in middleware and in the engine.
- Web → Engine auth: short-lived signed JWT carrying user id and role.
- Instructors: create lessons, assign exercises, view class progress.
- Students: run circuits, chat with tutor, track progress.

## 6. Repository Structure
- Vertical feature folders; each feature owns its UI, logic, schemas, and tests.
- Layout:
  - `apps/web/src/features/{circuit-builder,code-editor,visualizer,tutor,lessons,progress,auth}/`
  - `apps/engine/features/{simulation,tutor,lessons,progress,auth}/`
  - `packages/contracts/` — shared OpenAPI-generated types
  - `.devcontainer/`, `docker-compose.yml`, `docs/`
- Feature internals: `components/`, `hooks/`, `api/`, `schemas/`, `tests/` (web); `router.py`, `service.py`, `schemas.py`, `tests/` (engine).
- Cross-feature imports go through the feature's public `index.ts` / `__init__.py` only.
- No `utils.ts` or `common.py` dumping grounds.

## 7. Coding Rules (Non-Negotiable)
- Max 200 lines per file; split by responsibility when approaching the limit.
- Strict validation at every boundary: Zod (web), Pydantic (engine).
- No `any`, no untyped Python functions, no `# type: ignore` without a comment.
- Server Components by default; add `"use client"` only for interactivity.
- Business logic lives in services/hooks, not in components or route handlers.
- Every new feature ships with tests; bug fixes ship with a regression test.
- Config via environment variables only; validate at startup; never commit secrets.
- Errors: typed error responses `{code, message, details?}`; no swallowed exceptions.
- Naming: `kebab-case` files (web), `snake_case` files (engine), `PascalCase` components.
- Comments explain why, not what; public functions get docstrings/TSDoc.

## 8. Dev Environment & Workflow
- Docker Dev Containers: one identical environment for all 6 devs (Node 20 LTS, Python 3.11, pnpm, uv).
- Package managers: `pnpm` (web), `uv` (engine).
- Git: trunk-based, short-lived branches, Conventional Commits, PRs require 1 review.
- Pre-commit: ESLint, Prettier, Ruff, mypy, `tsc --noEmit`, file-length check (≤ 200 lines).
- Ownership suggestion: 2 frontend, 2 engine/quantum, 1 AI/tutor, 1 DB/auth/DevOps.

## 9. CI/CD & Hosting (Free Tier)
- CI: GitHub Actions: lint → typecheck → Vitest → Pytest → build.
- Web hosting: Vercel (Hobby).
- Engine hosting: Render, Fly.io, or Hugging Face Spaces (Docker).
- DB/Cache: Neon or Supabase, Upstash.
- Observability: structured JSON logs, Sentry free tier, `/health` endpoints on both apps.

## 10. Explicitly Out of Scope
- No real quantum hardware access in v1 (simulators only).
- No paid APIs, no self-hosted LLMs.
- No GraphQL, no microservices beyond web + engine.
- No additional UI kits, CSS frameworks, or state libraries without team approval.
