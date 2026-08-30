# Implementation Plan: PrintSeal 0.1.0

## Overview

Build a small dependency-free Python CLI that turns real 3D-printer G-code into a deterministic, machine-policy-aware safety report. Complete local product quality first, then attempt public GitHub publication and anonymous remote verification.

## Architecture Decisions

1. Standard-library runtime: the tool remains easy to install and safe to run offline.
2. Explicit event/state simulation: rules consume parsed command events and the current modal state, so findings can cite the exact line that caused them.
3. Policy is the only machine-specific source of truth: no hidden printer profile, implicit bed size, or compatibility fallback.
4. Read-only by design: no code path writes the input file or contacts a printer.
5. One acceptance command: local and CI quality gates call `python scripts/check.py`.

## Task List

### Phase 1: Foundation

- [ ] Task 1: Create package metadata, typed domain model, spec, fixtures, and test harness.
- [ ] Task 2: Implement line tokenizer and modal-state simulator with parser tests.

### Checkpoint: Foundation

- [ ] Parser tests pass and malformed input fails clearly.
- [ ] No runtime dependency is required.

### Phase 2: Core audit path

- [ ] Task 3: Implement policy rules and deterministic report model.
- [ ] Task 4: Implement CLI text/JSON/Markdown reporters and real fixture integration tests.

### Checkpoint: Core Features

- [ ] Clean and suspicious fixtures produce expected exit codes and line evidence.
- [ ] Missing/invalid inputs produce exit code 2.

### Phase 3: Ship quality

- [ ] Task 5: Add README, license, CI, packaging, and the single acceptance script.
- [ ] Task 6: Run the gate, review the final diff, fix root causes, commit, tag, and attempt remote publication.

### Checkpoint: Complete

- [ ] Full local gate passes from a clean temporary install.
- [ ] Remote repository, CI, tag, release asset, anonymous install/run, and Gmail are verified or the exact external blocker is reported.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| G-code dialects differ | Medium | Keep unknown firmware commands as explicit warnings and document scope |
| Relative/absolute modal state is wrong | High | Test transitions and assert accumulated positions/extrusion |
| Safety report overclaims | High | Read-only disclaimer, evidence lines, and explicit physical-validation limitation |
| Package tooling unavailable offline | Medium | Keep runtime stdlib-only; use already-installed build tools where possible and report dependency failure honestly |
| GitHub authentication remains invalid | High | Finish local release gate first; try supported re-authentication only, never bypass credentials |

## Open Questions

None blocking implementation.
