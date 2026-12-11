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

Choose reactions, joints, sections, zero-force identification, or mixed practice. Mixed problems require reactions, a zero-force justification and a verified three-member cut. The browser address and the Problem link contain an identifier such as `v1.42.hard.diamond.mixed`. Copy that link to reopen the same problem. A new problem selects a 32-bit seed. Parameters, template choices, and load placement then use seeded randomness. Repeated identifiers deliberately refer to the same exercise. Worked solutions are fetched on request.

Version 1 is the first versioned generator. The identifier covers the version, seed, difficulty, family, and task. Changes to generation order, difficulty filtering or cut selection require a new version and retention of the v1 implementation for existing links. A fixed replay fixture detects changes to one v1 example. Historical unversioned seeds have no cross-release guarantee. Last-place numerical differences can occur between linear algebra libraries.

## Engineering model

Warren, Pratt, Howe, gable, polygonal, crossing, diamond and K-braced families use straight two-force members, frictionless joints, and one pin and one vertically constrained roller. Coordinates are metres, forces are kN and moments are kN m. Positive x is right, positive y is up, positive moment is counterclockwise, and positive axial force is tension. Applied loads are nonzero horizontal or vertical point loads. The support model permits signed reactions and assumes bilateral constraints. It does not model uplift, material failure, bending or buckling.

Geometry is available as panel lengths, chained heights and an expandable joint coordinate table. Gable faces use equal rises along each straight face. The diamond joint is at the panel center. Crossing bars have no joint at the gap. The fitted drawing can be enlarged for reading small labels. Dashed leaders associate offset load arrows with their joints. Use the joint coordinates for moment arms.

Difficulty uses a load-and-geometry score. Each applied load contributes one point. Mixed load axes, a horizontal force above the datum, and multi-level or crossing geometry each add one point. The accepted ranges are 1-5 for easy, 3-7 for medium and 5-9 for hard, together with level-specific panel and load ranges. The bands overlap so students can practice any supported family. These are engineering heuristics, pending calibration against student work.

## Verification

Run `python -m backend.audit` with the project environment to compare 5,040 deterministic examples against a displacement-method reference and substitute its answers into the worked equations. The engineering report documents the tolerance policy, rejection counts and timings.

From `frontend`, run `npm run build` and `node tests/browser.mjs` for the production build and local browser regression suite. Use Node 22.12 or newer. The browser suite starts temporary local API and web servers and uses installed Microsoft Edge by default. For Chromium, run `npx playwright-core install chromium` and set `TEST_BROWSER=chromium`. Set `TEST_PYTHON` to an absolute Python executable if the backend environment is outside the default repository virtual environment. Screenshots are written to the ignored `frontend/.artifacts` directory.

See [the engineering and QA report](AUDIT.md) for scope and measured results.
