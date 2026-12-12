# Truss Evaluator handover

Updated 2026-12-11 after comprehensive audit and verification.

## Phase 1 handover (historical)

The project runs as a FastAPI engineering backend and React/TypeScript/Vite frontend. Students select difficulty and problem type, generate a truss, and reveal a checked solution. There is no answer-entry workflow.

Eight families are supported: Warren, Pratt, Howe, gable, polygonal, crossing, diamond and K-braced. Applied point loads are nonzero and axis-aligned. Geometry dimensions use metres, forces kN, positive y upward, and positive axial member force means tension. Supports are one pin and one vertical roller.

## Completed

- Separated immutable structural model, matrix assembly, analysis, generation and worked-solution code across `backend/model.py`, `backend/equilibrium.py`, `backend/truss.py`, `backend/generator.py` and `backend/worked.py`.
- Generator performs bounded retries and checks determinate full-rank geometry, conditioning, connectivity, intersections, loads and solution residuals. Difficulty uses a documented load and geometry score.
- Added targeted reactions, joints, sections, zero-force and mixed practice. Section tasks select a verified three-member cut. Worked solution includes equations, answers, reactions and optional joint/section diagrams.
- Added versioned problem links (`v1.<seed>.<difficulty>.<family>.<task>`), API load validation, frontend response checks and recoverable display errors.
- SVG includes scaled/fitted diagrams, force legend and identifiers, dimensions, joint-coordinate table, enlarged view and collision-aware annotation placement.
- Added independent unit-stiffness displacement audit and deterministic replay fixture.
- Removed decorative scratch workspace. No answer submission API or input exists.

## Current architecture

- `backend/model.py` defines joints, members, supports, loads and truss data.
- `backend/equilibrium.py` assembles signed joint equilibrium equations.
- `backend/truss.py` validates structures and solves reactions/member forces.
- `backend/worked.py` constructs joint and section derivations.
- `backend/generator.py` chooses seeded geometry, loads, difficulty and retries.
- `backend/main.py` exposes versioned problem/solution APIs. `backend/schemas.py` validates API contracts.
- `backend/audit.py` independently checks the production solution through the displacement method.
- `frontend/src/api.ts` handles API and response validation. `frontend/src/main.tsx` owns workflow. `frontend/src/components/TrussDiagram.tsx`, `diagramLayout.ts`, and `geometryDimensions.ts` render SVG and annotations.

## Verification completed

- Backend suite: **209 passed**, one upstream Starlette/httpx test-client deprecation warning.
- Deterministic audit: **5,040 accepted** problems over 8 families × 3 difficulties × 210 seeds. There were 364 difficulty-score rejections and no topology, numerical, retry exhaustion, or solver disagreement failures. Maximum independent force difference was `7.71e-13 kN`.
- Frontend production build passed.
- Edge browser suite passed 16 family/viewport cases at 1280 and 390 px, plus replay, generation, selection, reveal/hide, arrows, SVG text overlap and invalid-link checks. Screenshots were inspected for pitched, crossing, diamond and mobile cases.
- Benchmark details, tolerances, family rejection counts and dependency review are in `AUDIT.md`.

## Known limitations and outstanding verification

- Version 1 replay has one golden fixture. Historical unversioned seeds have no compatibility promise. Changes affecting generation or selection must preserve v1 behavior or introduce a new version.
- Difficulty thresholds are engineering heuristics, not calibrated against CIV100 student performance.
- Browser fixtures cover representative deterministic cases. They do not prove collision-free placement for every seed, especially section reactions and cut-force labels. Dense mobile diagrams may need enlargement.
- The bilateral pin/roller model does not model uplift, buckling, material failure or member bending.
- Performance data is local microbenchmark data, not a concurrent load test.
- `backend/requirements.txt` uses compatible ranges rather than a backend lock file. The frontend lock file is committed.
- The final CI workflow was edited to include browser tests. Confirm GitHub Actions YAML and Chromium installation under its Linux runner.
- Review the current uncommitted diff before commit. No commit or deployment has been made.

## Prioritized next steps

1. **Confirm CI workflow end to end.** Check `.github/workflows/ci.yml`; verify working directories for Python test dependencies, browser launch, Chromium install and `TEST_PYTHON`.
2. **Protect v1 replay.** Add representative golden fixtures by family and problem type before changing generator sequencing. Relevant files: `backend/test_api.py`, `backend/generator.py`, `backend/main.py`.
3. **Extend visual regression coverage.** Add section diagrams, multi-load corner cases and additional deterministic seeds, then inspect screenshots. Relevant files: `frontend/tests/browser.mjs`, `frontend/src/components/TrussDiagram.tsx`.
4. **Calibrate difficulty.** Have CIV100 instructors/students review score bands and representative problems. Relevant file: `backend/generator.py`.
5. **Review deployment dependency policy.** Decide whether to lock backend production and development dependencies. Relevant files: `backend/requirements.txt`, `backend/requirements-dev.txt`.

## Run and test commands

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Backend and independent audit:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m backend.audit
```

Frontend build and browser checks from `frontend`:

```powershell
npm run build
node tests/browser.mjs
```

The browser suite uses installed Edge by default. Set `TEST_BROWSER=chromium` after installing Playwright Chromium. Set `TEST_PYTHON` to the absolute project interpreter when the default path does not apply.

## Phase 1 resume point (historical)

Start with the uncommitted `git status` and `.github/workflows/ci.yml`. The last full verification passed locally, but the final CI workflow edit still needs validation in its target Linux runner. Make only fixes needed to get CI green, rerun its commands, then summarize the resulting diff. Do not repeat the 5,040-case stress audit unless generator or solver behavior changes.

## Phase 2 handover

The browser now generates v2 exercises across 14 families. Six additions cover tapered cantilevers, overhangs, inversion including triangular profiles, polygonal bowstrings, hybrid K panels and irregular triangulation. Original v1 links replay their original loads, geometry, bearings and requested members. The engineering model uses metres, kN and counterclockwise-positive moments.

| Responsibility | Files |
|---|---|
| Frozen v1 templates and seeded generation | `backend/generator.py` |
| V2 geometry, tangent supports, exterior ray clearance, contact-compatible loads, local zero rules, difficulty and shape signature | `backend/advanced.py` |
| Support orientation and reaction basis, equilibrium assembly, full-rank/contact/residual checks | `backend/model.py`, `backend/equilibrium.py`, `backend/truss.py` |
| Joint and section equations, retained side, moment center and known forces from an earlier cut | `backend/worked.py` |
| Versioned generation and replay, target member lists and response contracts | `backend/main.py`, `backend/schemas.py`, `frontend/src/api.ts` |
| Recent shape history, selection, solution reveal and replay links | `frontend/src/main.tsx` |
| Rotated bearings, rockers, exterior arrows, cut FBDs, dimension recovery and text tracks | `frontend/src/components/TrussDiagram.tsx`, `geometryDimensions.ts`, `diagramLayout.ts` in the same directory |
| Independent constrained stiffness solver, replay and analytical fixtures, stratified stress and performance measurements | `backend/audit.py`, `backend/audit_v2.py`, `backend/test_advanced.py`, `backend/test_api.py` |
| Real-browser regression suite and local screenshot output | `frontend/tests/browser.mjs`, ignored `frontend/.artifacts/` |

**Verification checkpoint.** The 209-test baseline increased to 231 passing tests. The v2 audit accepted 10,080 of 11,709 candidates without exhausted requests or disagreements outside tolerance. It found 2,879 vertically offset support pairs, 699 double overhangs and 1,344 two-cut exercises. An independent stiffness formulation agreed within 1.145e-10 kN. The engineering report gives counts and rejection reasons for every family, contact orientations, measured repetition and timings. Browser regression covers 88 version/family/viewport combinations and the generation/replay/solution workflow. Screenshots include two retained free bodies per added family at desktop width.

**Resume and verify.** From the repository root use the existing environment and start the API and frontend in separate terminals using the commands above. Run `.\.venv\Scripts\python -m pytest -q` and `.\.venv\Scripts\python -m backend.audit_v2` for mechanics, then `npm run build` and `node tests/browser.mjs` from `frontend`. See the README for installation and browser selection. Changes remain in the working tree.

1. Review the local changes and run the existing Linux CI workflow in its intended environment. Local verification used Windows and Edge. Relevant files are `.github/workflows/ci.yml`, `frontend/tests/browser.mjs` and the backend requirements.
2. Broaden visual comparisons beyond seed 42, especially wall bearings, closely spaced interior elevations and compact retained free bodies. At 360 px the fitted overview is small; the enlarged view and exact coordinate table support detailed reading. Start with `frontend/src/components/TrussDiagram.tsx`, `geometryDimensions.ts` and `frontend/tests/browser.mjs`.
3. Evaluate the difficulty bands and local zero-rule explanations against student work. Current geometry signatures detect equivalent normalized shapes and allow repeats after a bounded redraw budget. Hybrid families cover a subset of possible web combinations. Start with `backend/advanced.py`, `backend/worked.py` and `backend/audit_v2.py`. Make a new generator version before changing accepted v2 seed behavior.
