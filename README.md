# PEALD SiN Trench 3D Modeling - P41 (SiH₂I₂) Diffusion & Adsorption

## Project Focus (Only Two Things)
1. **DFT/MD → Sticking Coefficient (SC)**: P41 on different surface terminations (NH₂, NH, Si-N-Si, Si-H)
2. **DSMC + KMC → Diffusion & Coverage**: P41 transport via Knudsen diffusion into AR 10 trench, surface coverage vs depth

---
## Reactor & Process Conditions
| Parameter | Value |
|-----------|-------|
| Reactor | 13.56 MHz top-feed CCP |
| Pressure | 10-22 Torr |
| Gap | 9-12 mm |
| Power | 300-700 W |
| Temperature | 450°C (723 K) |
| Reactants | N₂ / H₂ plasma |
| Precursor | P41 = SiH₂I₂ (diiodosilane) |
| P41 Feed Time | Variable (typical 0.3-1.5 s) |
| N₂ Inhibition | Pre-feed treatment (optional) |

---
## 3D Trench Profile (Fixed Geometry)
| Parameter | Value |
|-----------|-------|
|| Opening CD | 15 nm (Y direction) ||
|| Depth | 150 nm (Z direction) ||
|| Bottom Width | 5 nm (Y direction) ||
|| Aspect Ratio | 10 (150/15) ||
|| Sidewall Angle | 88.1° (symmetric taper, measured from horizontal) ||

**Profile Model**: 3D trench array, periodic in X (trench length), symmetry in Y (half-trench); Y-Z cross-section, Z positive downward

---
## Surface Termination States (Key Variable)
| Case | Termination profile (continuous depth 0-150 nm) |
|------|--------------------------------------------------|
| **high_h2** (H₂ > 80 sccm) | NH₂, NH progressively decrease Z=0→150 nm; Si-N-Si constant; Si-H remainder |
| **medium_low_h2** (10 < H₂ < 20 sccm) | NH₂, NH lower than high_h2 at Z=0, decrease with depth; Si-N-Si constant, higher than high_h2; Si-H remainder |
| **high_h2_n2_inhibition** (H₂ > 80 sccm + N₂ inhibition) | Z=0-30 nm: NH₂/NH increase with depth, Si-N-Si decreases; Z=30-150 nm: matches high_h2 |

Four species only: NH₂, NH, Si-N-Si, Si-H (Si≡N removed). Fractions sum to 1 at every depth.

---
## Physics Mechanisms to Capture
1. **SC Dependence**: P41 SC high on NHₓ (chemisorption via Si-N bond), low on Si-N-Si/Si-H
2. **Flux Depletion**: High SC at top → precursor consumed before reaching bottom
3. **Knudsen Diffusion**: λ ~ 100 nm at 20 Torr, Kn = λ/CD ≈ 6-10 >> 1 (free molecular flow)
4. **N₂ Inhibition Effect**: Reduces top NHₓ → lowers SC → deeper penetration → better bottom coverage
5. **Pinch-off Risk**: Overgrowth at top corner from high local coverage + parasitic CVD

---
## Simulation Workflow (Sequential Coupling)
```
DFT (0 K, static)
    ↓ SC(E_ads, barrier) on 4 surface terminations (NH₂, NH, Si-N-Si, Si-H)
MD (723 K, dynamic, 1-5 ns)
    ↓ Validated SC(T, ion assist), physisorption on Si-I
DSMC (Feature scale, Kn>>1, µs-ms)
    ↓ P41 flux(z), energy/angle distribution at each depth
KMC (Process scale, seconds-hours)
    ↓ Coverage(z, t), conformality, pinch-off prediction
```
---
## Key Outputs
| Output | Method | Use |
|--------|--------|-----|
|| SC_P41(NH₂), SC_P41(NH), SC_P41(Si-N-Si), SC_P41(Si-H) | DFT/MD | Primary input ||
| P41 flux vs depth z | DSMC | Transport profile |
| Surface coverage θ(z, t_feed) | KMC | Conformality prediction |
| Pinch-off time (cycles to closure) | KMC | Process window |
| Optimal N₂ inhibition dose | KMC sweep | Recipe optimization |
---
## Directory Structure
```
├── dft/           # DFT calculations: SC on 4 terminations (NH₂, NH, Si-N-Si, Si-H)
├── md/            # MD validation: SC at 723K, ion assist, physisorption
├── dsmc/          # DSMC: Knudsen diffusion in 3D trench
├── kmc/           # KMC: surface diffusion + adsorption, coverage(z,t)
├── profile/       # 3D trench geometry (STL, mesh, site map)
├── scripts/       # Automation, coupling, post-processing
└── README.md      # This file
```
---
## Interview‑derived artifacts (from grill‑me session)

- `dsmc/dsmc_setup.py` : Python script that computes mean free path, Knudsen number, recommended DSMC cell size, time step, particles per cell, and example surface‑rate constants (based on 22 Torr, 450 °C conditions).
- `docs/ccp_uniformity_plan.md` : Full interview summary – goals, key parameters, success metrics, DSMC‑DFT‑KMC workflow, coupling method, validation plan, and next steps.
---
## Python Environment

The Python scripts use only the standard library. Python 3.14.2 was used to verify
this repository's scripts. Create and use the project virtual environment in PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
```

Run scripts with `.\.venv\Scripts\python.exe` or activate the environment first.

---
## Regenerating Generated Artifacts
`profile/site_map.json` (334 MB, 2,175,342 sites) is **not tracked** — it exceeds GitHub's
100 MB per-blob hard limit. Regenerate the full geometry set (STL, site_map, surface_map,
mesh_info) with:

```powershell
.\.venv\Scripts\python.exe scripts\generate_profile.py
```