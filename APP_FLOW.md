# APP_FLOW.md — Routes & User Journeys

## 1. Route Map
| Route | Screen | Primary User | Key API |
|---|---|---|---|
| `/` | Landing | All (public) | none |
| `/learn` | Curriculum & Adaptive Path | Student | modules, `skillGaps` |
| `/learn/[moduleId]` | Split-screen Lesson + Mini-Circuit | Student | `POST /api/simulate` |
| `/studio` | Full Quantum IDE | Student, Researcher | `/api/simulate`, `/api/ai/tutor` |
| `/challenges` (+ `/[id]`) | Auto-graded problems | Student | `POST /api/challenges/grade` |
| `/dashboard` | Progress (student) / Cohort analytics (instructor) | Student, Instructor | analytics |
- All routes except `/` require auth; role decides `/dashboard` view.
- Deep link: `/studio?circuit=<id>` loads a saved circuit; `/studio?lesson=<id>` loads the lesson starter circuit.

## 2. Screens

### `/` Landing
- Hero: live auto-playing Bell-state demo (Bloch sphere + histogram), CTA "Start Learning" → `/learn`.
- Sections: 5 modules overview, Studio preview, instructor pitch, sign-in/up.

### `/learn` Curriculum & Adaptive Path
| Zone | Content |
|---|---|
| Header | Overall progress bar, streak |
| Path graph | Module cards: Qubits → Superposition → Entanglement → Grover → Shor; locked/in-progress/done |
| "Recommended next" | AI-picked lesson from `skillGaps` + reason chip (e.g. "Weak: entanglement") |
- Locked modules show unmet prerequisite on hover.

### `/learn/[moduleId]` Lesson + Mini-Circuit
- Left (50%): Markdown lesson, lesson stepper, quiz at end.
- Right (50%): mini-circuit canvas (≤3 qubits), Run, Bloch/histogram toggle, "Open in Studio".
- Actions: Run, Reset to starter, Ask Tutor (inline hint), Next lesson.
- Completion gate: quiz ≥70% → unlocks next lesson, updates adaptive path.

### `/studio` Quantum IDE
| Region | Content |
|---|---|
| Top bar | Circuit name, Save, Share, Import/Export (QASM), Backend selector (Qiskit Aer / PennyLane / Cirq), qubit count, shots, Run |
| Left | Gate palette (drag source), grouped: Single, Rotation, Multi, Measure |
| Center | Circuit canvas ⇄ Code editor (split/tabbed), bidirectional sync via IR |
| Right | Visualizer tabs: Bloch · Statevector · Histogram · Circuit |
| Drawer | AI Tutor: Explain / Debug / Optimize, prompt box, apply-suggestion diff |
- Sync badge: `Synced` / `Out of sync` (parse error).
- Run flow: validate IR → loading state → populate all tabs → store simulation.
- Tutor suggestion shown as diff; "Apply" updates IR; "verified" badge if simulation-checked.
- Backend compare: run on 2 backends → side-by-side histogram.

### `/challenges`
- List: filter by module/difficulty, status (todo/attempted/solved), score.
- Solver: problem statement (left), mini-Studio (right), Submit → graded results list.
- Result panel: per-test pass/fail; hidden tests show message only; score ring; "Get hint" (tutor, hint level 1–3).

### `/dashboard`
| View | Content |
|---|---|
| Student | Module progress, challenge scores, skill-gap radar, recent circuits, tutor history |
| Instructor | Class selector, cohort completion heatmap, per-student table, common-errors list, assign module/challenge, set tutor hint cap, CSV export |

## 3. Core Journeys
| Persona | Steps |
|---|---|
| New student | `/` → sign up → `/learn` → Qubits lesson → run mini-circuit → quiz → recommended next |
| Student building | Lesson → "Open in Studio" → drag gates → toggle code → Run → Bloch tab → ask Tutor |
| Challenge solver | `/challenges` → pick problem → build circuit → Submit → fix failing test → resubmit |
| Researcher | `/studio` → paste Cirq code → sync to GUI → run on Aer + PennyLane → compare → export |
| Instructor | `/dashboard` → create class → assign Grover module → monitor cohort → export grades |

## 4. Error, Limit & Timeout States
| Trigger | UI | Recovery |
|---|---|---|
| Qubits 17–20 | Amber banner + confirm dialog: "Above 16 qubits, statevector/Bloch are heavy and may slow your browser." | Continue (histogram-only, server-run) or reduce qubits |
| Qubits >20 | Rose alert; Run disabled; palette add-qubit disabled | Reduce qubits; "Why this limit?" tooltip |
| Sim timeout (408, 10 s) | Inline panel + toast | Retry with fewer shots/qubits |
| Code parse error (422) | Editor squiggles; badge `Out of sync`; last valid IR kept | Fix code; GUI stays editable |
| Invalid IR (400) | Highlight offending gate on canvas | Remove/edit gate |
| Rate limited (429) | Run disabled with countdown | Auto re-enable |
| Tutor failure/slow | Skeleton → retry button; unverified suggestions flagged | Retry; continue manually |
| Session expired (401) | Re-auth modal; draft preserved | Sign in again |
| Offline | Top banner; local draft autosave | Auto-sync on reconnect |
| Backend unavailable | Selector marks backend degraded | Switch backend |
| 404 route/module | Empty state with link to `/learn` | Navigate |
- Limits mirror SCHEMA.md: hard cap 20 qubits, 10 s timeout, 100k shots.
