# DSMC Protocol: P41 Knudsen Diffusion in AR 5-10 Trench

## Mandatory Framework (AGENTS.md)

### 1. Scale (尺度適用性)
| Parameter | Value | Justification |
|-----------|-------|---------------|
| **Space** | 3D trench: 15 nm opening CD, 150 nm depth, 100-200 nm bottom width | Full 3D geometry from `profile/` |
| **Knudsen Number** | Kn = λ/CD ≈ 100 nm / 15 nm ≈ **6.7 >> 1** | Free molecular flow, continuum NS invalid |
| **Time** | µs–ms per molecule transit | Matches residence time; MD provides SC |
| **Pressure** | 10-22 Torr (1.3-2.9 kPa) | Reactor condition |
| **Neutral Density nₙ** | 1.5-3.5×10²³ m⁻³ | P/kT at 450°C |
| **Species** | **P41 (SiH₂I₂)** primary; N₂, H₂ background | N/H radicals handled via surface BC from MD |
| **Method** | DSMC (Bird NTC) with Majorant Frequency | Standard for Kn > 0.1 |
| **Δt** | 0.1-1 ns | ≪ τ_coll (heavy species) |
| **Grid Δx** | 2-5 nm | < λ_mfp, resolves trench geometry |

**Physical Limit**: DSMC statistically converges flux distributions. **Cannot** resolve sub-nm surface reactions → uses SC from MD as BC. Electrons NOT simulated (fluid model).

---

### 2. IC (初始條件)
| Component | Specification |
|-----------|---------------|
| **Domain** | Trench volume + 200 nm above opening (inlet development) |
| **Initial Gas** | Steady N₂/H₂ background (90/10 or per recipe) at 20 Torr, 723 K wall |
| **Surface State** | Spatially varying termination from `profile/surface_map.json`:<br>- Continuous NH₂/NH/Si-H/Si-N-Si depth profiles per case (high_h2, medium_low_h2, high_h2_n2_inhibition)<br>- Case 3: N₂ inhibition transition at Z=0-30 nm |
| **Temperature** | Wall: 723 K; Gas inlet: 423 K (showerhead) |

---

### 3. BC (邊界條件)

| Boundary | Condition | Parameters |
|----------|-----------|------------|
| **Top Inlet (Z=350 nm)** | **Inflow** – Maxwellian flux | - P41 mole fraction: 0.005-0.02 (from flow rate)<br>- Total pressure: 10-22 Torr<br>- Gas temp: 423 K<br>- Bulk velocity: slight downward drift |
| **Trench Walls** | **Diffuse Reflection + Surface Reaction** | - Thermal Accommodation: α=1.0<br>- **Sticking Coefficient (from MD)**:<br>  S_P41(NH₂) = f(T, coverage) — **high** (chemisorption)<br>  S_P41(NH) = f(T, coverage) — **medium** (chemisorption)<br>  S_P41(Si-H) = f(T, coverage) — **low** (physisorption only, no reaction)<br>  S_P41(Si-N-Si) ≈ 0.01 — **near zero** (physisorption only)<br>- **Coverage-dependent**: S decreases as sites fill (Langmuir) |
| **Trench Bottom** | Same as walls | Distinct termination map |
| **Side Boundaries (X,Y)** | **Periodic** (trench array) | Symmetry: simulate half-trench (X≥0) |
| **Outlet (Z=-50 nm)** | **Vacuum Pump** (open) | Absorbing boundary; tracks pumped P41 for mass balance |

---

## Surface Reaction Model (from MD)

### Sticking Coefficient Function
```
S_P41(termination, θ_local) = S₀(termination) × (1 - θ_local/θ_sat)
```
| Termination | S₀ (from MD) | θ_sat (ML) | Notes |
|-------------|--------------|------------|-------|
| NH₂ | 0.85 | 1.0 | Chemisorption, dissociative |
| NH | 0.60 | 1.0 | Chemisorption, dissociative |
| Si-H | 0.05 | 0.1 | Physisorption only |
| Si-N-Si | 0.01 | 0.1 | Physisorption only |

### Reaction Probability (upon sticking)
| Surface | Reaction | Probability | Products |
|---------|----------|-------------|----------|
| NH₂ | P41 + 2NH₂ → SiN₂ + 2HI + H₂ | 0.8 | Incorporated SiN, gas HI/H₂ |
| NH | P41 + 2NH → SiN₂ + 2HI + H₂ | 0.6 | Incorporated SiN, gas HI/H₂ |
| Si-H | P41 + Si-H → physisorbed P41* (no reaction) | 0.0 | Physisorbed, desorbs | No incorporation |
| Si-I | P41 + Si-I → physisorbed layer | 0.4 | **Parasitic CVD** (vdW) |

---

## Statistical Weights (F_N) for Multi-Species

| Species | Real Density (m⁻³) | Target N_c/cell | F_N |
|---------|-------------------|-----------------|-----|
| N₂, H₂ (background) | 3×10²³ | 30 | 1×10²² |
| P41 (SiH₂I₂) | 1-5×10²¹ | 30 | 3×10¹⁹ |
| N, H radicals | 1×10²¹ | 30 | 3×10¹⁹ |
| Ions | 1×10¹⁶ | 30 | 3×10¹⁴ |

---

## Knudsen Diffusion Validation

### Analytical Benchmark (1D, steady-state)
```
D_K = (d_pore/3) × v̄,  v̄ = √(8kT/πm)
Flux(z) = Flux₀ × exp(-z/L_decay)
L_decay = √(D_K × τ_surface),  τ_surface = 1/(S × v̄/4)
```
- For NH₂ (S=0.85): L_decay ~ 20 nm → severe depletion
- For Si-H (S=0.15): L_decay ~ 50 nm → deeper penetration
- For inhibited (low NHₓ): L_decay > 150 nm → full penetration

### DSMC Must Reproduce
| Metric | Target |
|--------|--------|
| Flux at bottom / Flux at top | Depo only: 0.05-0.1; N₂ inhib: 0.5-0.8 |
| P41 residence time in trench | ~1-10 µs |
| Wall collision count per molecule | ~10-50 (AR=10) |

---

## Coupling Interface

```
MD → DSMC:  S₀(termination), θ_sat, reaction probabilities, physisorption params
DSMC → KMC:  Flux_P41(z, E, θ), energy distribution, angular distribution
```

### DSMC Output for KMC (per depth bin, 5 nm resolution)
```json
{
  "depth_bins": [0, 5, 10, ..., 150],  // nm from top
  "flux_P41": [1.2e16, 8.5e15, ..., 2.1e14],  // cm-2s-1
  "energy_dist": [...],  // histogram
  "angular_dist": [...],  // cosine^N fit
  "surface_termination": ["NH2", "NH2", "NH", "Si-N-Si", ...]
}
```

---

## White-Box Analogy
> DSMC 就像**在奈米溝槽裡放風箱吹氣球**：P41 分子太稀少（Kn>>1），不能像水管流水那樣用壓力梯度推。必須一顆顆分子丟進去，看它們像亂撞的台球一樣撞牆壁、黏在 NH₂ 表面、在 Si-N-Si 上滑過去、或被抽走。統計出「有多少比例真的進到底部、黏在哪裡」→ 這就是 **coverage profile 的關鍵**。

> **關鍵修正**：中性氣體密度是 10²³ 級（不是 10¹⁶）。電子碰撞最快但**別用 DSMC 追電子**——用流體模型給背景氣體，DSMC 專算 P41 重粒子，Δt=1ns。

---

## Execution Plan
1. Build 3D trench mesh from `profile/trench.stl`
2. Map surface termination from `profile/surface_map.json`
3. Implement coverage-dependent SC boundary condition
4. Run baseline: Depo only (high NHₓ gradient)
5. Run variant: N₂ inhibition (flat low NHₓ)
6. Sweep: Pressure (10, 15, 22 Torr), P41 flow, feed time
7. Output flux/energy/angular profiles → `dsmc/results/flux_profile.json` for KMC
