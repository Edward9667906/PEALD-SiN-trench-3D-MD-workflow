# DFT Protocol: P41 (SiH₂I₂) Sticking Coefficient on Surface Terminations

## Mandatory Framework (AGENTS.md)

### 1. Scale (尺度適用性)
| Parameter | Value | Justification |
|-----------|-------|---------------|
| **Space** | Periodic slab: 3×3 or 4×4 surface unit cell, 15-20 Å vacuum | Captures P41 adsorption geometry, avoids image interactions |
| **Time** | Static (0 K) + NEB barriers | Ground state adsorption energy, reaction barriers |
| **Temperature** | 0 K (electronic) → thermal corrections via phonons | DFT gives E_ads, E_a; T-correction via harmonic approximation |
| **Method** | DFT: PBE-D3(BJ) or optB86b-vdW | vdW critical for physisorption; D3 for chemisorption |
| **k-points** | 3×3×1 (slab) → Γ-point for large cells | Converged for surface energies |
| **Cutoff** | 500-600 eV (PAW) | Standard for Si, N, H, I |

**Physical Limit**: DFT gives 0 K energetics. Sticking coefficient at 723 K requires:
- E_ads (thermodynamics)
- E_a for dissociation (kinetics)
- Partition functions for pre-exponential factor
- MD validates at temperature

---

### 2. IC (初始條件) - Surface Models

| Surface Termination | Slab Model | Key Atoms | Notes |
|---------------------|------------|-----------|-------|
| **NH₂-rich** | SiN(001) or amorphous SiNₓ, 2×2 supercell | N terminated with 2H | High H₂ flow, no inhibition |
| **NH-rich** | Same slab, N terminated with 1H | N-H | Intermediate |
| **Si-N-Si (bridging)** | Bulk-like SiN, N 3-coordinated | N bonded to 2 Si | Low NHₓ, bottom of trench |
| **Si≡N (terminal nitride)** | N 1-coordinated to Si | Si≡N | Very low reactivity |
| **Si-H** | Si terminated with H | Si-H | After etch, inhibition |

**P41 Initial State**: Gas-phase SiH₂I₂, optimized geometry (tetrahedral Si, Si-I ~2.55 Å, Si-H ~1.5 Å)

---

### 3. BC (邊界條件)
| Boundary | Condition |
|----------|-----------|
| **Slab Bottom** | Fixed bottom 2 layers (bulk constraint) |
| **Lateral** | Periodic (3×3 or 4×4) |
| **Vacuum** | 15-20 Å, dipole correction |
| **Spin** | Non-magnetic (closed shell) |
| **Charge** | Neutral |

---

## Calculations Required

### A. Adsorption Energy (E_ads)
```
E_ads = E(slab + P41) - E(slab) - E(P41_gas)
```
- **Molecular adsorption**: P41 intact on surface (physisorption/weak chemisorption)
- **Dissociative adsorption**: P41 → SiH₂I* + I* or SiH₂* + 2I*
- **Multiple sites**: Top-N, bridge, hollow for each termination

### B. Reaction Barriers (NEB)
| Reaction | Initial | Final | Purpose |
|----------|---------|-------|---------|
| P41 + NH₂ → SiH₂I-NH-Si + HI | Molecular ads | Dissociated | Ligand elimination step 1 |
| P41 + NH → SiH₂I-N-Si + HI | Molecular ads | Dissociated | Ligand elimination step 2 |
| P41 + Si-H → SiH₂I-Si + HI | Molecular ads | Dissociated | On Si-H termination |
| P41 + Si-N-Si → no reaction | - | - | Confirm inertness |
| P41 + Si≡N → no reaction | - | - | Confirm inertness |
| I* + H* → HI(g) | Adsorbed I, H | Gas HI | I removal (critical for clean film) |

### C. Vibrational Analysis
- Compute phonons for adsorbed states → partition functions
- Pre-exponential factor ν₀ = ∏ν_reactants / ∏ν_TS (harmonic TST)

---

## Sticking Coefficient Model (from DFT)

**Thermodynamic SC** (equilibrium):
```
S_eq = 1 / (1 + exp(-E_ads/kT) × (q_gas/q_ads) × (P/P₀))
```

**Kinetic SC** (TST, for dissociative adsorption):
```
S_kin = κ × (k_BT/h) × exp(-E_a/kT) × (q_TS/q_gas) × τ_residence
```
- κ: transmission coefficient (~1)
- τ_residence: surface residence time before desorption

**For KMC Input**: Provide E_ads, E_a, ν₀ for each termination. KMC computes SC(T, coverage).

---

## Computational Details

### Software: VASP / Quantum ESPRESSO / CP2K
```bash
# VASP example INCAR
SYSTEM = P41_on_NH2_SiN
ENCUT = 550
EDIFF = 1E-6
ISMEAR = 0; SIGMA = 0.05
IVDW = 12  # D3(BJ)
ISIF = 2   # relax ions only
NSW = 100
IBRION = 2
POTIM = 0.1
LREAL = Auto
```

### Convergence Tests
- [ ] Slab thickness (4 vs 6 vs 8 layers)
- [ ] Vacuum size (15 vs 20 vs 25 Å)
- [ ] k-point mesh (3×3×1 vs 4×4×1)
- [ ] Supercell size (2×2 vs 3×3 vs 4×4)
- [ ] Functional (PBE-D3 vs optB86b-vdW vs SCAN-rVV10)

### Output for Next Scale (MD)
| Surface | E_ads (mol) | E_ads (diss) | E_a (diss) | ν₀ (s⁻¹) | Charge Transfer |
|---------|-------------|--------------|------------|----------|-----------------|
| NH₂ | -1.2 eV | -2.8 eV | 0.6 eV | 10¹³ | Siδ+-Nδ- |
| NH | -0.9 eV | -2.5 eV | 0.8 eV | 10¹³ | |
| Si-N-Si | -0.3 eV | N/A | >2.0 eV | - | Physisorption only |
| Si≡N | -0.2 eV | N/A | >2.5 eV | - | Physisorption only |
| Si-H | -0.5 eV | -1.8 eV | 1.1 eV | 10¹² | Weak |

---

## White-Box Analogy
> DFT 就像**用量子力學算「鑰匙能不能插進鎖孔」**：P41 是鑰匙，NH₂/NH 是合適的鎖孔（化學鍵形成），Si-N-Si/Si≡N 是焊死的鎖孔（只能物理吸附），Si-H 是變形的鎖孔（勉強能插但很難轉動）。算出結合能、活化能障、嘗試頻率，才能告訴 MD 和 KMC：「這個表面好不好黏、黏了會不會反應、反應有多快」。

---

## Execution Plan
1. Build 5 surface slabs + P41 gas molecule
2. Geometry optimization: clean surfaces, P41 gas
3. Adsorption search: 3-5 initial positions per surface
4. NEB for dissociation barriers on reactive surfaces (NH₂, NH, Si-H)
5. Phonon calculations for pre-exponential factors
6. Compile SC parameters → `dft/results/sc_parameters.json`