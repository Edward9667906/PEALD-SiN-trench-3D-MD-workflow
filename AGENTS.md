# PEALD SiN Trench 3D Modeling - Workspace-Level Agent Configuration

## Project Identity
- **Workspace**: /Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow
- **Focus**: P41 = SiH₂I₂ (diiodosilane) diffusion & adsorption in AR 7.5-10 trench
- **Goal**: Quantify sticking coefficient (SC) dependence on surface termination, predict flux depletion, conformality, pinch-off via sequential DFT→MD→DSMC→KMC coupling

## Fixed Process & Reactor Conditions
Reactor: 13.56 MHz top-feed CCP
Pressure: 10-22 Torr
Gap: 9-12 mm
Power: 300-700 W
Temperature: 450°C (723 K)
Reactants: N₂ / H₂ plasma
Precursor: P41 = SiH₂I₂
P41 Feed Time: Variable (typical 0.3-1.5 s)
N₂ Inhibition: Pre-feed treatment (optional)

## Fixed Geometry
Opening CD: 15 nm (top)
Depth: 150 nm
Bottom Width: 100-200 nm (tapered)
Aspect Ratio: 7.5-10 (150/15 to 150/10)
Sidewall Angle: ~87-89° (slight taper)
Profile Model: 3D trench array, periodic in Y (trench length), symmetry in X (half-trench)

### Geometry Details from profile_spec
- Trench Length (Y): Periodic, simulate unit cell: 50 nm in Y
- Array Pitch: 30 nm center-to-center in X
- 3D Model Definition (X-Z cross-section, Y periodic, origin top-left corner)
  - Top opening: X=0 to X=15, Z=0
  - Left sidewall: X=0, Z=0 to Z=150
  - Right sidewall: X=15, Z=0 to Z=150
  - Bottom: X=0 to X=15, Z=150
  - Symmetric: simulate X ∈ [0, 15] nm (half-trench)

#### Taper Options (sensitivity)
- Nominal: Bottom Width 15 nm, Sidewall Angle 90°, AR=10, Vertical
- Tapered-1: Bottom Width 12 nm, Sidewall Angle 89°, AR=10, Slight taper
- Tapered-2: Bottom Width 10 nm, Sidewall Angle 88°, AR=12.5, Moderate taper
- Re-entrant: 18 nm top /10 nm bottom, Angle 87° top /89° bottom, Top widening

## Surface Termination States (Key Variable)

### Depo Only (high H₂)
Top Corner: NH₂ (0.5), NH (0.3), Si-H (0.2)
Upper Sidewall: NH₂ (0.4), NH (0.3), Si-H (0.3)
Mid Sidewall: NH (0.4), Si-N-Si (0.4), Si-H (0.2)
Bottom: Si-N-Si (0.6), Si≡N (0.3), Si-H (0.1)

### N₂ Inhib + Depo
Top Corner: NH₂ (0.1), NH (0.1), Si-H (0.8)
Upper Sidewall: NH₂ (0.1), NH (0.1), Si-H (0.8)
Mid Sidewall: NH (0.2), Si-N-Si (0.5), Si-H (0.3)
Bottom: Si-N-Si (0.7), Si≡N (0.2), Si-H (0.1)

NHₓ density decreases top→bottom; N₂ inhibition flattens NHₓ gradient

#### Depth Zones for Termination Gradient
Zone 1 (Top): 0-20 nm
- Depo Only: NH₂:0.5, NH:0.3, Si-H:0.2
- N₂ Inhib: NH₂:0.1, NH:0.1, Si-H:0.8

Zone 2 (Upper): 20-60 nm
- Depo Only: NH₂:0.3, NH:0.4, Si-H:0.3
- N₂ Inhib: NH₂:0.1, NH:0.1, Si-H:0.8

Zone 3 (Mid): 60-100 nm
- Depo Only: NH:0.4, Si-N-Si:0.4, Si-H:0.2
- N₂ Inhib: NH₂:0.1, NH:0.1, Si-H:0.8

Zone 4 (Lower): 100-150 nm
- Depo Only: Si-N-Si:0.6, Si≡N:0.3, Si-H:0.1
- N₂ Inhib: NH₂:0.1, NH:0.1, Si-H:0.8

## Physics Mechanisms (Must Capture)
1. SC Dependence: P41 SC high on NHₓ (chemisorption via Si-N bond), low on Si-N-Si/Si≡N/Si-H
2. Flux Depletion: High SC at top → precursor consumed before reaching bottom
3. Knudsen Diffusion: λ ~ 100 nm at 20 Torr, Kn = λ/CD ≈ 6-10 >> 1 (free molecular flow)
4. N₂ Inhibition Effect: Reduces top NHₓ → lowers SC → deeper penetration → better bottom coverage
5. Pinch-off Risk: Overgrowth at top corner from high local coverage + parasitic CVD

## Simulation Workflow (Sequential Coupling)
DFT (0 K, static)
  ↓ SC(E_ads, barrier) on 5 surface terminations
MD (723 K, dynamic, 1-5 ns)
  ↓ Validated SC(T, ion assist), physisorption on Si-I
DSMC (Feature scale, Kn>>1, µs-ms)
  ↓ P41 flux(z), energy/angle distribution at each depth
KMC (Process scale, seconds-hours)
  ↓ Coverage(z, t), conformality, pinch-off prediction

## Surface Site Map for KMC

### Site Density
- Lattice constant: a = 0.3 nm (Si-N bond length)
- Sites per nm²: ~11 sites/nm² (square lattice)
- Total sites per μm trench length: ~11 × (perimeter × depth) ≈ 11 × (30 nm × 150 nm) ≈ 50,000 sites/μm

### Site Map Metadata
- lattice_constant_nm: 0.3
- trench_depth_nm: 150
- opening_cd_nm: 15
- bottom_width_nm: 15
- y_period_nm: 50
- total_sites: 50000

Site format example:
{"id":0,"x":0.0,"y":0.0,"z":0.0,"type":"top_corner","neighbors":[1,500]}

Termination map keys: depo_only / n2_inhibition with depth zones as above

## Scale/IC/BC Application Rules for This Workspace

### DFT
Scale: Å~nm, 0 K static, electronic structure
IC: Surface slab with termination fractions as above, lattice constant from Si₃N₄
BC: Periodic slab, vacuum 15 Å, dipole correction

### MD
Scale: nm, ps-ns, 723 K NVT/NPT
IC: DFT relaxed surface + P41 gas at 10-22 Torr
BC: Periodic lateral, fixed bottom layer, thermostat

### DSMC
Scale: Spatial 10 nm~100 µm, µs-ms, Kn>>1
IC: Trench geometry 15 nm CD / 150 nm depth, initial vacuum
BC: Top boundary: P41 Maxwell flux (1 Torr, 423 K); walls: Diffuse Reflection, Thermal Accommodation=1.0, Sticking Coefficient per Langmuir model from DFT/MD

#### DSMC Mesh Spec
Cartesian Grid (recommended):
- X: -10 to 25 nm, Cell Size 2 nm, Count 18
- Y: 0 to 50 nm, Cell Size 5 nm, Count 10 (periodic)
- Z: -50 to 150 nm, Cell Size 5 nm, Count 40

Unstructured alternative:
- Tetrahedral mesh conforming to trench walls
- ~50,000 cells
- Boundary layer refinement near walls 1 nm

### KMC
Scale: Process seconds-hours, site-level
IC: Site map from profile/site_map.json, termination map per recipe
BC: P41 flux(z) from DSMC, desorption rate from MD, periodic Y

## Key Outputs
SC_P41(NH₂), SC_P41(NH), SC_P41(Si-N-Si), SC_P41(Si≡N), SC_P41(Si-H) | DFT/MD | Primary input
P41 flux vs depth z | DSMC | Transport profile
Surface coverage θ(z, t_feed) | KMC | Conformality prediction
Pinch-off time (cycles to closure) | KMC | Process window
Optimal N₂ inhibition dose | KMC sweep | Recipe optimization

## Generated Output Files
Regenerated by `python scripts/generate_profile.py`:
- profile/trench.stl | STL ASCII | DSMC geometry
- profile/trench.obj | OBJ | Visualization
- profile/site_map.json | JSON | KMC lattice
- profile/surface_map.json | JSON | DSMC BC, KMC IC
- profile/dsmc_mesh.vtk | VTK | DSMC unstructured
- profile/mesh_info.json | JSON | Mesh metadata

White-Box Analogy: 3D profile 就像蓋房子的圖紙：定義溝槽長什麼樣（CD 15nm、深 150nm、底部寬 100-200nm）、牆壁貼什麼磁磚（NH₂、NH、Si-N-Si 等終端）、每平方釘幾顆釘（site density 0.3nm）。DFT/MD 告訴你每種磁磚「黏不黏 P41」，DSMC 算「風箱吹進去多少 P41 能到各深度」，KMC 算「貼完幾層磁磚會不會蓋死門口」.

## Workspace Conventions
- Profile files regenerate with: python scripts/generate_profile.py
- site_map.json (334 MB) not tracked; exceeds GitHub 100 MB limit
- Terminology: P41 = SiH₂I₂, AR = Aspect Ratio, SC = Sticking Coefficient
- Units: nm, Torr, K, eV, s

## Interaction Rules (workspace-specific)
- Any SC assumption must reference termination fractions above
- Any geometry change must keep CD 15 nm / Depth 150 nm unless explicitly declared
- N₂ inhibition dose expressed as NH₂/NH fraction reduction at top zones
- Pushback if proposed scale violates Kn>>1 for DSMC or uses DFT for macroscopic coverage

## Document Parser Task (Nemotron Parse 2.0)

### Purpose
自動化從實驗報告/製程紀錄 PDF 提取表面終端分數、製程參數並生成 surface_map.json / kmc_params.json，供 DSMC/KMC 耦合使用。

### Sub-agent: Document_Parser_Nemotron
- **Tool**: Nemotron Parse 2.0 (PDF → structured JSON)
- **Input**: PDF path(s) in workspace `/input/pdfs/` or user-provided URL
- **Output**:
  - `profile/surface_map.json` (termination fractions per depth zone, recipe)
  - `profile/kmc_params.json` (feed time, temperature, pressure, N₂ inhibition dose)

### Task SOP
1. **Scale**: Document parsing → semantic extraction, no physics simulation
2. **IC**: PDF exists, contains tables of termination fractions or process parameters. If missing, request file.
3. **BC**: Output must conform to AGENTS.md schema:
   - surface_map.json keys: `depo_only`, `n2_inhibition`, each with depth zones 0-20/20-60/60-100/100-150 nm, values sum≈1.0 per zone
   - kmc_params.json keys: `p41_feed_time_s`, `temperature_K`, `pressure_Torr`, `n2_inhibition_dose`, `surface_termination`

### Execution Steps
- Validate PDF readability via Nemotron Parse 2.0
- Extract tables with termination fractions NH₂/NH/Si-N-Si/Si≡N/Si-H
- Map to Depth Zones; normalize fractions to 1.0
- Derive kmc_params from process table: Feed Time, Temp 723 K, Pressure 10-22 Torr
- Write `profile/surface_map.json` and `profile/kmc_params.json`
- Validate JSON schema against AGENTS.md spec; pushback if fractions out of [0,1] or sum≠1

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
