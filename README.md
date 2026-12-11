# Truss Evaluator

A CIV100 learning tool for randomized planar truss problems, based on a Python equilibrium engine and a React/TypeScript interface.

## Run locally

In one terminal, create a virtual environment, install the API dependencies, and start the API. On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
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

## Current problem families

The generator creates seeded Warren, Pratt, and Howe trusses. Difficulty changes panel count, joint count, applied load count, and load magnitude. Panel lengths and heights vary, loads can be oblique or horizontal, and the pin can be at either end of the lower chord. Zero-force practice uses an additional triangular end panel with an aligned applied load, giving a member whose zero force follows directly from joint equilibrium.

The solver assembles all joint equilibrium equations with tension-positive member forces and support reactions as unknowns. It checks determinacy, full matrix rank, conditioning, finite inputs, residual force at every joint, and global force and moment equilibrium. The method of sections searches for a stable cut through three members and verifies the section result against the full truss solution. Solutions include reaction equations, joint or section equations, free-body views, and tension/compression/zero labels.

The problem endpoint does not send the solution. The UI requests it only when the student reveals the answer. Truss diagrams and section free-body diagrams use responsive SVG. Set `VITE_API_URL` in `frontend/.env.local` and `TRUSS_ALLOWED_ORIGINS` for deployment-specific origins.
