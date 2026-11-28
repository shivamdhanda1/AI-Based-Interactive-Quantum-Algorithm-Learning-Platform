# PROGRESS.md — Quantum Learning Platform

- **[M1.1] Done (2026-11-28):** Scaffolded `docker-compose.yml` (`postgres`, `redis`, `engine`, `web`), `apps/engine/main.py` (`GET /health`), and `apps/web/src/app/api/health/route.ts` (`GET /api/health`); `M1.2`–`M5.4` not yet started.
  - **Verify / Tests (uncommitted):** All 4 Compose services `Up (healthy)`; `curl` `/health` & `/api/health` -> `{"status":"ok"}`; `pytest` (1/1), `ruff`, `mypy` (strict), `vitest` (1/1), `tsc --noEmit`, and `next build` passed.
- **[M1.2] Done (2026-11-28):** Initialized PostgreSQL enums (`role_t`, `framework_t`, `tutor_mode_t`), 8 tables, indexes, and `challenges_difficulty_check` via Prisma Migrate (`apps/web/prisma/schema.prisma`, `seed.ts`), plus async SQLAlchemy 2.0 models/session helpers in `apps/engine/db.py`.
  - **Verify / Tests (uncommitted):** `prisma migrate status` up to date; `prisma db seed` idempotent; `pytest` (5/5), `ruff`, `mypy` (strict), `vitest` (1/1), `tsc --noEmit`, `next build`, and `/health` + `/api/health` passed.
