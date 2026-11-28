# SCHEMA.md — Quantum Learning Platform

## 1. Database (PostgreSQL)

```sql
CREATE TYPE role_t AS ENUM ('student','instructor');
CREATE TYPE framework_t AS ENUM ('qiskit','pennylane','cirq');
CREATE TYPE tutor_mode_t AS ENUM ('explain','debug','optimize');

CREATE TABLE users (id UUID PRIMARY KEY DEFAULT gen_random_uuid(), email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  role role_t NOT NULL DEFAULT 'student', password_hash TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE TABLE modules (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT UNIQUE NOT NULL,            -- qubits|superposition|entanglement|grover|shor
  title TEXT NOT NULL, order_idx INT NOT NULL, prerequisites UUID[] NOT NULL DEFAULT '{}');

CREATE TABLE lessons (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  module_id UUID NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
  slug TEXT NOT NULL, title TEXT NOT NULL, order_idx INT NOT NULL, content_md TEXT NOT NULL,
  starter_circuit JSONB,                -- Quantum IR (Section 2)
  UNIQUE (module_id, slug));

CREATE TABLE circuits (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  lesson_id UUID REFERENCES lessons(id), title TEXT NOT NULL,
  ir JSONB NOT NULL, ir_version TEXT NOT NULL DEFAULT '1.0',  -- canonical source of truth
  code_qiskit TEXT, code_cirq TEXT, code_pennylane TEXT, num_qubits INT NOT NULL, depth INT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE TABLE simulations (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  circuit_id UUID REFERENCES circuits(id) ON DELETE SET NULL,
  backend framework_t NOT NULL, shots INT NOT NULL DEFAULT 1024, seed INT,
  statevector JSONB,                    -- [[re,im],...] little-endian
  counts JSONB NOT NULL,                -- {"00":512,"11":512}
  bloch JSONB,                          -- [{qubit,x,y,z,purity}]
  exec_ms INT NOT NULL, status TEXT NOT NULL DEFAULT 'ok', error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE TABLE challenges (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  author_id UUID NOT NULL REFERENCES users(id), lesson_id UUID REFERENCES lessons(id),
  title TEXT NOT NULL, desc_md TEXT NOT NULL, starter_ir JSONB NOT NULL,
  test_cases JSONB NOT NULL,            -- TestCase[] below
  max_score INT NOT NULL DEFAULT 100, difficulty SMALLINT NOT NULL DEFAULT 1 CHECK (difficulty BETWEEN 1 AND 5));

CREATE TABLE submissions (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  challenge_id UUID NOT NULL REFERENCES challenges(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  framework framework_t NOT NULL, ir JSONB NOT NULL,
  results JSONB NOT NULL,               -- [{testId,passed,score,actual?}]
  passed BOOLEAN NOT NULL, score INT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE TABLE ai_tutor_logs (id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  circuit_id UUID REFERENCES circuits(id) ON DELETE SET NULL,
  lesson_id UUID REFERENCES lessons(id) ON DELETE SET NULL,
  mode tutor_mode_t NOT NULL, prompt TEXT NOT NULL,
  response JSONB NOT NULL,              -- {message,suggestedIr?,metrics?,verified}
  skill_gaps JSONB NOT NULL DEFAULT '[]', -- personalized: [{skill,confidence 0-1}]
  model TEXT NOT NULL, tokens_in INT, tokens_out INT, latency_ms INT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE INDEX ON circuits (user_id, updated_at DESC); CREATE INDEX ON simulations (user_id, created_at DESC);
CREATE INDEX ON submissions (challenge_id, user_id); CREATE INDEX ON ai_tutor_logs (user_id, created_at DESC);
```

`challenges.test_cases[]` item:
```json
{"id":"t1","type":"counts|fidelity|gate_budget","expected":{"00":0.5,"11":0.5},"tolerance":0.05,"weight":50,"hidden":false}
```

## 2. Quantum Circuit IR (JSON Schema v1.0)

Qubit 0 = least significant bit (little-endian). Controlled gate = base `gate` + `controls`. Angles in radians. `col` = UI layout only; code parsers regenerate it.

```json
{"$schema":"https://json-schema.org/draft/2020-12/schema","title":"QuantumCircuitIR",
 "type":"object","additionalProperties":false,"required":["version","qubits","cbits","ops"],
 "properties":{"version":{"const":"1.0"},
  "qubits":{"type":"integer","minimum":1,"maximum":20},
  "cbits":{"type":"integer","minimum":0,"maximum":20},
  "meta":{"type":"object"},
  "ops":{"type":"array","items":{"$ref":"#/$defs/op"}}},
 "$defs":{"idx":{"type":"integer","minimum":0},
  "op":{"type":"object","additionalProperties":false,"required":["id","gate","targets"],
   "properties":{"id":{"type":"string"},
    "gate":{"enum":["h","x","y","z","s","sdg","t","tdg","rx","ry","rz","p","u","swap","measure","reset","barrier"]},
    "targets":{"type":"array","minItems":1,"uniqueItems":true,"items":{"$ref":"#/$defs/idx"}},
    "controls":{"type":"array","uniqueItems":true,"items":{"$ref":"#/$defs/idx"}},
    "params":{"type":"array","items":{"type":"number"}},
    "cbits":{"type":"array","items":{"$ref":"#/$defs/idx"}},
    "col":{"type":"integer","minimum":0}}}}}
```

Example — Bell state (`h` q0, `cx` q0→q1, measure):
```json
{"version":"1.0","qubits":2,"cbits":2,"ops":[{"id":"a1","gate":"h","targets":[0],"col":0},
 {"id":"a2","gate":"x","controls":[0],"targets":[1],"col":1},
 {"id":"a3","gate":"measure","targets":[0,1],"cbits":[0,1],"col":2}]}
```

## 3. FastAPI Contracts

Auth: `Authorization: Bearer <JWT>`. `circuit` = exactly one of `{"ir": IR}` or `{"code": "<source>"}`.
Error: `{"error":{"code":"INVALID_IR","message":"...","details":{}}}` — `400 INVALID_IR` · `401` · `403` · `404` · `408 SIM_TIMEOUT` · `413 QUBIT_LIMIT` · `422 CODE_PARSE_ERROR` · `429`

### POST /api/simulate
```json
// Request
{"framework":"qiskit|pennylane|cirq","circuit":{"ir":{}},"shots":1024,"seed":42,
 "options":{"statevector":true,"bloch":true,"noise":null}}
// Response 200
{"simulationId":"uuid","framework":"qiskit",
 "ir":{},                       // normalized IR; syncs GUI when code supplied
 "counts":{"00":512,"11":512},
 "statevector":[[0.7071,0],[0,0],[0,0],[0.7071,0]],  // terminal measures stripped
 "bloch":[{"qubit":0,"x":0,"y":0,"z":0,"purity":0.5}], // |r|<1 if entangled
 "execMs":42}
```
Limits: `shots` 1–100000 · qubits ≤ 20 · 10 s timeout · sandboxed, no network.

### POST /api/ai/tutor
```json
// Request
{"mode":"explain|debug|optimize","framework":"qiskit","circuit":{"ir":{}},
 "question":"Why is output not 50/50?","error":null,"lessonId":null,"hintLevel":1}
// Response 200
{"logId":"uuid","mode":"debug","message":"markdown",
 "suggestedIr":{},              // null for explain
 "verified":true,               // suggestion simulated before return
 "metrics":{"before":{"depth":6,"gates":9},"after":{"depth":4,"gates":7}}, // optimize only
 "skillGaps":[{"skill":"entanglement","confidence":0.4}],"nextLessonId":null}
```
`hintLevel` 1–3 (3 = full solution; instructor may cap).

### POST /api/challenges/grade
```json
// Request
{"challengeId":"uuid","framework":"qiskit","circuit":{"ir":{}}}
// Response 200
{"submissionId":"uuid","passed":false,"score":50,"maxScore":100,
 "results":[{"testId":"t1","passed":true,"score":50,"hidden":false,"actual":{"00":0.49,"11":0.51}},
  {"testId":"t2","passed":false,"score":0,"hidden":true,"message":"Fidelity below threshold"}],
 "execMs":88}
```
Hidden tests omit `actual`. Score = sum of passed weights scaled to `maxScore`.
