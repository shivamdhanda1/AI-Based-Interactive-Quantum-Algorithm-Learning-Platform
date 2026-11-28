# DESIGN.md — "Quantum Lab" UI System

## 1. Principles
- Dark-mode-first; light mode is a token swap, not a redesign.
- Scientific, calm, high-signal: minimal chrome, data is the hero.
- Color encodes meaning (state, gate type); never color alone — always pair with label/icon.

## 2. Color Tokens (Tailwind)
| Token | Class | Hex | Use |
|---|---|---|---|
| bg-base | `bg-slate-950` | `#020617` | App background |
| bg-surface | `bg-slate-900` | `#0f172a` | Panels, cards |
| bg-raised | `bg-slate-800` | `#1e293b` | Inputs, hover, popovers |
| border | `border-slate-700` | `#334155` | Dividers, outlines |
| text-primary | `text-slate-100` | `#f1f5f9` | Body, headings |
| text-muted | `text-slate-400` | `#94a3b8` | Secondary text |
| quantum-0 / primary | `cyan-400` | `#22d3ee` | Primary actions, \|0⟩, focus |
| quantum-1 / secondary | `violet-400` | `#a78bfa` | \|1⟩, entanglement, AI Tutor |
| primary-hover | `cyan-300` | `#67e8f9` | Hover |
| success | `emerald-400` | `#34d399` | Pass, synced |
| warning | `amber-400` | `#fbbf24` | Qubit warning, out of sync |
| danger | `rose-400` | `#fb7185` | Errors, fail |
- Glow accent: `shadow-[0_0_12px_rgba(34,211,238,0.35)]` (cyan), violet equivalent `rgba(167,139,250,0.35)`.
- Probability/histogram bars: gradient `cyan-400` → `violet-400` by basis-state index.
- Contrast: text on surfaces ≥ 4.5:1 (WCAG AA).

## 3. Gate Color-Coding
| Gate | Color | Hex | Label |
|---|---|---|---|
| Hadamard (H) | `cyan-400` | `#22d3ee` | H |
| Pauli-X | `rose-400` | `#fb7185` | X |
| Pauli-Y | `emerald-400` | `#34d399` | Y |
| Pauli-Z | `blue-400` | `#60a5fa` | Z |
| CNOT (control • / target ⊕) | `violet-400` | `#a78bfa` | • ⊕ |
| Phase / Rotation (S, T, Rx, Ry, Rz) | `fuchsia-400` | `#e879f9` | S T Rx… |
| Measurement | `amber-400` | `#fbbf24` | meter icon |
- Gate block: 40×40 px, `rounded-md`, 1 px border in gate color, `bg` = gate color at 15% opacity, letter in gate color, `font-mono`.
- Wires: `slate-600`, 1.5 px; control links use the gate color.

## 4. Typography
| Role | Font | Size / Weight |
|---|---|---|
| UI, headings, body | Inter | h1 `text-4xl` 700 · h2 `text-2xl` 600 · h3 `text-lg` 600 · body `text-sm` 400 |
| Code, amplitudes, bitstrings, gate labels | JetBrains Mono | `text-sm` 400; ligatures off |
| Captions / axis labels | Inter | `text-xs` 500, `text-slate-400` |
- Tabular numerals (`tabular-nums`) for all probabilities and counts.
- Kets rendered in mono: `|ψ⟩`, `|01⟩`.

## 5. Shadcn UI Rules
- Base: `slate` theme, CSS variables mapped to tokens above; `--radius: 0.5rem`.
- Borders over shadows; elevation = lighter background (`slate-900` → `slate-800`).
- Focus ring: `ring-2 ring-cyan-400 ring-offset-slate-950` on all interactive elements.

| Component | Rule |
|---|---|
| Button | Primary: cyan-400 bg, slate-950 text. Secondary: slate-800 + border. Destructive: rose-400. Run button = primary + glow |
| Tabs | Visualizer tabs; active = cyan underline |
| Sheet | AI Tutor drawer, right side, 400 px, violet-400 top accent |
| Resizable | Studio panes; handle `slate-700`, hover cyan |
| Select | Backend selector with framework icon |
| Dialog / Alert | Qubit-limit confirm (amber), hard limit (rose) |
| Tooltip | Gate descriptions + keyboard shortcut |
| Progress | cyan-400 fill on slate-800 track |
| Toast | Bottom-right; success/error colors above |
| Table / Skeleton | Dashboard tables; skeletons for sim and AI loading |
- Motion: 150 ms ease-out; gate drop snap animation; respect `prefers-reduced-motion`.

## 6. Studio Responsive Layout
| Breakpoint | Layout |
|---|---|
| ≥1280 px (`xl`) | 3 resizable panes: Palette 240 px · Circuit/Code split (flex) · Visualizer 360 px; Tutor drawer overlays right |
| 1024–1279 px (`lg`) | Palette collapses to 56 px icon rail; Visualizer docks at bottom (tabs) |
| 768–1023 px (`md`) | Single workspace with tabs: Circuit · Code · Visualize; palette as bottom Sheet |
| <768 px (`sm`) | Read-only view + Run + results; banner: "Use a larger screen to edit circuits" (responsive web only, no native app) |
- Top bar stays fixed (48 px); Run always visible.
- Circuit canvas scrolls horizontally with sticky qubit labels; code editor min-width 320 px.
- Bloch sphere: square, min 240 px; multi-qubit shown as scrollable grid.
- Touch targets ≥ 44 px on `md` and below; full keyboard navigation for gate placement.
