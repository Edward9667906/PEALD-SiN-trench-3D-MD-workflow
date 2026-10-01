# MD Protocol: P41 Sticking Coefficient Validation at 723 K

## Mandatory Framework (AGENTS.md)

### 1. Scale (尺度適用性)
| Parameter | Value | Justification |
|-----------|-------|---------------|
| **Space** | 5×5×8 nm³ slab + 5 nm vacuum | Fits ~5000 atoms, captures surface reconstruction |
| **Time** | 0.5 fs timestep, 1-2 ns production | Ion impact (ps), surface relaxation (ns) |
| **Temperature** | 723 K (450°C) | Reactor substrate temperature |
| **Ensemble** | NVT (Nose-Hoover, τ=100 fs) for bulk; NVE impact zone | Thermal bath mimics substrate |
| **Potential** | **ReaxFF (Si/N/H/I)** validated against DFT | Reactive for bond breaking/formation |
| **Ion Model** | ZBL + ReaxFF for high-E collisions | Core repulsion at 20-100 eV |

**Physical Limit**: MD flux ~10¹⁶ cm⁻²s⁻¹ (100-1000× experimental). Use **accelerated flux** with **KMC upscaling** for coverage.

---

### 2. IC (初始條件)

#### Surface Slabs (from DFT-optimized structures)
| System | Termination | Composition | Size |
|--------|-------------|-------------|------|
| MD-1 | NH₂-rich | SiNₓ, 50% NH₂, 30% NH, 20% Si-H | 5×5 nm² |
| MD-2 | NH-rich | SiNₓ, 20% NH₂, 50% NH, 30% Si-H | 5×5 nm² |
| MD-3 | Low NHₓ (inhibited) | SiNₓ, 10% NH₂, 10% NH, 80% Si-H | 5×5 nm² |
| MD-4 | Si-N-Si bridging | Crystalline β-Si₃N₄ (001) | 5×5 nm² |
| MD-5 | Si≡N terminal | N-terminated SiN | 5×5 nm² |
| MD-6 | Si-H | H-terminated Si | 5×5 nm² |

#### Gas Phase
- **P41 (SiH₂I₂)**: Single molecule injected per run, random orientation
- **Ion assist**: N₂⁺, H⁺, N⁺ at 20-100 eV (cosine angular distribution)
- **Radicals**: N, H at 0.5 eV (thermal)

---

### 3. BC (邊界條件)
| Boundary | Condition |
|----------|-----------|
| **Bottom (Z-)** | Fixed bottom 2 layers + thermostat (723 K) |
| **Top (Z+)** | Open, P41/ion injection via `fix deposit` |
| **X, Y** | Periodic (surface plane) |
| **Thermal Accommodation** | α = 1.0 (diffuse reflection) on surface |

---

## Simulation Campaign

### Phase 1: Thermal Sticking Coefficient (No Ions)
| Run | Surface | P41 Energy | Runs | Output |
|-----|---------|------------|------|--------|
| MD-1a | NH₂-rich | 0.1 eV (thermal) | 50 | S_P41, adsorption geometry, dissociation? |
| MD-1b | NH-rich | 0.1 eV | 50 | S_P41 |
| MD-1c | Low NHₓ | 0.1 eV | 50 | S_P41 |
| MD-1d | Si-N-Si | 0.1 eV | 30 | S_P41 (expect ~0) |
| MD-1e | Si≡N | 0.1 eV | 30 | S_P41 (expect ~0) |
| MD-1f | Si-H | 0.1 eV | 30 | S_P41 |

### Phase 2: Ion-Assisted Sticking (PEALD Conditions)
| Run | Surface | Ion Species | Ion Energy | P41 Co-injection | Output |
|-----|---------|-------------|------------|------------------|--------|
| MD-2a | NH₂-rich | N₂⁺/H⁺/N⁺ | 50 eV | Sequential | S_P41(ion), ligand removal |
| MD-2b | Low NHₓ | N₂⁺/H⁺/N⁺ | 50 eV | Sequential | S_P41(ion) |
| MD-2c | Si-H | H⁺ | 30-50 eV | Sequential | Etch yield, S_P41 |

### Phase 3: Physisorption & Multilayer (Si-I Surface)
| Run | Surface | P41 Flux | Output |
|-----|---------|----------|--------|
| MD-3a | Si-I terminated (post-chemisorption) | High (10¹⁷ cm⁻²s⁻¹) | vdW binding energy, residence time, multilayer nucleation |
| MD-3b | Clean SiN | High | Baseline physisorption |

### Phase 4: H Radical Etching (Competes with P41 Adsorption)
| Run | Surface | H Flux | Output |
|-----|---------|--------|--------|
| MD-4a | Si-H | 2×10¹⁷ cm⁻²s⁻¹ | Y_H(Si-H) |
| MD-4b | NHₓ | 2×10¹⁷ cm⁻²s⁻¹ | NHₓ → NHₓ₊₁ conversion, etch yield |

---

## Key Outputs for DSMC/KMC

| Output | How to Extract |
|--------|----------------|
| **S_P41(T, termination)** | N_stuck / N_injected per surface type |
| **S_P41(T, ion assist)** | Compare with/without ion pre-bombardment |
| **E_ads (effective)** | From residence time: τ = τ₀ exp(E_ads/kT) |
| **Physisorption E_d** | SiH₂I₂ on Si-I: binding energy, τ_residence |
| **HI desorption barrier** | Si-I + H* → HI(g) + Si* (NEB or metadynamics) |
| **Film density/stress** | From ion-assisted runs |

---

## LAMMPS Input Template (Key Sections)

```lammps
# ReaxFF Si/N/H/I
pair_style reaxff NULL checkqeq yes
pair_coeff * * ffield.reax.Si_N_H_I Si N H I
fix qeq all qeq/reax 1 0.0 10.0 1.0e-6 reaxff

# Surface slab (read from DFT-optimized data file)
read_data surface_NH2_rich.data

# Groups
group bottom region bottom_layers
group mobile subtract all bottom
group surface region top_5Ang

# Thermostat
fix thermostat bottom temp/rescale 1 723 723 0.1 1.0
fix nve_mobile mobile nve

# P41 Injection (molecular)
molecule p41 molecule_p41.txt
region inject block 0 50 0 50 75 80  # 5nm above surface
fix inject_p41 mobile deposit 1 1000 12345 inject \
    vx 0 vy 0 vz -1 \
    energy 0.1 0.2 0.05 0.5 \
    molecule p41 10 10 10

# Ion Injection (separate runs)
# fix inject_ion ...

# Output
dump traj all custom 1000 dump.md id type x y z vx vy vz c_q
```

---

## White-Box Analogy
> MD 就像**在 723°C 的熱板上拍慢動作電影**：P41 分子飛來撞表面，有時彈走（低 SC），有時卡住並斷鍵（高 SC），有時還沒反應就被離子撞得粉碎（ion assist）。跑幾百次統計出「每種表面黏著機率」，再把這機率表丟給 DSMC/KMC 去算「整條溝槽」。

---

## Execution Plan
1. Validate ReaxFF against DFT: E_ads, E_a for 5 terminations
2. Run Phase 1 (thermal SC) → primary SC table
3. Run Phase 2 (ion assist) → PEALD correction factors
4. Run Phase 3 (physisorption) → parasitic CVD parameters
5. Run Phase 4 (H etch) → competing reaction rates
6. Compile → `md/results/sc_table.json` for DSMC/KMC