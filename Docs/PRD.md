# PRD: AI-Based Interactive Quantum Algorithm Learning Platform

| Field | Value |
|---|---|
| Version | 0.1 (MVP) |
| Owner | Principal PM |
| Status | Draft |

## 1. Problem & Vision
- Quantum learning is fragmented: theory (textbooks), tooling (SDKs), and intuition (visuals) live in separate places.
- High barrier: linear algebra + SDK syntax + framework lock-in (Qiskit vs PennyLane vs Cirq).
- Vision: one browser-based environment to learn, build, simulate, visualize, and get AI guidance on quantum algorithms.

## 2. Goals & Non-Goals
**Goals**
- Reduce time-to-first-working-circuit to <10 min for a new learner.
- Make core concepts (superposition, entanglement) visually intuitive.
- Give instructors a way to assign, track, and grade without custom tooling.

**Non-Goals:** see Section 9.

## 3. Target Users
| Persona | Needs | Key Jobs-to-be-Done |
|---|---|---|
| Student | Guided path, intuition, feedback | Learn concepts, complete challenges, debug errors |
| Researcher | Fast prototyping, cross-framework comparison | Build/test circuits, compare backends, optimize depth |
| Instructor | Curriculum, assignment, visibility | Assign modules/challenges, monitor progress, grade |

## 4. MVP Features

### 4.1 Learning Modules
| Module | Content |
|---|---|
| Qubits | State representation, measurement, gates (X, Y, Z, H, S, T) |
| Superposition | Hadamard, probability amplitudes, measurement collapse |
| Entanglement | CNOT, Bell states, GHZ, correlation demos |
| Grover's Algorithm | Oracle, diffusion operator, amplitude amplification |
| Shor's Algorithm | Period finding, QFT, modular exponentiation (small N) |
- Each module: theory text → interactive demo → guided exercise → quiz.
- Prerequisite graph; progress persisted per user.
- Content authored in Markdown/MDX; versioned.

### 4.2 Dual-Mode Circuit Builder
- **GUI mode:** drag-and-drop gates onto qubit wires; add/remove qubits; classical registers; measurement.
- **Code mode:** editor with syntax highlighting, autocomplete, linting.
- **Bidirectional sync:** GUI ↔ code updates in <500 ms; unsupported code constructs flagged, not silently dropped.
- Export/import: OpenQASM 2/3, Qiskit, PennyLane, Cirq.
- Undo/redo, save, share via link.

### 4.3 Multi-Backend Simulation
| Backend | Use | Notes |
|---|---|---|
| Qiskit Aer | Default; statevector, QASM sampler, noise models | Primary |
| PennyLane | Variational/differentiable circuits | `default.qubit` |
| Cirq | Google-ecosystem parity | Cirq simulator |
- Backend selector per run; side-by-side result comparison.
- Configurable shots, seed, optional basic noise model.
- Limit: ≤20 qubits (statevector) for MVP; queued server-side execution with timeouts.
- Sandboxed code execution (no network, resource-capped).

### 4.4 Visualizations
| Visualization | Dim | Purpose |
|---|---|---|
| Bloch sphere | 3D | Single-qubit state, gate rotations (animated) |
| Statevector | 2D | Amplitudes + phases |
| Probability histogram | 2D | Measurement outcome distribution |
| Circuit diagram | 2D | Auto-rendered, step-through execution |
- Step-through mode: visuals update per gate.
- Accessible: color-blind-safe palettes, text alternatives.

### 4.5 AI Tutor
| Capability | Behavior |
|---|---|
| Code generation | NL prompt → circuit/code in selected framework; shown in builder before run |
| Circuit optimization | Suggest depth/gate-count reductions with before/after metrics |
| Debugging | Explain errors, identify logic bugs (e.g., wrong oracle), propose fix |
| Adaptive learning paths | Adjust next module/exercise from quiz + challenge performance |
| Concept Q&A | Context-aware (current module + circuit state) |
- Pedagogy-first: Socratic hints default; full solution on request (instructor-configurable).
- Guardrails: grounded on curated content; verify generated circuits via simulation before presenting; cite module sections.
- Transparency: label AI output; thumbs up/down feedback.

### 4.6 Instructor Dashboard + Coding Challenges
- **Classes:** create class, invite via code/link, roster management.
- **Assignments:** assign modules/challenges with due dates.
- **Analytics:** per-student/cohort completion, scores, time-on-task, common errors.
- **Challenges:** problem statement, starter circuit, hidden test cases (state fidelity / output distribution tolerance), auto-grading, difficulty tags.
- **Instructor controls:** AI tutor mode (hints only / full), challenge authoring, CSV export of grades.

## 5. Functional Requirements (Priority)
| ID | Requirement | Priority |
|---|---|---|
| FR-1 | Email/OAuth auth; roles: student, researcher, instructor | P0 |
| FR-2 | 5 learning modules with progress tracking | P0 |
| FR-3 | GUI + code builder with sync | P0 |
| FR-4 | 3 simulator backends | P0 |
| FR-5 | Bloch, statevector, histogram visuals | P0 |
| FR-6 | AI tutor (all 4 capabilities) | P0 |
| FR-7 | Auto-graded challenges | P0 |
| FR-8 | Instructor dashboard | P0 |
| FR-9 | OpenQASM import/export | P1 |
| FR-10 | Noise-model controls | P1 |
| FR-11 | Cross-backend result diff view | P1 |

## 6. Non-Functional Requirements
| Category | Target |
|---|---|
| Performance | Sim ≤3 s for ≤10 qubits; UI sync <500 ms; AI first token <2 s |
| Scalability | 5k concurrent users; horizontally scaled sim workers |
| Security | Sandboxed execution, rate limits, data encryption at rest/in transit |
| Privacy | FERPA/GDPR-aligned; student data not used for model training without consent |
| Accessibility | WCAG 2.1 AA |
| Compatibility | Latest Chrome, Firefox, Safari, Edge; responsive web |
| Reliability | 99.5% uptime |

## 7. Success Metrics
| Metric | MVP Target |
|---|---|
| Time-to-first-circuit | <10 min (median) |
| Module completion rate | ≥50% for Module 1–3 |
| Weekly active learners (D30 retention) | ≥30% |
| AI tutor helpfulness (thumbs-up) | ≥75% |
| AI-generated circuit validity | ≥90% simulate without error |
| Instructor adoption | ≥20 active classes in first semester |
| Challenge auto-grade accuracy | ≥98% vs. manual review |

## 8. Technical Approach (High-Level)
- **Frontend:** React/TypeScript; Monaco editor; Three.js (Bloch); D3/Plotly (2D).
- **Backend:** Python (FastAPI); job queue + containerized sim workers.
- **Circuit IR:** framework-agnostic internal representation (OpenQASM-compatible) powering GUI↔code sync and backend translation.
- **AI:** LLM via API + RAG over module content; tool-use for simulation verification.
- **Data:** Postgres (users, progress, assignments); object storage (circuits).

## 9. Out of Scope (MVP)
| Item | Rationale |
|---|---|
| Execution on paid physical QPU hardware | Simulators only; cost, queue times, vendor contracts |
| Custom native mobile apps (iOS/Android) | Responsive web only |
| Multi-tenant enterprise billing | No paid tiers/invoicing/SSO-per-tenant in MVP |
- Also deferred: LMS integrations (LTI), real-time collaboration, algorithms beyond Grover/Shor (e.g., VQE, QAOA).

## 10. Risks & Mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| GUI↔code sync drift | High | Single canonical IR; round-trip tests |
| AI hallucinated/incorrect circuits | High | Simulation verification; RAG grounding; fidelity checks |
| Backend semantic differences (gate conventions, qubit ordering) | Med | Normalization layer; cross-backend test suite |
| Compute cost/abuse from code execution | Med | Sandboxing, quotas, qubit cap |
| Shor's complexity overwhelms learners | Med | Small-N demos; staged scaffolding; adaptive pacing |

## 11. Milestones
| Phase | Scope | Duration |
|---|---|---|
| M1 | IR, builder (GUI + code), Aer backend, histogram | 6 wks |
| M2 | PennyLane/Cirq, Bloch/statevector, modules 1–3 | 6 wks |
| M3 | AI tutor, Grover/Shor modules | 6 wks |
| M4 | Challenges, instructor dashboard, beta | 6 wks |
| GA | Hardening, a11y, launch | 4 wks |

## 12. Open Questions
- LLM provider/cost ceiling per active user?
- Free-tier usage limits for sim compute?
- Which instructor LMS integration is first post-MVP?
