# Truss Evaluator — Resume Notes

Updated: 2026-12-11 (geometry and diagram refinement)

## User goal

Significantly improve engineering problem complexity and redesign the website as a minimalist, white, textbook-style educational platform. Priorities are correct generated statically determinate trusses, accurate SVG/FBDs, clear method-of-joints and method-of-sections solutions, maintainability, and automated verification.

## Completed in this work session

### Engineering model and generator

- Added `backend/generator.py`, separating generation from the equilibrium solver.
- Added seeded Warren, Pratt, and Howe generators.
- Easy, medium, and hard vary panel-count ranges, joint counts, applied-load counts, and force magnitudes. Generated structures range from 5 to 15 joints, with unequal panel widths/heights, inclined members, oblique or horizontal loads, and pin/roller support assignment at either end.
- Added an optional triangular end panel for zero-force practice. Its load is aligned with one member, making the other added member zero by joint equilibrium.
- Generation validates and solves each candidate before accepting it, retries rejected candidates, and supports selecting the problem family, difficulty, problem type, and method.
- Hardened `backend/truss.py`: finite input checks, duplicate/invalid topology checks, coincident-joint and zero-length checks, non-jointed member crossing rejection, determinacy, relative rank checks, condition-number rejection, full-system solving, and joint/global equilibrium checks. Force and moment residuals use separate scales; global moment is checked about a support to reduce translation sensitivity.
- Added actual equilibrium equation data for reactions and method of joints.
- Added a method-of-sections search for a stable three-member cut. It solves the isolated side’s force and moment equations and checks the results against the full-truss solution.

### API and learning flow

- Added typed Pydantic response contracts in `backend/schemas.py`.
- The problem endpoint returns geometry and metadata but withholds the solution. The solution endpoint is called on reveal and disables caching.
- Added family, problem-type, method, and difficulty parameters; section problems expose the three target member IDs before revealing the solution.
- Made CORS origins configurable through `TRUSS_ALLOWED_ORIGINS`; frontend API origin uses `VITE_API_URL`.

### Frontend and visuals

- Replaced the dark gradient dashboard with a white, restrained textbook-inspired layout, dark-gray/black text, sans-serif interface typography, serif equation typography, subtle borders, and responsive controls.
- SVG diagrams scale and center around generated geometry, label joints and members, draw actual load-vector directions and magnitudes, show pin/roller symbols, and add dimension/extension lines with arrowheads.
- Added a reaction free-body view and a method-of-sections free-body view, both using the same SVG renderer. The problem diagram stays free of solution annotations until reveal.
- Added selectors for Warren/Pratt/Howe, reactions/joints/sections/zero-force, and difficulty. Changes generate a matching problem. Solutions have expandable numbered steps and answer summaries.
- Added frontend API client/types in `frontend/src/api.ts`.
- Extracted the SVG renderer into `frontend/src/components/TrussDiagram.tsx`, made SVG marker IDs unique per instance, and added a marked moment center to section free-body diagrams.
- Made random family selection reproducible across problem generation and solution reveal, including when generator retries occur. Added an API regression test for this case.

### Setup and tests added

- Added `.gitignore`, updated README setup and problem-family documentation, added `httpx` for FastAPI TestClient, and added `.github/workflows/ci.yml` to run backend tests and frontend production builds.
- Replaced the old triangular-only tests with tests for all families/difficulties, equilibrium, a hand-calculated triangle reference case, zero-force generation, section cuts, worked equations, reproducibility, unequal panels/oblique loads/support orientation variation, invalid inputs, duplicate supports, mechanisms, and zero-length geometry.
- Added API tests for withholding solutions, deterministic reveal, section answers, zero-force questions, and invalid query values.

### Remaining engineering review item

- Method-of-joints solution steps now solve each eligible joint from its displayed equations, only advancing when the local coefficient matrix has sufficient rank and the result agrees with the independent full-system solution. Coupled leftovers are explicitly labeled and separated from the sequential steps.
- Added regression tests that evaluate each joint step from that step's own values, reject invalid crossing-member geometry, and confirm exact chord/post alignment for every family and difficulty. All are included in the passing backend suite.
- Removed the ruled-paper gradient and remaining light-gray equation/hint fills to honor the white-background visual direction.

### Geometry and diagram refinement

- Replaced per-joint coordinate jitter with clean textbook geometry: lower chords are exactly level; Pratt/Howe upper chords are level with exactly vertical posts; Warren upper joints are centered over level lower panels and share a common height. Panel lengths use 0.5 m increments and truss heights vary in clean 0.5 m increments across generated problems.
- Changed the zero-force extension into a level overhang panel. The load remains collinear with the horizontal extension member and the other member is zero-force. The extension panel is included in the horizontal dimension chain.
- Rebuilt the SVG renderer around a uniform coordinate scale and larger reserved margins. It now labels each lower panel length and the truss rise, uses larger textbook line weights/joint markers/support symbols/arrows, splits applied-load magnitude and angle into two lines, and states the +x counterclockwise angle convention and geometry construction rules in the prompt.
- Browser preview was checked for a Howe truss and a Pratt zero-force example at a compact viewport. The rightmost load arrow was initially too close to the viewBox edge; plot margins were increased and the production build was rerun. A full section-FBD browser review remains outstanding.

## Verification status

- Frontend: latest `npm run build` passed after the SVG and coordinate-margin changes. TypeScript compilation and Vite production bundling succeeded (32 modules transformed).
- Latest frontend build output: `dist/assets/index-D71FsWPx.css` and `dist/assets/index-CLxtWImO.js` (157.30 kB before gzip). The sandboxed build attempt still fails on esbuild directory access; the approved elevated build succeeds.
- Backend: ` .\\.venv\\Scripts\\python.exe -m pytest -q` passed after the geometry generator and regression-test changes: **52 passed**.
- The test run emitted one Starlette deprecation warning from the installed httpx/TestClient integration (`httpx2` recommended by Starlette). It did not affect the tests.
- Direct sandboxed execution still reports access denied for the venv base interpreter; elevated execution works. `py_compile` also passed earlier.
- `git diff --check` passed; only a line-ending warning for README appeared.
- The local API returned generated problem data in the browser preview. Full API endpoint coverage remains in the backend TestClient suite; no separate live API smoke matrix was run.

## Exact next steps

1. **Verify the final generator in the API.** Check all families and zero-force geometry over multiple seeds; confirm hidden solutions and section target consistency.
2. **Inspect remaining diagrams in a browser.** Review Warren and section/reaction free-body diagrams at desktop and mobile widths; check label, arrow, and dimension clearances at the actual viewport sizes.
3. **Run final regressions.** Rerun the 52-test backend suite and frontend build after any follow-up fixes. Consider numeric answer entry/feedback as a separate usability milestone.

## Files changed/added

- `backend/truss.py`
- `backend/generator.py`
- `backend/main.py`
- `backend/schemas.py`
- `backend/test_truss.py`
- `backend/test_api.py`
- `backend/requirements.txt`
- `frontend/src/main.tsx`
- `frontend/src/components/TrussDiagram.tsx`
- `frontend/src/api.ts`
- `frontend/src/style.css`
- `frontend/.env.example`
- `.github/workflows/ci.yml`
- `.gitignore`
- `README.md`

The changes are uncommitted. The renderer extraction is complete; backend tests and live API/browser verification remain unfinished.

## Advanced geometry work (2026-12-11)

- Added controlled `gable` and `polygonal` roof families. Their upper chord joint coordinates follow explicit peaked/eave profiles while the lower chord remains horizontal; dimensions remain tied to solver coordinates.
- Added a `crossing` family with a pair of bars that geometrically intersect without a joint. `Truss.non_joint_crossings` records declared intersections; validation only allows a declared pair when it truly crosses, and still rejects undeclared intersections.
- Preserved crossing metadata through the API and frontend types. The SVG draws a small break in one crossing bar and labels the convention. Pitched-family diagrams annotate each upper joint elevation.
- Added family choices and geometry descriptions in the UI, roof-profile and crossing solver tests, and an API serialization test.
- Validation: backend suite **89 passed**, with one upstream Starlette/httpx deprecation warning; frontend `npm run build` passed (32 modules).

### Remaining follow-up

1. Inspect pitched and crossing SVGs in browser at desktop/mobile sizes; specifically check elevation text, force-label clearance, and dimension placement.
2. Consider broader support arrangements after defining and validating their reaction constraints.
3. Review the current method-of-sections selection on new topologies and add a focused test showing that the chosen cut isolates a useful portion with three unknowns.
4. Re-run backend and frontend checks after any diagram adjustments. Starlette's TestClient deprecation warning remains dependency housekeeping, not a test failure.

## Multi-level geometry and diagram inspection (2026-12-11)

- Added a diamond-refined panel: a new central joint connects to all four panel corners, replacing the panel's original diagonal and one post. This produces four triangular subpanels while increasing the joint/member count by the required determinate increment.
- Added a K-braced family: one or two separated panels receive an intermediate vertical joint and paired diagonals. The panel's original diagonal is replaced, preserving the determinacy count.
- Added both families to API response types and the UI selector. Hard cases cap panel count so intermediate joints and the optional zero-force extension stay within 15 joints.
- Improved member-ID placement by testing both sides of each bar and choosing the position with the most clearance from joints, other member labels, loads, and neighboring bars.
- Inspected an actual live K-braced browser rendering. The geometry, dimensions, supports, and arrows were legible, but several member IDs crowded intermediate joints; this led to the label-placement update. The browser-control host closed before a post-update screenshot could be captured, so the final visual adjustment still needs browser verification.
- Added a 12-seed reliability sweep for every family. Validation after these changes: complete backend suite **125 passed** with one Starlette/httpx deprecation warning. The frontend production build passed (32 modules; output JS 159.84 kB before gzip).
