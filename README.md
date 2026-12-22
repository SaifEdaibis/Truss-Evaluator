# Truss Evaluator

CIV100 practice in planar truss and rigid-frame equilibrium, with reproducible exam questions, engineering drawings and optional worked solutions. The application uses a Python API and a React/TypeScript interface.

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

## Frame practice

Open **Frames**, choose Easy, Medium or Hard, and select **Generate Problem**. Each question specifies the support reaction and connection force or link force to find. The figure identifies the rigid members and loaded segments. Its hollow circles mark internal hinges. Use **Enlarge diagram** for detail and **Show Solution** for the free bodies, signed equilibrium equations and requested results. The linked identifier reopens the same question.

| Difficulty | Frame configurations and loads |
|---|---|
| Easy | Overhanging wall bracket with an unloaded diagonal link, or a cantilever hinged to an end span carrying a point force |
| Medium | Two-pin portal with a crown hinge, uniformly loaded bracket, or hinged cantilever with a floor or wall bearing and a couple |
| Hard | A suspended span between two bent arms, or a three-member girder with an overhang, two hinges and successive load transfers |

Examples are `?problem=f1.0.easy`, `?problem=f1.0.medium`, `?problem=f1.0.hard` and `?problem=f1.1.hard`. The version, unsigned 32-bit seed and difficulty determine the entire exercise. Fresh selection checks the previous family and recent fingerprints of supports, loading and targets, with up to four redraws. Replay bypasses that filter. The truss versions and their URLs use their existing generators.

**Engineering conventions.** Dimensions are metres, point forces are kN, distributed intensities are kN/m and couples are kN·m. Right, up and counterclockwise are positive. A hinge transfers two opposing force components between named bodies and permits relative rotation. A fixed support also supplies a moment. Rollers and rockers supply one compressive, surface-normal force. A uniform transverse load acts on its assigned member, with equivalent force equal to intensity times loaded length at the segment midpoint.

`backend/frames/model.py` defines geometry, constraints and actions. `solver.py` assembles three equations per rigid body using local moment origins, scales moments by the frame extent, checks matrix rank and rejects condition numbers above 1e8. The scaled residual limit is 1e−9 times the larger of 1 kN and the maximum scaled applied load. Contact reactions below −1e−9 kN are rejected. `worked.py` independently eliminates unknowns from recognizable whole-frame and member balances and checks its values against the numerical solution. The model covers determinate, frictionless planar frames with concentrated loads, applied couples and transverse UDLs on straight horizontal or vertical segments.

The read-only frame API exposes `GET /api/f1/frames?difficulty=hard&seed=0` and `GET /api/f1/frames/0/solution?difficulty=hard`. Omit the seed for fresh practice. Run `python -m backend.frames.verify` for the stratified frame audit and `python -m pytest backend/test_frames.py` for fixtures, replay and API validation.

## Truss practice and replay

The default **Mixed exam practice** mode selects a learning objective and then a small compatible structure. Choose a difficulty and generate an exercise, or focus on support reactions, joints, sections, zero-force reasoning, beam transfer, materials or inverse equilibrium. Reveal the worked solution after studying the givens. Fresh exam links have the form `?problem=v3.9.hard.mixed`. Replay uses the version, seed, difficulty and category. The fresh-problem selector keeps a short browser-session history of objectives and mechanical fingerprints.

### Working through a question

- **Answer checking.** Enter a member magnitude and its classification separately. Use a signed number for each support reaction, stress, strain or change in length. The axis suffixes x and y mean rightward and upward. A bearing's n direction is 90° counterclockwise from its stated surface angle. Enter zero-force members as joint pairs, such as `AB, CD`. Either endpoint order is accepted. Each field shows its unit. Checking one answer or all answers returns a correctness flag for each submitted field. The final answer table and grader use the same server-side values.
- **Precision.** Use at least three significant figures for numerical work. The grader accepts 1% relative error and a small absolute tolerance near zero (1e−6 in the displayed units, or 1e−10 for strain). The requested manufactured size must equal the selected catalogue dimension. Students can compare their explanations and free bodies with the worked steps.
- **Drawing.** Select a joint or member, or focus the drawing and use arrow keys to move the selection. Pan mode supports dragging and wheel zoom. Fit restores the whole drawing. FBD tools add labelled force arrows, reaction arrows, section lines and text. In isolate mode, press Enter on a selected joint to retain or remove it. Assumptions remain separate from the analysis.
- **Practice and timing.** Hints reveal one stage at a time. Start timed practice to open a fresh attempt with a deadline. Hints and solutions become available when time expires or the attempt ends. Refreshing or switching questions preserves the deadline. History offers Resume and Retry. Share link reproduces the question and its selected focus. Notes, results and bookmarks stay on the device.
- **Storage and statistics.** The browser retains the most recent 100 attempts and older bookmarked attempts for that site origin. The statistics panel reports first-check and eventually-correct rates across distinct checked answer components. Independent completion requires all answers correct before any hint or solution reveal. Opening a solution after completion preserves that record. Older attempts with ambiguous assistance history are excluded from the independent count. Completion times measure elapsed wall time, including time away. Clear local practice data in Practice history to start again. If browser storage is unavailable the current tab can still be used.
- **Shortcuts.** Alt+N generates a question, Alt+Enter checks all answers, Alt+R fits the drawing and Alt+F toggles fullscreen. Alt+Z and Alt+Y undo and redo marks. Global shortcuts are inactive in text fields and selects.

### Exam gallery

Append one of these query strings to the local Vite address.

| Problem | What to practice |
|---|---|
| `?problem=v3.1.easy.materials` | Axial deformation of a conventional Warren bridge member |
| `?problem=v3.1.easy.joints` | Force propagation through diamond bracing |
| `?problem=v3.0.hard.materials` | Minimum available wall thickness for two tension members |
| `?problem=v3.3.easy.mixed` | Repeated equal loads on a tapered tower |
| `?problem=v3.6.easy.mixed` | Wall-mounted support reactions |
| `?problem=v3.7.medium.mixed` | Force transmission through independent crossing bars |
| `?problem=v3.17.medium.mixed` | Sequential local zero-force deductions |
| `?problem=v3.0.hard.mixed` | A common tensile section and service-load deformation |
| `?problem=v3.3.hard.mixed` | Two strategic section cuts |
| `?problem=v3.6.hard.mixed` | Two pin supports with an internal hinge on a portal crane |
| `?problem=v3.9.hard.mixed` | Beam reactions, load transfer and tensile sizing |
| `?problem=v3.17.hard.mixed` | Inverse equilibrium from a specified axial force |

The v3 API exposes `GET /api/v3/exam` and `GET /api/v3/exam/{seed}/solution` with matching `difficulty` and `category` parameters. Supplying a seed to the question endpoint requests an exact replay. Beam reactions and inverse load magnitudes are derived during solution. The question drawing carries only the direction of an unknown point load.

### Historical practice

The following family-based workflow and versioned links remain available for earlier exercises.

Choose reactions, joints, sections, zero-force identification or mixed practice. Open **Show worked solution** for the equations and the corresponding free bodies. Hard sections and hard mixed practice request forces from two distinct cuts.

Copy the problem link to replay a question, for example `?problem=v2.42.hard.cantilever.mixed`. Each ID encodes the generator version, 32-bit seed, difficulty, family and task. The browser generates v2 problems and requests the same version for the solution. The API defaults to v2 for fresh unseeded requests. Existing seeded clients using an original family without a version default to v1. Pass the explicit ID version on both endpoints when building a client. Historical v1 retains its geometry, supports, loads, target selection and original interior-load presentation. Unversioned seeds have no cross-release guarantee. Results can differ in the last decimal places across numerical libraries.

## Truss engineering model

Coordinates are metres, forces are kN and moments are kN m. Positive x points right, positive y points up, positive moment is counterclockwise and positive axial force is tension. All bars are straight and pin-jointed. The model describes ideal planar statics.

| Generator | Geometry families |
|---|---|
| v1 and v2 | Warren, Pratt, Howe, gable, polygonal roof, unconnected crossing, diamond, K-braced |
| v2 | Tapered wall cantilever, overhang, inverted, polygonal bowstring, hybrid K/diagonal, irregular triangulated |

A pin restrains x and y translation and permits rotation. A v2 roller or rocker permits tangential movement and supplies one compressive reaction normal to its supporting surface. The surface angle is measured counterclockwise from +x. Its inward unit normal is `(-sin(a), cos(a))`. This convention distinguishes opposite walls and the underside of a ceiling. A negative contact reaction outside numerical tolerance invalidates the candidate. V1 retains its bilateral vertical reaction assumption.

New external loads act along clear horizontal or vertical rays at unsupported joints. Candidate rays are checked against incident and unrelated bars, nearby supports and other selected arrows. Each arrow approaches its own joint. The legend gives the magnitude and direction. Section forces follow the axes of the exposed members. Dimensions chain successive x stations and independent y elevations. Intermediate heights on uninterrupted straight chords follow by interpolation between the dimensioned ends. The coordinate table gives exact offsets for identifying the stations of interior joints. The angle note describes each supporting surface.

## Generation and difficulty

**Exam practice (v3).** An item specification names its objective, eligible configurations and reasoning demand. The generator selects the objective before drawing dimensions or loads. Demand 1 covers direct equilibrium and local rules. Demand 2 introduces a transfer, a cut, a repeated load or a single elasticity calculation. Demand 3 includes inclined reactions, sequential elimination, crossings and single-section design. Demand 4 covers hinge equilibrium, two cuts, shared sizing, member-force inversion and combined beam design. Easy, medium and hard center on demands 1, 2 and 4. Adjacent bands overlap. Focused practice uses the closest compatible objectives. The resulting difficulty is an engineering teaching heuristic.

The portal has two pins and two triangulated halves meeting at an internal hinge. Three global equilibrium equations and a moment balance on one half determine its four reactions. The full joint matrix still has to pass rank, conditioning and balance checks. A separate simply supported beam can carry a full-span UDL, one point load or both. Only its equal-and-opposite bearing forces enter the truss model.

Axial calculations convert kN and metres to N and mm, with elastic modulus and stress in MPa. Cross-sections include solid rectangles, squares and circles, hollow circular, square and rectangular sections, built-up rectangular boxes and I-sections. Shared sizing checks tensile members against the supplied limit and load factor. Manufactured dimensions start at one positive increment. Elastic deformations use service loads, including a separately specified service case where applicable. Compression buckling, beam bending design, connection strength and code-based design checks are outside the model.

Exercise identity records the seed and practice parameters. A separate geometry signature ignores uniform scaling, translation, reflection and joint naming. Recent-item selection uses the learning objective, structural family, support arrangement, loading mechanism and section or analysis strategy. This gives priority to a change in reasoning while permitting numerical practice.

**Historical practice (v2).**

`backend/advanced.py` builds v2 geometry, selects compatible tangent supports, chooses seated exterior loads, solves the structure and validates the requested solution path. All fourteen families participate in random selection. The six newer families use successive triangular extensions, variable panel dimensions and horizontal reflection. Hybrid panels can have a subdivided vertical post. Each request permits 60 candidate attempts. Geometry signatures normalize translation, scale, horizontal reflection and joint names. Fresh browser requests can skip any of the last twelve shapes with up to three redraws. Explicit replay bypasses that filter.

Easy, medium and hard draw from progressively wider panel and load budgets. The reasoning score includes applied loads, diversity of diagonal slopes, vertically offset or inclined supports, eccentric horizontal forces, up to two local zero-rule deductions, section cuts and a coupled joint solve when required. Hard accepts scores of at least 3, easy accepts up to 8, and medium uses its geometry and load budget. Mixed and zero-force tasks require an actual local deduction. Hard section tasks require a second cut yielding an additional nonzero target. These difficulty bands are heuristics pending student calibration.

## Verification

Run `python -m backend.audit_exam` to reproduce the stratified exam corpus, independent structural and materials checks, objective frequencies and timing comparison. The browser command below covers the default exam workflow and historical links.

Run `python -m backend.audit_v2` with the project environment for 10,080 deterministic examples, independent stiffness comparisons, worked-equation substitution, duplicate measurements and timings. Run `python -m backend.audit` for the v1 audit. The structural solver rejects invalid connectivity, unintended intersections, inconsistent supports, a rank-deficient equilibrium matrix or a condition number above 1e8. It checks each joint and global force and moment equilibrium with scale-relative tolerances. The independent verifier uses 1e-8 absolute and relative numerical tolerances.

From `frontend`, run `npm run build` and `node tests/browser.mjs` for the production build and local browser regression suite. Use Node 22.12 or newer. The browser suite starts temporary local API and web servers and uses installed Microsoft Edge by default. For Chromium, run `npx playwright-core install chromium` and set `TEST_BROWSER=chromium`. Set `TEST_PYTHON` to an absolute Python executable if the backend environment is outside the default repository virtual environment. Screenshots are written to the ignored `frontend/.artifacts` directory.

See [the engineering and QA report](AUDIT.md) for scope and measured results.
