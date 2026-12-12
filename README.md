# Truss Evaluator

A CIV100 learning tool for randomized planar truss problems, based on a Python equilibrium engine and a React/TypeScript interface.

## Run locally

In one terminal, create a virtual environment, install the API dependencies, and start the API. On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000
```

On macOS or Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python`.

In another terminal, install and start the web app:

```powershell
cd frontend
npm ci
npm run dev
```

Copy `frontend/.env.example` to `frontend/.env.local` to point the web app at a different API origin.
Set `TRUSS_ALLOWED_ORIGINS` to a comma-separated list of browser origins when hosting the API elsewhere; the default allows the local Vite development origin.

Open the Vite URL, normally `http://localhost:5173`.

Run the engineering tests from the repository root with the same virtual environment:

```powershell
.\.venv\Scripts\python -m pytest
```

On macOS or Linux: `.venv/bin/python -m pytest`.

## Practice and replay

Choose reactions, joints, sections, zero-force identification or mixed practice. Open **Show worked solution** for the equations and the corresponding free bodies. Hard sections and hard mixed practice request forces from two distinct cuts.

Copy the problem link to replay a question, for example `?problem=v2.42.hard.cantilever.mixed`. Each ID encodes the generator version, 32-bit seed, difficulty, family and task. The browser generates v2 problems and requests the same version for the solution. The API defaults to v2 for fresh unseeded requests. Existing seeded clients using an original family without a version default to v1. Pass the explicit ID version on both endpoints when building a client. Historical v1 retains its geometry, supports, loads, target selection and original interior-load presentation. Unversioned seeds have no cross-release guarantee. Results can differ in the last decimal places across numerical libraries.

## Engineering model

Coordinates are metres, forces are kN and moments are kN m. Positive x points right, positive y points up, positive moment is counterclockwise and positive axial force is tension. All bars are straight and pin-jointed. The model describes ideal planar statics.

| Generator | Geometry families |
|---|---|
| v1 and v2 | Warren, Pratt, Howe, gable, polygonal roof, unconnected crossing, diamond, K-braced |
| v2 | Tapered wall cantilever, overhang, inverted, polygonal bowstring, hybrid K/diagonal, irregular triangulated |

A pin restrains x and y translation and permits rotation. A v2 roller or rocker permits tangential movement and supplies one compressive reaction normal to its supporting surface. The surface angle is measured counterclockwise from +x. Its inward unit normal is `(-sin(a), cos(a))`. This convention distinguishes opposite walls and the underside of a ceiling. A negative contact reaction outside numerical tolerance invalidates the candidate. V1 retains its bilateral vertical reaction assumption.

New external loads act along clear horizontal or vertical rays at unsupported joints. Candidate rays are checked against incident and unrelated bars, nearby supports and other selected arrows. Each arrow approaches its own joint. The legend gives the magnitude and direction. Section forces follow the axes of the exposed members. Dimensions chain successive x stations and independent y elevations. Intermediate heights on uninterrupted straight chords follow by interpolation between the dimensioned ends. The coordinate table gives exact offsets for identifying the stations of interior joints. The angle note describes each supporting surface.

## Generation and difficulty

`backend/advanced.py` builds v2 geometry, selects compatible tangent supports, chooses seated exterior loads, solves the structure and validates the requested solution path. All fourteen families participate in random selection. The six newer families use successive triangular extensions, variable panel dimensions and horizontal reflection. Hybrid panels can have a subdivided vertical post. Each request permits 60 candidate attempts. Geometry signatures normalize translation, scale, horizontal reflection and joint names. Fresh browser requests can skip any of the last twelve shapes with up to three redraws. Explicit replay bypasses that filter.

Easy, medium and hard draw from progressively wider panel and load budgets. The reasoning score includes applied loads, diversity of diagonal slopes, vertically offset or inclined supports, eccentric horizontal forces, up to two local zero-rule deductions, section cuts and a coupled joint solve when required. Hard accepts scores of at least 3, easy accepts up to 8, and medium uses its geometry and load budget. Mixed and zero-force tasks require an actual local deduction. Hard section tasks require a second cut yielding an additional nonzero target. These difficulty bands are heuristics pending student calibration.

## Verification

Run `python -m backend.audit_v2` with the project environment for 10,080 deterministic examples, independent stiffness comparisons, worked-equation substitution, duplicate measurements and timings. Run `python -m backend.audit` for the v1 audit. The structural solver rejects invalid connectivity, unintended intersections, inconsistent supports, a rank-deficient equilibrium matrix or a condition number above 1e8. It checks each joint and global force and moment equilibrium with scale-relative tolerances. The independent verifier uses 1e-8 absolute and relative numerical tolerances.

From `frontend`, run `npm run build` and `node tests/browser.mjs` for the production build and local browser regression suite. Use Node 22.12 or newer. The browser suite starts temporary local API and web servers and uses installed Microsoft Edge by default. For Chromium, run `npx playwright-core install chromium` and set `TEST_BROWSER=chromium`. Set `TEST_PYTHON` to an absolute Python executable if the backend environment is outside the default repository virtual environment. Screenshots are written to the ignored `frontend/.artifacts` directory.

See [the engineering and QA report](AUDIT.md) for scope and measured results.
