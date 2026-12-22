# Truss Evaluator engineering and QA audit

## Frame practice, generator f1

The integration baseline passed 328 backend tests, the frontend build and the full Edge truss suite. The final backend suite passed **339 tests** with the existing Starlette test-client deprecation warning. The production build passed. Frame question and solution endpoints are separate, and only the solution response exposes solved values. The existing Trusses workspace already included answer checking at baseline. Frames has no answer field, grading route or submission control.

**Analytical checks.** Independent hand fixtures cover an overhanging bracket with a compression strut, a suspended beam between offset arms, pin/roller/rocker bearings, fixed-end reaction moments, a vertical UDL against a wall rocker, and combined point, uniform and couple loading. For example, a 12 kN resultant at 2 m from the release and an 8 kN·m clockwise couple require an 8 kN upward end bearing at 4 m. On the fixed member the hinge then acts downward at 4 kN, requiring a 16 kN·m counterclockwise support moment. Fixtures also exercise reverse link force, loss of contact, a square singular system, excess restraints, incompatible loading and excessive conditioning.

**Independent corpus.** Run `python -m backend.frames.verify`. For each released connection the verifier cuts the frame there and takes moments of one side about the hinge. It combines those equations with three global balances to find external reactions. Force equilibrium of each cut side then gives the internal hinge force. UDLs enter the reference calculation as two half-loads at the segment ends. The production solver instead assembles three balance rows per body with explicit hinge unknowns and a midpoint resultant. The audit checks individual-body and whole-frame balance, equal-and-opposite interactions, all reaction components, hinge components and the signed directions, magnitudes or classifications in the requested answer text.

| Deterministic stratum | Accepted |
|---|---:|
| Easy bracket / hinged cantilever | 102 / 102 |
| Medium portal / bracket / hinged cantilever | 68 / 68 / 68 |
| Hard suspended span / articulated girder | 102 / 102 |

Seeds 0–203 at each difficulty produced **612 accepted problems from 614 candidates**. Both rejected candidates required tensile bearing contact. There were zero exhausted requests, numerical failures or reference disagreements above 1e−8. The maximum absolute discrepancy was 8.98e−14 in the corresponding force or moment unit (rounded up). In a local run, generation and solution of the reference exercise by the production generator took **0.157 ms mean, 0.149 ms median and 0.212 ms p95**. These timings exclude independent verification, lesson rendering and network latency.

**Browser evidence.** Headless Edge on Windows rendered seven frame replays at 390 × 860 and 1280 × 860 CSS pixels. Tests cover all five families, fixed and rocker bearings, a vertical wall roller, solution reveal/hide, all isolated bodies and the whole frame, enlargement, replay, level selection, navigation, invalid IDs and recovery from a failed solution request. The suite checks all visible SVG labels for bounds and pairwise text intersections. Screenshot inspection included a mobile three-body girder and its free body, a wall bearing, a portal elbow and crown hinge, a wall bracket, and a suspended span with vertical and horizontal loaded segments. This exposed mobile annotation conflicts, prompting reserved dimension space, revised label placement and station leaders.

The full browser command exited successfully, including the ten truss lesson figures, interactive workspace checks, 88 historical truss family/viewport cases and 20 exam viewport cases.

The samples cover one browser engine, with phone dimensions emulated on a desktop. Physical phones, other engines, exhaustive random diagram layout and student-calibrated difficulty remain unverified. Captures are available in the ignored `frontend/.artifacts/` directory.

## Interactive practice workspace — 15 December 2026

The resumed workspace baseline passed 264 backend tests, a production build and the full Edge harness. The final backend run passed **268 tests with zero failures** and one existing Starlette test-client deprecation warning. A repeat of the independent exam audit accepted **2,160 of 2,511 candidates**, covering 18 objectives, 13 configurations, eight section shapes and 380 mechanical fingerprints. The maximum independent force difference was **6.992e−12 kN**. Generation mean/median/p95 on this machine was **1.75/1.41/3.80 ms**. These measurements exclude HTTP and rendering.

**Confirmed corrections.** Previously, viewing a hint or solution after finishing could retroactively remove an independent completion, editing an answer could erase statistical evidence of an earlier correct check, and the worked summary omitted some requested beam and material quantities. Practice storage now preserves completion-time assistance and component history. The solution summary uses the same authoritative field values as the grader. Exact manufactured dimensions and grader-response validation have regression tests. A touch-enabled browser test also exposed interruptions when starting a second SVG stroke near selectable text. The renderer now owns those pointer gestures.

**Browser and build evidence.** The final production build and Edge regression command exited zero. Edge passed the interactive practice workflows, **88 historical family/viewport cases** and **20 v3 exam viewport cases**. The suite captured light/dark workspace screenshots at 390×844, 768×1024, 940×800, 1280×720, 1440×900 and 1920×1080. The fitting/label regression also exercised 360 px width. Direct checks cover question generation, filtering and sharing, individual and whole grading, hints, worked solutions, timed expiry, scratchpad and bookmark recovery, touch pan, mouse drawing, keyboard selection, fullscreen, print visibility and storage failures. Manual inspection included the desktop and phone workspaces, a crossing, a retained cantilever section, and dark mobile beam and cross-section figures. See the ignored `frontend/.artifacts/` directory. The ten-mount hard diagram benchmark averaged 20.12 ms on the resumed baseline and 19.27 ms in the final run. This small sample includes browser and host variability.

**Evidence limits.** The tested browser was Microsoft Edge on Windows with mobile viewport and touch emulation. Real iOS Safari, Firefox and assistive-technology usability remain unverified. Print checks exercised print-media visibility without a physical printer. Numerical answers and classifications are automatically graded; students compare their reasoning and freehand diagrams with the worked solution. Older saved attempts with unknown assistance timing cannot be classified retrospectively as independently solved.

## V3 exam-oriented verification

The baseline at the start of this change passed 231 backend tests, the frontend production build and 88 historical browser cases. The original force solver, independent constrained stiffness solver, geometry validators, exterior load-ray checks, section cuts, equation models and SVG truss renderer were retained. Earlier family-first generators are kept for reproducible links. The new generator selects a learning objective and compatible profile first. It uses small structures, chooses targets from verified solution paths and rejects questions that fail their specific objective.

The deterministic exam audit used 90 seeds for each of eight categories at three difficulties. **2,160 exercises passed from 2,511 candidate attempts**. There were 351 rejections (14.0%), zero exhausted requests and zero independent force disagreements outside the existing absolute/relative 1e-8 tolerances. The maximum difference was 6.992e-12 kN. Rejections comprised 92 unsuitable inverse sensitivities, 90 insufficient local deductions, 56 unsuitable bearing orientations, 43 missing meaningful force targets, 35 unloaded crossing targets, 21 designs without a distinct governing tensile member, 13 unsuitable section cuts and one elastic example outside its material range.

| Objective group | Observed exercises |
|---|---|
| Support equilibrium | Conventional 93, wall 97, inclined 91, internal hinge 56 |
| Joint analysis | Dependent joint calculations 101, equal loads 90, crossing bars 134 |
| Sections | Single cut 196, two cuts 102 |
| Zero-force identification | Local rules 154, successive elimination 150 |
| Elasticity and sizing | Elastic response 153, single tensile design 102, shared section 50 |
| Load transfer | Beam transfer 197, beam plus sizing 102 |
| Inverse equilibrium | Specified reaction 193, specified member force 99 |

All 18 objectives, 13 configurations and eight section shapes appeared. The corpus included 383 cantilevers, 384 Pratt trusses, 288 Warren bridges, 184 bowstrings, 159 towers, 154 Howe bridges, 143 gables, 134 crossing structures, 112 diamond trusses, 77 polygonal roofs, 56 portals, 47 overhangs and 39 inverted trusses. There were **380 engineering fingerprints and 320 normalized geometries**. A fingerprint identifies a combination of objective, configuration, bearing orientation/elevation, loading mechanism and section shape or analysis strategy. These counts describe the stratified corpus. They are not a measure of student-perceived novelty or exam difficulty.

The audit checked forces against stiffness analysis, substituted independent forces into displayed structural equations, verified clear external load approaches and checked transferred beam loads with force and moment balance. Material checks independently calculated the net section area, axial stiffness, stress, strain, design capacity and capacity of the previous discrete size. Hand-calculated tests cover all eight section shapes, an exact manufacturing boundary, axial contraction, three beam load cases, inverse calibration and both a determinate and a singular two-pin example.

The final backend run passed **254 tests**, with one upstream Starlette test-client deprecation warning. Across the corpus, generation mean/median/p95 times were 0.89/0.79/1.78 ms. In a separate 240-request medium joint-practice benchmark, v2 Warren problems averaged 0.79 ms and v3 objective-selected problems averaged 0.88 ms. These timings exclude HTTP, rendering and optional browser redraws. The benchmark compares two different workloads and does not establish a general speedup or slowdown.

The browser harness covers 88 historical and 20 v3 family/item/viewport cases. The exam cases include 360 px and 1280 px wide layouts, inverse givens, a two-pin portal, crossing bars, a beam, material sections and solution reveal. Manual screenshot inspection identified crowded half-metre station dimensions on the tapered tower. The renderer now groups equal narrow station intervals and places colliding dimension text on additional rows. Browser captures are stored under the ignored `frontend/.artifacts` directory.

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
