# Truss Evaluator engineering and QA audit

## Architecture and checkpoints

The baseline passed 191 backend tests. Its equilibrium solve and residual reused one assembly, the API recomputed solved examples, the section finder enumerated every subset even after finding small valid cuts, and coupled joint steps omitted their equations. Distinct modules now own the immutable model, equilibrium matrix, validation/solve, worked derivations and generator. Existing solver imports continue to work. API handlers reuse the accepted solution within each request. The section search stops after examining all candidates of the smallest successful size. There is no persisted solution cache.

The UI had no answer-submission endpoint or answer input. Removed the decorative scratch area. The student can generate five practice categories, reuse a versioned problem link, inspect exact coordinates, enlarge the figure, and reveal task-specific work. Mixed practice combines reactions, zero-force reasoning and a real cut. Rounded substitutions use an approximation sign. The reaction, section and optional joint diagrams use the displayed model. A failed generation clears the previous exercise. Diagram and solution rendering failures have a recoverable display boundary.

## Mechanics and independent checks

Production solves joint equilibrium for axial forces and support reactions. Validation checks endpoints, rank, geometry, crossings, axis-aligned loading and one pin plus one vertical roller. The full-rank condition limit was tightened from 1e10 to 1e8 following a near-flat triangle regression. A relative joint or global residual limit of 1e-9 uses a scale appropriate to forces or moments. Member classification treats forces below the larger of 1e-12 kN and 1e-9 times the largest member force as zero.

The audit solves for free joint **displacements** with unit axial rigidity, accumulates bar stiffness matrices, recovers forces from elongations, and obtains reactions from restrained degrees of freedom. For a stable determinate truss these forces are independent of the chosen rigidity. It compares each signed value and classification and substitutes the independent results into the worked equations. Comparison uses 1e-8 absolute in the equation's units and 1e-8 relative. The absolute term covers cancellation near zero and the relative term scales with nonzero forces. Production retains tighter direct equilibrium checks. The independent formulation runs in tests and CI.

## Stress results

Seeds 0–209 per cell, 210 accepted problems in every cell. Every fourth seed requested a section and every third requested the zero-force extension. Counts below are additional candidates rejected by the difficulty filter.

| Family | Easy | Medium | Hard |
|---|---:|---:|---:|
| Warren | 0 | 25 | 55 |
| Pratt | 0 | 27 | 42 |
| Howe | 0 | 27 | 42 |
| Gable | 18 | 0 | 14 |
| Polygonal | 18 | 0 | 17 |
| Crossing | 13 | 0 | 11 |
| Diamond | 12 | 0 | 9 |
| K-braced | 15 | 0 | 19 |

5,404 attempts produced 5,040 accepted problems. All 364 rejections were score mismatches. There were zero topology or numerical failures, exhausted retry budgets, unexpected exceptions, or disagreements above tolerance. The largest force difference was 7.71e-13 kN. Hard Warren problems incurred the most retries. The score rewards mixed axes and eccentric moments, which some otherwise valid load patterns lack.

## Runtime and dependency checks

Same local Windows interpreter and NumPy, hard Pratt seed 42. Times are milliseconds per operation, minimum of three batches of 25. The baseline used the pre-audit Git revision. Generator timing includes validation and the joint solution.

| Operation | Baseline | Updated |
|---|---:|---:|
| Generate | 0.868 | 1.171 |
| Validate | 0.194 | 0.455 |
| Solve with joint steps | 0.598 | 1.038 |
| Solve with section steps | 2.122 | 0.732 |
| Request a section problem via TestClient | 8.492 | 3.345 |

Checking joint-on-bar geometry adds work. Section generation benefits from eliminating repeated solves and reducing subset enumeration. Timings are local microbenchmarks, not concurrency measurements. A hard K-braced diagram mount in Edge averaged 12.07 ms before layout changes and 9.32 ms after, over ten mounts.

The baseline npm audit flagged esbuild (moderate) and Vite (high) in the development toolchain. npm reported zero advisories after updating Vite and its React plugin. PyPI version metadata flagged installed pytest 8.4.2 (GHSA-6w46-j5rx-g56g, PYSEC-2026-1845). Installed pytest 9.2.0 returned no listed advisories. The remaining installed Python distributions returned no listed issues at review time. This checks published package metadata. Python deployment versions are range-constrained. Testing requirements are separate. Git ignores environments, secrets in local configuration, screenshots and build products. The API accepts read-only requests and limits generation retries to 40.

## Verification scope and outstanding work

209 backend tests passed, with one upstream Starlette/httpx test-client deprecation warning. TypeScript and the production build passed. The local Edge suite exercised eight families at 1280 and 390 pixels, checked that complete problem SVGs fit, compared arrow directions with the legend, and tested SVG text bounding boxes for intersection. It also exercised replay, generation, difficulty and type selection, solution reveal/hide, joint diagrams and invalid links. Screenshots were reviewed for representative crossing, diamond, pitched and mobile cases. A collinear load-arrow overlap found during inspection led to the dashed attachment leader.

The browser cases are deterministic examples. They do not prove absence of every collision for all seeds, especially section reaction arrows and close cut-force labels. Dense mobile diagrams need enlargement for comfortably reading the labels. Difficulty bands are heuristic and the suite does not measure student learning. Version 1 has a golden replay fixture, but no compatibility guarantees for links created before versioning.

## Phase 2 engineering and QA results

The v2 audit used seeds 0–239 for each combination of 14 families and three difficulties, rotating through all five tasks. A family was fixed before trying candidates. Every family delivered 720 problems, including 48 per task at each difficulty. Of 11,709 candidates, 10,080 were accepted. There were 1,629 rejections (13.9%), zero exhausted requests, zero unexpected exceptions, zero numerical failures and zero disagreements outside tolerance.

| Family | Distinct normalized geometries in 720 problems | No local zero rule | No qualifying cut | Rejected / attempted |
|---|---:|---:|---:|---:|
| Warren | 60 | 315 | 0 | 30.4% |
| Pratt | 83 | 44 | 42 | 10.7% |
| Howe | 81 | 15 | 41 | 7.2% |
| Gable | 63 | 110 | 37 | 17.0% |
| Polygonal | 434 | 237 | 30 | 27.1% |
| Crossing | 96 | 16 | 34 | 6.5% |
| Diamond | 98 | 33 | 32 | 8.3% |
| K-braced | 224 | 16 | 47 | 8.0% |
| Cantilever | 588 | 161 | 0 | 18.3% |
| Overhang | 589 | 20 | 41 | 7.8% |
| Inverted | 644 | 49 | 16 | 8.3% |
| Bowstring | 590 | 52 | 9 | 7.8% |
| Hybrid | 717 | 60 | 26 | 10.7% |
| Irregular | 719 | 130 | 16 | 16.9% |

Warren and polygonal candidates most often lacked a local zero-force deduction for mixed or zero-force practice. The sampler retries within the chosen family. A cut rejection includes the case where a first cut works but a second cut cannot determine an additional nonzero force.

**Mechanics.** The production system solves signed joint equilibrium. The reference system assembles unit-EA bar stiffness, constrains translations using Lagrange multipliers and recovers forces from displacement. Every reaction, axial force, classification and displayed equilibrium equation was checked with absolute and relative tolerances of 1e-8. The largest force difference was 1.145e-10 kN. Maximum residuals were 1.706e-13 kN at a joint, 2.843e-13 kN in global force and 4.832e-13 kN m in global moment. The largest equilibrium matrix condition number was 144.46 (rounded up), well inside the rejection limit of 1e8. Hand-derived cases include inclined rollers and rockers, wall bearings, loss of contact, axial chord loading and sequential zero-member elimination.

**Support and question coverage.** The 10,080 contact surfaces comprised 3,357 at floor level, 720 overhead, 2,411 on walls and 3,592 inclined at signed 30, 45 or 60 degrees. There were 2,879 exercises with unequal support elevations, 1,062 with vertically aligned supports, 699 with double overhangs, 2,419 with multiple local zero-force steps and 1,344 with two distinct cuts. Each hard second cut determines at least one additional nonzero axial force.

**Ordinary generation.** In a separate fixed stream of 1,000 medium joint problems, each of the 14 families appeared between 53 and 82 times after filtering. The geometry filter reduced repeats within the preceding 12 requests from 29 to zero, using 1,029 draws. This measurement concerns shape and connectivity after normalization. It does not measure how often students perceive two tasks as similar.

**Performance.** Across the stratified suite, mean/median/p95 generation times including validation and worked solutions were 1.13/1.01/2.10 ms. For 240 matched joint-method requests on the original eight families the corresponding v1 times were 0.79/0.75/1.37 ms and v2 times were 0.93/0.88/1.48 ms. The v2 mean cost of standalone validation was 0.24 ms, solving an assembled linear system 0.012 ms and generating the joint derivation 0.36 ms. See `python -m backend.audit_v2` for the sampling protocol. These local measurements exclude network latency. The final ten-mount hard K-braced browser benchmark averaged 8.99 ms, compared with the earlier documented 9.32 ms.

**Replay and browser checks.** The backend baseline was 209 tests. The updated suite passed 231, with one upstream Starlette test-client deprecation warning. Four golden digests from the pre-v2 Git revision cover geometry, supports, loads, selected cuts and forces rounded to seven decimals. They supplement the existing v1 diamond fixture. The browser suite exercises all 14 v2 and eight v1 families at 360, 768, 1280 and 1920 CSS pixels. It checks text bounds and intersections, SVG fit, legend direction, and v2 arrow shafts against drawn bars and their named joints. It also captures two retained section diagrams for each new family. Manual screenshot review included a wall cantilever cut, inverted mobile problem, hybrid cut, inclined bowstring, irregular truss, overhang and polygonal roof. It identified a dimension text overlap, bearing interference, excessive section enlargement, an incorrect degree glyph and coincident reaction/cut arrows. The relevant rendering changes are in `TrussDiagram.tsx` and `geometryDimensions.ts`.

**Limits.** Support planes are tangent to the entire structure. The generator deliberately excludes loads on supports and some admissible loads with offsetting uplift moments. Harder zero-force problems use local rules at unloaded, unsupported joints. Local deductions and zeros found only through full equilibrium are reported separately in the derivation and classification. Hybrid generation currently combines K panels and alternating diagonal panels. A diamond template is available separately. Geometry signatures are approximate shape signatures, not a graph-isomorphism or pedagogy classifier. An intermediate elevation can be omitted when every joint at that level is recoverable by straight-chord interpolation between retained levels. Explicit roof pitch angles are not generated. Narrow fitted views may need enlargement to read the joint letters. Screenshot checks cover deterministic samples and do not certify every random label placement. A hand-derived three-bay wall cantilever checks two cuts against all thirteen expected member forces.
