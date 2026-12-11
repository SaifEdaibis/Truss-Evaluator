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
