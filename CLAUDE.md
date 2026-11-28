* **1. Core Stack & Guardrails**
  * **Frontend (`apps/web`):** Next.js 15 (App Router), React 19, TypeScript `strict: true` (ban `any`), Tailwind CSS, Shadcn UI, Zustand, TanStack Query, Zod.
  * **Backend (`apps/engine`):** Python 3.11, FastAPI (async), Pydantic v2, Qiskit Aer, PennyLane, Cirq, SQLAlchemy 2.0, Prisma (migrations owner), PostgreSQL 16, Redis 7.
  * **Architecture & File Limits:** Enforce vertical feature folders (`index.ts` / `__init__.py` public exports only; no `utils.ts` or `common.py`); split any file exceeding 200 lines.
  * **Quantum & Security Rules:** Enforce a strict 16-qubit simulator limit (20-qubit hard backend cap), validate all Quantum IR JSON payloads against `docs/SCHEMA.md`, keep all Bloch/statevector math strictly inside `/backend/simulators`, and never run `exec`/`eval` on user code in the API process.
* **2. Token-Saving Protocol**
  * Read ONLY `docs/PROGRESS.md` plus the single documentation file referenced in the active `docs/PLAN.md` task.
  * Edit strictly the files explicitly listed in the active task (maximum 3 files per turn).
  * Prefix shell, build, and test commands with `rtk` whenever available to compress stdout.
  * Output concise code and required status lines only—zero conversational intros, explanations, or closing summaries.
* **3. Mandatory Build -> AI-Test -> Human-Review Loop**
  * **Phase A (Build):** Implement ONLY the single active unchecked task from `docs/PLAN.md` using typed error shapes (`{code, message, details?}`) and env-only config.
  * **Phase B (AI Self-Test):** Automatically write and execute unit tests (`pytest` / `vitest`), strict type/lint checks (`tsc --noEmit`, `ruff`, `mypy`), and the task's `Verify` CLI command (or headless Playwright check for UI). Fix all failures immediately before replying; never mark a task complete with failing checks.
  * **Phase C (Human Review Gate):** STOP immediately after all tests pass; do NOT proceed to the next task. Output only this 4-line summary and wait for explicit human `"approved"`:
    * `Task ID: [ID]`
    * `Files Changed: [comma-separated paths]`
    * `Test Command & Pass Output: [command -> concise pass result]`
    * `How to Verify in Browser/UI: [exact URL/route and interaction check]`
* **4. Baton Handoff**
  * Execute ONLY after receiving explicit `"approved"` from the user.
  * Check off the completed task (`- [x]`) in `docs/PLAN.md`.
  * Append a 2-line status entry (Task ID, summary, commit/test status) to `docs/PROGRESS.md`.
  * Prompt the user to commit the verified changes to Git before starting a fresh session for the next task.