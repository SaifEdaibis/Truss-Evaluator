# Truss Evaluator handover

## Frame practice, phase 1

The baseline working tree passed 328 backend tests, the production build and the full Edge suite. It already contained interactive truss practice and grading. Frame practice uses a separate read-only question and solution flow.

The rigid-body solver passed hand-calculated brackets, hinged cantilevers, wall contacts and three-body load transfers before UI integration. The independent cut-body audit accepted 612 deterministic exercises in seven difficulty/family strata. See AUDIT.md for the protocol and measured results. Frame-specific code lives in `backend/frames/` and `frontend/src/frames/`. Header navigation, HTTP transport, bearing symbols, SVG markers and annotation geometry are shared with Trusses.

The completed run passed 339 backend tests, the TypeScript/Vite production build, 14 frame viewport cases, 88 historical truss cases, 20 truss exam cases and the existing interactive workspace and lesson checks. Desktop and mobile Edge captures informed corrections to dimension clearance, label positions and load application on the stepped girder. Start with `f1.0.easy`, `f1.8.medium`, `f1.0.hard` or `f1.1.hard` for representative replays. For future work, prioritize cross-browser visual coverage, instructor calibration of the hand-solution sequence and difficulty, and an additional stable support arrangement with a different solution strategy.

## Worked-solution baseline — 2026-12-16

Reran the existing backend suite (268 passed), production build, and Edge workflow suite (88 historical family/viewport cases and 20 exam cases passed). This completes the interrupted browser run. The educational gap is in the revealed solution: the joint/section drawing, reduced equations and inverse trial prose lack a shared force-by-force representation.

## Paused read-only audit — 2026-12-16

- **Verified this run.** All 268 backend tests passed, with one Starlette test-client deprecation warning. The frontend production build passed. The Edge harness passed the practice workflow, twelve viewport/theme captures, drawing and storage checks, and 88 historical family/viewport cases. It was interrupted on request before confirmation of the final 20 v3 cases. The previous day's completed run is recorded below.
- **Inspected.** Reviewed equilibrium assembly and support normals in `backend/equilibrium.py` and `model.py`, rank/conditioning and equilibrium checks in `truss.py`, derivations in `worked.py`, objective and exterior-load selection in `exam.py` and `advanced.py`, and the SVG/solution rendering paths. The independent verifier in `backend/audit.py:48` uses a stiffness formulation and substitutes results into structured equations. No critical numerical defect was confirmed during this partial review.
- **Leads to verify.** In `backend/exam.py:48`, inspect how much easy/medium/hard objective pools overlap. In `frontend/src/components/TrussDiagram.tsx:127`, distinguish the legacy arrow-placement fallback from the exterior-load guarantee for newer generation. In `backend/exam.py:245`, inverse unit-load derivations become prose; the structured-equation verifier cannot check those displayed substitutions. These are coverage questions pending targeted examples.
- **Resume here.** Run a small fixed-seed sample across v2 families, v3 objectives and all difficulties using `backend.audit.verify`. Record failures, residuals, force disagreements and diversity counts. Finish `node tests/browser.mjs` from `frontend`, inspect representative drawings, and spot-check displayed equations and hints against the model. Then deliver the requested concise audit with verified defects, missing tests, file/function/line references and five prioritized actions. The 2,160-case result below belongs to the earlier audit. No new randomized smoke run or final findings report was completed before pausing.
- **Working tree.** Existing changes were present when this audit started. This checkpoint updates only PROGRESS.md; no application or test source was edited.

## Interactive workspace verification — 2026-12-15

The 14 December pause is archived below. The resumed run completed the production build, 88 historical browser cases and all 20 v3 exam viewport cases on the baseline, then addressed the grading, statistics, drawing and verification items.

- **Engineering and grading.** The grading route and revealed answer table now read the same answer key. This includes transferred beam loads, inverse load magnitudes, locally identifiable zero-force members, axial stress/strain/deformation and factored discrete sizing. Manufactured sizes require an exact match. The backend suite passed 268 tests. The deterministic v3 audit independently checked 2,160 accepted problems, with 351 candidate rejections and a largest force difference of 6.992e-12 kN.
- **Practice records.** Schema version 2 retains first-check outcomes, eventual correctness and whether a student had used assistance at first completion. Editing a checked answer clears its visible feedback. Opening a solution after completion preserves the original independent-completion status. The migration preserves attempts, bookmarks and marks. Ambiguous assistance timing in old completed records stays unknown. The timer panel and statistics distinguish finishing within the deadline from ending a timed attempt.
- **Drawing and accessibility.** A focused drawing supports arrow-key joint/member selection and Enter for retaining a joint. Fixed native SVG text dragging interrupting consecutive student strokes. Touch pan, pointer-centred wheel zoom, fullscreen, fitting, selection, region isolation, freehand drawing, undo and redo have direct Edge coverage. Answer units and per-field feedback are associated with their inputs. Obsolete dashboard CSS was removed.
- **Reliability and QA.** Added analytical moment-arm station fixtures and regression cases for malformed grading responses, failed generation, corrupted and unavailable storage, write quota failures, migration, print media, timed restoration, clipboard sharing and clear/retry behavior. New browser checks are in `frontend/tests/review.mjs` and `frontend/tests/workspace.mjs`. See `backend/test_practice.py` for API fixtures.
- **Running it.** Start the FastAPI and Vite servers using the Windows commands in the next checkpoint or README.md. For verification run `.\.venv\Scripts\python.exe -m pytest -q` from the root, then `npm run build` and `node tests/browser.mjs` from `frontend`. Run `.\.venv\Scripts\python.exe -m backend.audit_exam` from the root for the independent corpus.
- **Final result.** The final TypeScript/Vite production build and full Edge command both exited zero. The expanded practice checks, 88 historical cases and 20 v3 exam cases passed. The final ten-mount hard-diagram sample averaged 19.27 ms.
- **Review evidence.** Local screenshots are in `frontend/.artifacts/`. See `workspace-after-1440-light.png`, `workspace-after-390-dark.png`, `review-beam-dark.png`, `review-section-dark.png`, `crossing-360.png` and `cantilever-cut-0.png`. The full regression also saves per-family diagrams and cut figures. More detail is in AUDIT.md.
- **Remaining scope.** Test real iOS Safari, Firefox and screen-reader interaction. Edge device emulation covers touch and viewport layout; no formal WCAG conformance assessment has been performed. Dense phone diagrams can require zoom for their labels. Written free-body justifications still require comparison with the worked solution. Historical records cannot recover attempts at individual answers that the earlier schema discarded. Student trials are needed to calibrate difficulty. No deployment or push was requested.

## Archived pause — interactive practice workspace, 2026-12-14

**Paused at the user's request during final verification.** The current product includes answer entry and local practice management. Earlier handovers below describe previous versions. Work is in the local working tree alongside the pre-existing v3 exam-generator changes. Preserve both sets of changes, including untracked source and test files. Nothing was deployed or pushed during this iteration.

### What was implemented

| Area | Changes and files |
| --- | --- |
| Engineering and replay | Reused the FastAPI model, equilibrium solver, v1/v2 generators, v3 exam generator and worked equations. This UI iteration did not change their numerical algorithms. Historical and current IDs remain the basis for generation, checking and sharing. Direct point loads remain axis-aligned. Inclined support reactions and diagonal members remain supported. |
| Grading API | Added public answer-field descriptors and `POST /api/check/{problem_id}`. The server reconstructs the versioned problem and checks only submitted fields. It returns correctness per component. Fields cover signed support reactions, member magnitudes and classifications, zero-force member sets, beam reactions, inverse loads and axial material/design results. The v3 public question no longer gives away the requested zero-force set. See `backend/practice.py`, `backend/main.py`, `backend/schemas.py`, `backend/test_practice.py` and `frontend/src/api.ts`. |
| Question generation controls | A difficulty and category determine the available concept focus via `GET /api/concepts`. The v3 endpoint chooses a compatible seed for a requested focus while preserving ordinary replay from that seed. The UI carries the concept in the shared URL, keeps bounded recent fingerprints and retains historical family selection. |
| Workspace | Replaced the intro/dashboard with a question above the diagram, right-hand generation controls, an answer section and collapsible learning tools. Added a local theme preference with system default, print styles, visible focus states, utilities, recoverable error messages and compact responsive layouts. Main files are `frontend/src/main.tsx`, `workspace.css` and existing `style.css`. |
| Drawing | Added fitted SVG bounds measured from rendered content, zoom, pointer-centred wheel zoom, pan, fit/reset and fullscreen. Joint/member selection and solution-step highlighting use the same diagram. FBD tools can emphasize a selected joint region, draw labelled assumed forces/reactions and section lines, add text, undo, redo and clear. Student marks are separate from the structural model. See `frontend/src/components/DrawingView.tsx` and `TrussDiagram.tsx`. |
| Dimensions | Retained chained dimensions and recoverable straight-chord elevations, consolidated repeated horizontal spacing, and added moment-arm-specific station selection for single-pin/single-bearing reaction questions. A horizontal load needs a vertical moment arm, and a vertical load needs a horizontal one. Complete coordinates remain available for inspection. See `geometryDimensions.ts`. |
| Learning | Added individual and whole-question submission, component feedback, progressive hints, formula reference and a per-attempt scratchpad. Worked solutions have step navigation, an expandable summary, joint/section free bodies where supplied, and diagram highlights. See `AnswerPanel.tsx`, `PracticeTools.tsx` and `WorkedSolution.tsx` in `frontend/src/components`. |
| Local practice | Added versioned browser storage, attempt history, bookmarks, resume versus retry, active-question recovery, saved answers, notes, annotations, preferences, practice statistics and a local question-quality note. Timed practice starts a fresh attempt, uses a stored deadline, locks hints/solutions while active, and preserves progress across refresh. Sharing copies a replay URL without private practice data. See `frontend/src/practice.ts` and `main.tsx`. |
| Tests and visual evidence | Added backend grading/filter regressions and `frontend/tests/workspace.mjs`. Updated the historical browser harness for answer entry, the main drawing selector and a fitted viewBox with a nonzero origin. Fixed a real mobile horizontal overflow in the answer panel. |

### Verification completed at pause

- Baseline backend suite: **254 passed**. After the practice API and regression additions: **264 passed, 0 failed**, with one upstream Starlette test-client deprecation warning.
- The production build passed after correcting a mismatched SVG wrapper. The last successful build preceded subsequent dimension-selection, UI and test edits. **Run the production build again on this exact tree.**
- The final Edge run passed the new practice workflow and all twelve viewport/theme screenshots. It also passed **88 historical family/version/viewport cases** and their student workflow. The hard-diagram mount sample averaged **9.27 ms** over ten mounts. The run was stopped on request before confirmation of the final 20 v3 exam viewport cases. The complete browser command therefore has **no final passing exit status** at this checkpoint.
- Workspace checks exercised selection, zoom/fit, adding and undoing/redoing a text annotation, wrong individual answers, correct whole-question submission, hints, solution reveal, bookmark/resume, scratchpad and mark restoration, timed expiry across refresh, concept filtering and shared-ID replay. Grading was observed to complete without fetching the solution. Some interactions still need direct coverage below.
- Before screenshots exist at `frontend/.artifacts/workspace-before-{1440,390}.png`. After screenshots are `workspace-after-{1920,1440,1280,940,768,390}-{light,dark}.png` in the same ignored directory. Heights were 1080, 900, 720, 800, 1024 and 844 respectively. Manually inspected the desktop baseline, desktop light, tablet light and phone dark examples. The before and after captures use different questions; use the same ID for a controlled visual comparison.
- The earlier 2,160-problem independent v3 audit and earlier 20-case v3 browser result belong to the generator checkpoint below. Neither was rerun to completion as part of the final UI checkpoint.

### Resume in this order

1. **Close the verification gap.** Run the backend suite, final production build and entire Edge harness using the commands below. Let the harness reach its final “20 exam viewport cases” message and exit zero. Inspect any failing ID and viewport before changing tests. Relevant files are `frontend/tests/browser.mjs`, `frontend/tests/workspace.mjs`, `backend/test_practice.py` and `frontend/src/components/TrussDiagram.tsx`.
2. **Check grading and statistics edge cases.** Extend API fixtures to check every beam/design/deformation field, discrete sizes, zero magnitudes, reversed member-pair names, v1/v2 grading, invalid submissions and duplicate submissions. Natural-language justifications and method choices currently require student comparison with the worked solution. Verify independently solved status at completion: the current statistics read mutable hint/reveal flags, so reviewing a solution after completing it can change the reported independent-completion count. Review first/latest versus eventual correctness after an answer is edited, elapsed-time interpretation, timed performance summaries and history retention. Files: `backend/practice.py`, `backend/test_practice.py`, `frontend/src/practice.ts`, `components/PracticeTools.tsx`, `main.tsx`.
3. **Verify drawing and instructional correctness.** Add moment-arm sufficiency fixtures for horizontal, vertical and inclined bearings and for loads above/below the pin. Verify that full geometry stays available for two-pin, member and material problems. Exercise pan, wheel, fullscreen, pointer capture, touch, keyboard selection, force/reaction arrows, region isolation, section lines, fit after zoom and marks after reopening a problem. Current region isolation fades discarded geometry and student arrows are freehand assumptions. Audit the corresponding field labels, support-normal signs and solution-step highlights for joints, cuts, inverse and material problems. Files: `DrawingView.tsx`, `TrussDiagram.tsx`, `geometryDimensions.ts`, `WorkedSolution.tsx`, `frontend/tests/workspace.mjs`.
4. **Finish resilience, accessibility and visual review.** Test corrupted/unavailable/full local storage, retry/clear and bookmarked-history behavior, interrupted requests, theme restoration and timer expiry after returning from a background tab. Review keyboard-only and screen-reader workflows, mobile tool wrapping, dark beam/cross-section figures, printed questions, clear-data focus and shortcut conflicts. Test Firefox/Safari or explicitly record their availability. The current concept selector supports one compatible focus at a time. No formal WCAG conformance assessment has been made. Files: `practice.ts`, `main.tsx`, `workspace.css`, `ExamFigures.tsx`, `tests/workspace.mjs`.
5. **Finish maintenance and documentation.** After regression checks, remove obsolete dashboard styling from `frontend/src/style.css`, review the boundaries of `main.tsx` and make sure persistence/versioning is documented. Update `README.md` and `AUDIT.md` for grading, timed practice, theme/shortcut controls, local data retention and final test outcomes. Review the diff and untracked source files before committing. Keep ignored screenshot output local unless selected for a review.

### Run locally and verify (Windows PowerShell)

From the repository root, start the API in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

In a second terminal, start the frontend and open `http://localhost:5173`:

```powershell
cd frontend
npm run dev
```

For verification with the existing environment and installed Edge, start at the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm run build
node tests/browser.mjs
```

The browser harness starts its own local test servers on ports 18131 and 15173 and writes ignored artifacts. For dependency installation or an alternate browser/Python executable, use README.md. A useful starting URL is `http://localhost:5173/?problem=v3.0.medium.reactions` for signed wall-support reactions, or `?problem=v3.9.hard.mixed` for beam transfer and sizing.

---

The following entries preserve the earlier implementation history.

## Exam generator checkpoint

The working tree adds a v3 objective-first item generator, separate beam and axial-section calculations, two-pin equilibrium and a mixed exam interface. Historical v1 and v2 endpoints and generator modules remain available. The baseline passed 231 backend tests and 88 browser cases. Current verification uses `backend/test_exam.py`, `python -m backend.audit_exam` and the local browser harness. See the final exam verification entry below for outcomes.

### Final exam verification and handover

**Verified locally.** 254 backend tests passed. The production build passed. The final Edge run passed 88 historical and 20 exam viewport cases plus the selection/reveal workflow. An intermediate run timed out during navigation while sources were being edited. The final run used the finished source. The independent audit accepted 2,160 exercises across 18 objectives, 380 engineering fingerprints, 320 normalized shapes and 13 structural configurations. Full counts, rejection reasons and timings are in AUDIT.md.

**Where to resume.** Use `backend/exam.py` for compatibility, target selection, inverse problems, structured givens and worked parts. `backend/beam.py` and `backend/materials.py` contain the engineering calculations. `backend/equilibrium.py` and `backend/worked.py` handle the internal hinge. `frontend/src/components/ExamFigures.tsx` draws beam and section figures. The main truss SVG remains shared across versions. `frontend/src/main.tsx` provides exam selection and optional solutions. README.md contains the replay gallery and startup commands. Run `python -m pytest -q` and `python -m backend.audit_exam` in the project environment, then `npm run build` and `node tests/browser.mjs` from frontend.

**Highest-value remaining work.** Have instructors or students solve a blinded sample from the gallery and compare their actual strategies and completion times with the assigned difficulty. Examine mobile legibility in Safari and Firefox, especially tall towers. Current beam items use one simply supported span with full-span UDL and/or a single point load. Materials items use linear axial elasticity and a specified tensile limit. Any future change that alters seeded v3 exercises should receive a new generator version.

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
