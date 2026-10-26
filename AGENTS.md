# PEALD SiN Trench 3D Modeling - Workspace-Level Agent Configuration

## Project Identity
- **Workspace**: C:\Users\probs\PEALD-SiN-trench-3D-MD-workflow
- **Focus**: P41 = SiH₂I₂ (diiodosilane, DIS) diffusion & adsorption in AR 10 trench
- **Goal**: (1) Quantify sticking coefficient (SC) dependence on surface termination, (2) predict SiN sidewall (SW) conformality (conf.) via the sequential DFT→MD→DSMC→KMC coupling loop, and (3) produce a layer-by-layer growth animation inside the trench profile for high H₂ (> 80 sccm), medium-to-low H₂ (10 < H₂ < 20 sccm), and high H₂ (> 80 sccm) with N₂ inhibition.

## Fixed Process & Reactor Conditions
Reactor: 300 mm Si single wafer quadruple sites (RC) chamber with showerhead and susceptor diameter 320 mm
Plasma system: 13.56 MHz continuous wave top-feed CCP
Pressure: 10-22 Torr (process window); **12 Torr = current design point** for all transport derivations
Gap: 9-12 mm
RF power: 300-700 W
Susceptor temperature: 450°C (723 K)
Showerhead temperature: 150°C (423K)
Reactants: N₂ / H₂ plasma
Precursor: P41 = SiH₂I₂ (DIS)
P41 Feed Time: Variable (typical 0.3-1.5 s)
Depo. only ALD loop: P41 feed → N2 purge → N2 / H2 RF on → N2 purge
Depo. with N₂ inhibition loop (optional): Pre-feed N2 only treatment → P41 feed → N2 purge → N2 / H2 RF on → N2 purge

## Fixed Geometry
Opening CD (y direction): 15 nm (top width)
Length (x direction): 110-132 nm
Depth (z direction): 150 nm
Bottom Width (in y direction): 5 nm (tapered)
Aspect Ratio: 10 (150/15)
Sidewall Angle: 88.1° (symmetric taper, measured from horizontal)
Profile Model: 3D trench array, periodic in x (trench length), symmetry in y (half-trench)

### Geometry Details from profile_spec
- Trench length: X=110-132 nm; periodic boundary along X
- Array pitch: 44-48 nm center-to-center in Y
- 3D model: Y-Z cross-section, X periodic, Z positive downward
  - Use the trench centerline as Y=0 and the top surface as Z=0
  - Full top opening: Y=-7.5 to 7.5 nm at Z=0
  - CD expands linearly in the Y direction from Z=0 to Z=15 nm
  - CD tapers linearly in the Y direction from Z=15 to Z=150 nm
  - Full bottom width: Y=-2.5 to 2.5 nm at Z=150 nm
  - Sidewalls taper symmetrically from the maximum CD to the bottom width
  - Half-trench model: simulate Y=0 to 7.5 nm at the top and Y=0 to 2.5 nm at the bottom; Y=0 is the symmetry plane
  - The trench length and its unit cell are along X; the opening and bottom widths are along Y

#### Taper Options (sensitivity)
- Fixed geometry: 15 nm top width and 5 nm bottom width along Y, 150 nm depth along Z, 88.1° sidewall angle, AR=10
- Tapered-1 sensitivity: 15 nm top /8 nm bottom width along Y, 150 nm depth along Z
- Tapered-2 sensitivity: 15 nm top /12 nm bottom width along Y, 150 nm depth along Z
- Re-entrant sensitivity: 15 nm top /5 nm bottom width along Y, 150 nm depth along Z. 18 nm at Z=20 nm; declare explicitly when using this alternative

## 3D Surface Termination Cases (Key Variable)

Write `scripts/generate_surface_terminations.py` to create a triangulated 3D
trench surface for P41 simulations in three H₂-flow cases. Use the fixed
trench geometry above (15 nm top opening, 5 nm bottom width, 150 nm depth,
and the defined X-periodic/half-trench convention); termination changes must
not alter the geometry. Generate one STL per case under `profile/`:

1. `profile/surface_high_h2.stl` — high H₂, H₂ > 80 sccm.
2. `profile/surface_medium_low_h2.stl` — medium-to-low H₂, 10 < H₂ < 20 sccm.
3. `profile/surface_high_h2_n2_inhibition.stl` — high H₂ with N₂ inhibition,
   H₂ > 80 sccm.

The four and only four termination types are NH₂, NH, Si-N-Si, and Si-H. Treat
coverage as a fraction of the physical trench surface area at each depth.
Assign each mesh facet a termination using its centroid depth and the
case-specific fractions. STL does not reliably preserve per-facet labels, so
also write `profile/surface_terminations.json` with the case inputs, depth
profiles, and termination label for every facet (keyed by STL filename and
facet index). Keep the STL geometry identical across cases.

### Coverage profiles and constraints

- Coverage is in [0, 1]; at every depth, the four fractions must sum to 1
  within numerical tolerance. Set Si-H to the non-negative remainder after
  NH₂, NH, and Si-N-Si. Reject invalid inputs rather than silently clipping
  or renormalizing them.
- NH₂ and NH must vary smoothly with depth and follow each case's stated
  increasing/decreasing trends. Make the profile interpolation deterministic.
- No absolute coverage values or proportionality reference points are fixed
  here. Expose H₂ flow, reference-flow values, and calibrated reference
  coverages as script inputs/configuration; do not invent numerical
  coverages. Validate all resulting fractions before mesh generation.

### Case 1 — High H₂ (> 80 sccm)

- NH₂ and NH coverage progressively decrease from Z=0 to Z=150 nm.
- Si-N-Si coverage is constant with depth.
- At Z=0, NH₂ and NH coverage are proportional to H₂ flow relative to the
  configured high-H₂ reference flow.
- Si-H fills the remaining coverage.

### Case 2 — Medium-to-low H₂ (10 < H₂ < 20 sccm)

- NH₂ and NH coverage progressively decrease from Z=0 to Z=150 nm.
- At Z=0, both NH₂ and NH coverage are lower than in Case 1 and scale with
  H₂ flow relative to the configured reference flow.
- Si-N-Si coverage is constant with depth, higher than in Case 1, and scales
  inversely with H₂ flow relative to the configured reference flow.
- Si-H fills the remaining coverage.

### Case 3 — High H₂ (> 80 sccm) with N₂ inhibition

- Use the Case 1 high-H₂ reference conditions. From Z=0 to 30 nm, NH₂ and NH
  coverage progressively increase with depth, while Si-N-Si coverage
  progressively decreases with depth. From Z=30 to 150 nm, NH₂ and NH
  coverage progressively decrease, while Si-N-Si coverage remains constant
  with depth.
- At every depth greater than 30 nm, NH₂, NH, Si-N-Si, and Si-H coverage must
  match Case 1 at the same H₂ flow.
- Model the 0-30 nm region as N₂ inhibition converting part of the NH₂/NH
  coverage to Si-N-Si. Below 30 nm, N₂ inhibition does not affect the surface
  termination profile.
- At Z=0, NH₂ and NH coverage must each be strictly between their
  corresponding Case 1 and Case 2 values, reflecting a weaker reduction than
  lowering H₂.
- Use the Case 1 Si-N-Si coverage as the baseline at Z=30 nm and below;
  above 30 nm, use a configurable depth-dependent conversion profile to
  represent its increase toward the surface. Use calibrated inputs for the
  conversion magnitude; do not assume a numeric conversion fraction.
- Si-H fills the remaining coverage at every depth.
- Validate the coverage ordering and four-species sum at every depth.

## Physics Mechanisms (Must Capture)
1. SC Dependence: P41 SC high on NHₓ (chemisorption via Si-N bond), low on Si-N-Si/Si-H
2. Flux Depletion: High SC at top → precursor consumed before reaching bottom
3. Knudsen Diffusion: λ(P41 in N₂/H₂) ≈ 5.4 µm at 12 Torr, 723 K → Kn = λ/CD ≈ 360 >> 1 (free molecular flow; gas-phase collision probability per 150 nm traversal ≈ 2.8 %)
4. N₂ Inhibition Effect: Reduces top NHₓ → lowers SC → deeper penetration → better bottom coverage
5. Pinch-off Risk: Overgrowth at top corner from high local coverage + parasitic CVD

## Simulation Workflow (Sequential Coupling)
DFT (0 K, static)
  ↓ SC(E_ads, barrier) on the four surface terminations: NH₂, NH, Si-N-Si, Si-H
MD (723 K, dynamic, 1-5 ns)
  ↓ Validated SC(T, ion assist) and adsorption behavior on the four terminations
DSMC (Feature scale, Kn>>1, µs-ms)
  ↓ P41 flux(z), energy/angle distribution at each depth
KMC (Process scale, seconds-hours)
  ↓ Coverage(z, t), conformality, pinch-off prediction, layer-by-layer growth frames and animations for all three H₂ cases

### Growth Animation and Results

- Render the KMC-predicted SiN film growing layer by layer inside the fixed 3D trench profile for all three termination cases: `high_h2`, `medium_low_h2`, and `high_h2_n2_inhibition`. Use the same geometry, spatial scale, camera/view, and cycle checkpoints across cases so the growth and conformality can be compared directly.
- Generate one animation per case from the KMC cycle snapshots, plus the corresponding PNG frames. Each frame must identify its case and ALD cycle and show the film thickness within the trench, including sidewall and bottom growth. Do not depict growth between simulated checkpoints as measured or simulated data.
- Accompany the animations with a machine-readable summary and plots of film thickness versus depth and sidewall conformality versus cycle for each case. Report the simulated cycle range, growth-per-cycle basis, and pinch-off status/time where available; identify unavailable or uncalibrated inputs and do not invent numerical results.
- Treat the animations as visualizations of validated KMC outputs, not as a substitute for the quantitative conformality and pinch-off results. Deliver the three case animations and their quantitative comparison together.

## Surface Site Map for KMC

### Site Density
- Lattice constant: a = 0.3 nm (Si-N bond length)
- Sites per nm²: ~11 sites/nm² (square lattice)
- Half-trench internal surface area per unit X length is approximately (150 nm sidewall + 2.5 nm bottom) × X length
- For X=110-132 nm, this gives approximately 185,000-222,000 sites at 11 sites/nm²; generated site counts depend on lattice discretization

### Site Map Metadata
- lattice_constant_nm: 0.3
- trench_depth_nm: 150
- opening_cd_nm: 15
- bottom_width_nm: 5
- trench_length_x_nm: 110-132
- x_period_nm: 110-132
- array_pitch_y_nm: 44-48
- total_sites: geometry- and discretization-dependent

Coordinates use X along the trench length, Y across its width, and Z down its depth. Site format example:
{"id":0,"x":0.0,"y":7.5,"z":0.0,"type":"top_corner","neighbors":[1,500]}

Termination profile cases: `high_h2`, `medium_low_h2`, and
`high_h2_n2_inhibition`. Each case defines continuous coverage profiles over
Z=0-150 nm for NH₂, NH, Si-N-Si, and Si-H. Validate all four fractions at
every profile depth. Case 3 includes its 30 nm transition and must match Case 1
at every depth greater than 30 nm for the same H₂ flow.

## Scale/IC/BC Application Rules for This Workspace

### DFT
Scale: Å~nm, 0 K static, electronic structure
IC: Surface slab with one of the four termination types and coverage profiles
as above, lattice constant from Si₃N₄
BC: Periodic slab, vacuum 15 Å, dipole correction

### MD
Scale: nm, ps-ns, 723 K NVT/NPT
IC: DFT relaxed surface + P41 gas at 10-22 Torr
BC: Periodic lateral, fixed bottom layer, thermostat

### DSMC
Scale: Spatial 10 nm~100 µm, µs-ms, Kn>>1
IC: Trench geometry 15 nm opening CD along Y / 150 nm depth along Z, with a 5 nm bottom width along Y; X is the periodic trench-length direction
BC: Top boundary: P41 Maxwell flux from p_P41(t) ~ 0.4 mTorr (clean surface) rising to ~26 mTorr (saturated); the total chamber pressure (12 Torr) is NOT the precursor partial pressure, and the precursor is supply-limited - see dsmc/dsmc_setup.py. Walls: Diffuse Reflection, Thermal Accommodation=1.0, Sticking Coefficient per Langmuir model from DFT/MD

#### DSMC Mesh Spec
Cartesian Grid (recommended):
- X: 0 to 110-132 nm, Cell Size 5 nm, Count 22-27 (periodic)
- Y: 0 to 7.5 nm for the half-trench, Cell Size 1.5 nm, Count 5 (symmetry at Y=0)
- Z: -50 to 150 nm, Cell Size 5 nm, Count 40

Unstructured alternative:
- Tetrahedral mesh conforming to trench walls
- ~50,000 cells
- Boundary layer refinement near walls 1 nm

### KMC
Scale: Process seconds-hours, site-level
IC: Site map from profile/site_map.json and continuous termination profiles
for the selected H₂ case
BC: P41 flux(z) from DSMC, desorption rate from MD, periodic X

## Key Outputs
SC_P41(NH₂), SC_P41(NH), SC_P41(Si-N-Si), SC_P41(Si-H) | DFT/MD | Primary input
P41 flux vs depth Z | DSMC | Transport profile
Surface coverage θ(z, t_feed) | KMC | Conformality prediction
Pinch-off time (cycles to closure) | KMC | Process window
Optimal N₂ inhibition dose | KMC sweep | Recipe optimization
Layer-by-layer SiN growth animation inside the trench profile for each of the three H₂ cases | KMC | Visual comparison of growth and sidewall/bottom coverage by cycle
Film thickness versus depth, sidewall conformality versus cycle, and a cross-case quantitative summary | KMC | Reproducible comparison of the three cases

## Generated Output Files
Regenerated by `python scripts/generate_profile.py`:
- profile/trench.stl | STL ASCII | DSMC geometry
- profile/trench.obj | OBJ | Visualization
- profile/site_map.json | JSON | KMC lattice
- profile/surface_map.json | JSON | DSMC BC, KMC IC
- profile/dsmc_mesh.vtk | VTK | DSMC unstructured
- profile/mesh_info.json | JSON | Mesh metadata

Surface termination meshes and their facet-coverage metadata are generated
separately by `python scripts/generate_surface_terminations.py`:
- profile/surface_high_h2.stl | STL | High-H₂ termination case
- profile/surface_medium_low_h2.stl | STL | Medium-to-low-H₂ termination case
- profile/surface_high_h2_n2_inhibition.stl | STL | High-H₂ with N₂ inhibition
- profile/surface_terminations.json | JSON | Per-case coverage profiles and facet labels

KMC growth visualizations and comparison results:
- `kmc/results/animations/high_h2.mp4`, `kmc/results/animations/medium_low_h2.mp4`, and `kmc/results/animations/high_h2_n2_inhibition.mp4` | MP4 | Layer-by-layer growth inside the trench profile, one animation per case
- `kmc/results/animations/<case>/` | PNG frames | Cycle-indexed frames used to create each animation
- `kmc/results/animation_summary.json` | JSON | Simulation inputs, cycle range, thickness/conformality results, and pinch-off status/time for all cases
- `kmc/results/film_thickness_vs_depth.png` and `kmc/results/conformality_vs_cycle.png` | PNG | Quantitative KMC results for cross-case comparison

Create the animations and comparison outputs from validated KMC snapshots and calibrated inputs. Keep the three cases on identical geometry and visual scales; clearly report missing inputs or results instead of filling them with assumed values.

White-Box Analogy: 3D profile 就像蓋房子的圖紙：定義溝槽長什麼樣（X方向長110-132nm、Y方向開口寬15nm/底寬5nm、Z方向深150nm）、牆壁貼什麼磁磚（NH₂、NH、Si-N-Si 等終端）、每平方釘幾顆釘（晶格常數0.3nm）。DFT/MD 告訴你每種磁磚「黏不黏 P41」，DSMC 算「風箱吹進去多少 P41 能到各深度」，KMC 算「貼完幾層磁磚會不會蓋死門口」.

## Workspace Conventions
- Profile files regenerate with: python scripts/generate_profile.py
- Surface termination cases generate with: python scripts/generate_surface_terminations.py
- KMC animations must be generated from cycle-indexed simulation snapshots for all three termination cases; preserve the underlying snapshots and quantitative comparison outputs alongside the videos.
- site_map.json (334 MB) not tracked; exceeds GitHub 100 MB limit
- Terminology: P41 = SiH₂I₂, AR = Aspect Ratio, SC = Sticking Coefficient
- Units: nm, Torr, K, eV, s

## Interaction Rules (workspace-specific)
- Any SC assumption must reference termination fractions above
- Any geometry change must keep CD 15 nm / Depth 150 nm unless explicitly declared
- N₂ inhibition dose expressed as the NH₂/NH fraction reduction in the top
  0-30 nm profile
- Growth animations and reported comparisons must use validated KMC results for all three specified H₂ cases and must not present uncalibrated assumptions as simulation results
- Pushback if proposed scale violates Kn>>1 for DSMC or uses DFT for macroscopic coverage

## Document Parser Task (Nemotron Parse 2.0)

### Purpose
自動化從實驗報告/製程紀錄 PDF 提取表面終端分數、製程參數並生成 surface_map.json / kmc_params.json，供 DSMC/KMC 耦合使用。

### Sub-agent: Document_Parser_Nemotron
- **Tool**: Nemotron Parse 2.0 (PDF → structured JSON)
- **Input**: PDF path(s) in workspace `/input/pdfs/` or user-provided URL
- **Output**:
  - `profile/surface_map.json` (continuous coverage profiles for the three H₂ cases)
  - `profile/kmc_params.json` (feed time, temperature, pressure, N₂ inhibition dose)

### Task SOP
1. **Scale**: Document parsing → semantic extraction, no physics simulation
2. **IC**: PDF exists, contains tables of termination fractions or process parameters. If missing, request file.
3. **BC**: Output must conform to AGENTS.md schema:
   - `surface_map.json` keys: `high_h2`, `medium_low_h2`, and `high_h2_n2_inhibition`; each contains continuous depth profiles from 0 to 150 nm for exactly NH₂, NH, Si-N-Si, and Si-H, with all fractions in [0, 1] and summing to 1 at every depth
   - Case 3 profiles include the 30 nm transition, match Case 1 at every depth greater than 30 nm for the same H₂ flow, and satisfy the specified NH₂/NH ordering at Z=0
   - kmc_params.json keys: `p41_feed_time_s`, `temperature_K`, `pressure_Torr`, `n2_inhibition_dose`, `surface_termination`

### Execution Steps
- Validate PDF readability via Nemotron Parse 2.0
- Extract calibrated termination coverage profiles for NH₂/NH/Si-N-Si/Si-H and the H₂ flows/reference inputs for all three cases
- Preserve continuous depth dependence and the Case 3 transition at 30 nm; do not bin, normalize, or infer missing coverages
- Derive kmc_params from process table: Feed Time, Temp 723 K, Pressure 10-22 Torr
- Write `profile/surface_map.json` and `profile/kmc_params.json`
- Validate JSON schema against AGENTS.md spec; reject and request correction if any fraction is outside [0,1], fractions do not sum to 1, or required profile inputs are missing

### Example Call
```
sub-agent Document_Parser_Nemotron
input: /Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow/input/pdfs/PEALD_SiN_Report_Q3.pdf
output: profile/surface_map.json, profile/kmc_params.json
```

### Failure Modes
- PDF scanned image → Nemotron Parse 2.0 OCR fallback, accuracy check required
- Missing termination fractions → Request additional data, do not assume
- Inconsistent units → Convert to nm/K/Torr/s before export

