# PEALD SiN Trench 3D Modeling - P41 (SiH₂I₂) Diffusion & Adsorption

## Project Focus (Only Two Things)
1. **DFT/MD → Sticking Coefficient (SC)**: P41 on different surface terminations (NH₂, NH, Si-N-Si, Si≡N, Si-H)
2. **DSMC + KMC → Diffusion & Coverage**: P41 transport via Knudsen diffusion into AR 5-10 trench, surface coverage vs depth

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
| Opening CD | 15 nm |
| Depth | 150 nm |
| Bottom Width | 100-200 nm (tapered) |
| Aspect Ratio | 7.5-10 (150/15 to 150/10) |
| Sidewall Angle | ~87-89° (slight taper) |

**Profile Model**: 3D trench array, periodic in Y (trench length), symmetry in X (half-trench)

---
## Surface Termination States (Key Variable)
| Recipe | Top Corner | Upper Sidewall | Mid Sidewall | Bottom |
|--------|------------|----------------|--------------|--------|
| **Depo Only** (high H₂) | NH₂ (0.5), NH (0.3), Si-H (0.2) | NH₂ (0.4), NH (0.3), Si-H (0.3) | NH (0.4), Si-N-Si (0.4), Si-H (0.2) | Si-N-Si (0.6), Si≡N (0.3), Si-H (0.1) |
| **N₂ Inhib + Depo** | NH₂ (0.1), NH (0.1), Si-H (0.8) | NH₂ (0.1), NH (0.1), Si-H (0.8) | NH (0.2), Si-N-Si (0.5), Si-H (0.3) | Si-N-Si (0.7), Si≡N (0.2), Si-H (0.1) |

*NHₓ density decreases top→bottom; N₂ inhibition flattens NHₓ gradient*

---
## Physics Mechanisms to Capture
1. **SC Dependence**: P41 SC high on NHₓ (chemisorption via Si-N bond), low on Si-N-Si/Si≡N/Si-H
2. **Flux Depletion**: High SC at top → precursor consumed before reaching bottom
3. **Knudsen Diffusion**: λ ~ 100 nm at 20 Torr, Kn = λ/CD ≈ 6-10 >> 1 (free molecular flow)
4. **N₂ Inhibition Effect**: Reduces top NHₓ → lowers SC → deeper penetration → better bottom coverage
5. **Pinch-off Risk**: Overgrowth at top corner from high local coverage + parasitic CVD

---
## Simulation Workflow (Sequential Coupling)
```
DFT (0 K, static)
    ↓ SC(E_ads, barrier) on 5 surface terminations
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
| SC_P41(NH₂), SC_P41(NH), SC_P41(Si-N-Si), SC_P41(Si≡N), SC_P41(Si-H) | DFT/MD | Primary input |
| P41 flux vs depth z | DSMC | Transport profile |
| Surface coverage θ(z, t_feed) | KMC | Conformality prediction |
| Pinch-off time (cycles to closure) | KMC | Process window |
| Optimal N₂ inhibition dose | KMC sweep | Recipe optimization |
---
## Directory Structure
```
├── dft/           # DFT calculations: SC on 5 terminations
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