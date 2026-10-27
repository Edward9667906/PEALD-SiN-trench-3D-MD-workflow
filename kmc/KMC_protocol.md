# KMC Protocol: P41 Surface Diffusion, Adsorption & Coverage Profile

## Mandatory Framework (AGENTS.md)

### 1. Scale (尺度適用性)
| Parameter | Value | Justification |
|-----------|-------|---------------|
| **Space** | 3D trench lattice from `profile/site_map.json` | Site resolution ~0.3 nm (Si-N bond) |
| **Time** | Seconds per ALD cycle (feed + purge + plasma) | MD/DSMC provide rates; KMC accelerates via BKL |
| **Events** | P41 adsorption, surface diffusion, ligand elimination, H etching, physisorption, desorption | Rates from MD (ν₀ ~ 10¹³ Hz) + DFT barriers |
| **Method** | Lattice KMC (rejection-free BKL/n-fold way) | Amorphous SiN → off-lattice preferred but lattice acceptable |

**Physical Limit**: KMC assumes quasi-equilibrium between events; cannot capture ballistic ion effects (handled by MD). Valid when surface diffusion >> deposition flux (true for thermal ALD; marginal for PEALD with ion assist).

---

### 2. IC (初始條件)
| Component | Specification |
|-----------|---------------|
| **Lattice** | From `profile/site_map.json`: 3D site coordinates, connectivity, initial termination |
| **Site Types** | {empty, NH₂, NH, Si-N-Si, Si-H, Si-I, P41_chem, P41_phys, SiN_film} |
| **Initial Coverage** | From recipe (per `profile/surface_map.json` continuous depth profiles):<br>**high_h2**: NH₂/NH decrease Z=0→150 nm, Si-N-Si constant<br>**medium_low_h2**: NH₂/NH lower than high_h2, Si-N-Si constant higher<br>**high_h2_n2_inhibition**: N₂ inhibition transition Z=0-30 nm, matches high_h2 below 30 nm |
| **Temperature** | 723 K (constant) |

---

### 3. BC (邊界條件)
| Boundary | Condition |
|----------|-----------|
| **Trench Opening (Top)** | **Flux BC** from DSMC: Γ_P41(z, t) — time-dependent during feed |
| **Trench Walls** | Periodic in Y (trench length); reflective in X (sidewalls) |
| **Bottom** | Reflective (no flux through substrate) |
| **Purge/Plasma Phases** | Switch event lists: purge=desorption only; plasma=H/N adsorption + etching + ligand elimination |

---

## Event List & Rates (from MD/DFT)

| Event | Reaction | Rate Expression | Parameters | Source |
|-------|----------|-----------------|------------|--------|
| **P41 Adsorption (chemisorption)** | P41(g) + * → P41_chem* | k_ads = S_P41(term) × Γ_P41(z,t) / N_sites | S_P41: NH₂=0.85, NH=0.6, Si-H=0.0 (physisorption only), Si-N-Si=0.01 | MD |
| **P41 Physisorption** | P41(g) + * → P41_phys* | k_phys = S_phys × Γ_P41 / N_sites | S_phys = 0.4 on Si-I, 0.05 on Si-H, 0.01 elsewhere | MD |
| **Surface Diffusion (NH₂)** | NH₂* + * ↔ * + NH₂* | k_diff = ν₀ exp(-Eₐ/kT) | Eₐ=0.85 eV, ν₀=10¹³ Hz | DFT/MD |
| **Surface Diffusion (NH)** | NH* + * ↔ * + NH* | k_diff = ν₀ exp(-Eₐ/kT) | Eₐ=1.1 eV | DFT/MD |
| **Ligand Elimination** | P41_chem* + 2NH* → SiN_film* + 2HI(g) + H₂(g) | k_rxn = ν₀ exp(-Eₐ/kT) | Eₐ=1.2 eV, **rate-limiting** | DFT |
| **Ligand Elimination (NH)** | P41_chem* + 2NH* → SiN_film* + 2HI(g) + H₂(g) | k_rxn = ν₀ exp(-Eₐ/kT) | Eₐ=1.4 eV | DFT |
| **H Abstraction** | H* + NH* → NH₂* | k = ν₀ exp(-0.5 eV/kT) | Fast | DFT |
| **Etching (H + Si-H)** | H* + Si-H* → H₂(g) + Si* | k_etch = ν₀ exp(-0.7 eV/kT) × Γ_H | Competes with growth | MD |
| **Etching (H + Si-N)** | H* + Si-N* → Si* + NH(g) | k_etch2 = ν₀ exp(-1.5 eV/kT) × Γ_H | Slow | MD |
| **HI Desorption** | HI* → HI(g) + * | k_des = ν₀ exp(-E_des/kT) | E_des=2.1 eV, **slow → I residue** | DFT |
| **Physisorption Desorption** | P41_phys* → P41(g) + Si-I* | k_phys_des = ν₀ exp(-0.3 eV/kT) | Fast at 723K but readsorption | MD |
| **Ion-Enhanced Reaction** | P41_chem* + ion → SiN_film* + ... | k_ion = ν₀ exp(-Eₐ_ion/kT) | Eₐ_ion < Eₐ_thermal | MD |

*Note: * = empty site. SiN_film = incorporated SiN. Si-I = iodine-terminated after ligand elimination.*

---

## KMC Algorithm (BKL) — **ALD Cycle Structure**

```
1. Load site_map.json (3D lattice, connectivity, initial termination)
2. Load flux_profile.json from DSMC (Γ_P41 vs depth, energy, angle)
3. Initialize event list for all sites
4. For each ALD cycle (target: 50-200 cycles for steady-state):
   
   a. FEED PHASE (t_feed = 0.3-1.5 s):
      - Enable: P41 adsorption events at ALL exposed sites
        Rate = S_P41(term) × Γ_P41(z) / N_sites
      - Enable: P41 physisorption on Si-I sites
      - Run KMC until t = t_feed OR saturation (no available chemisorption sites)
   
   b. PURGE PHASE (t_purge = 2-5 s):
      - Disable: all gas adsorption events
      - Enable: physisorption desorption (P41_phys* → P41(g))
      - Enable: HI desorption (slow)
      - Run KMC for t_purge
   
   c. PLASMA PHASE (t_plasma = 1-5 s, N₂/H₂ plasma):
      - Enable: H adsorption (Γ_H from DSMC/plasma model)
      - Enable: N adsorption (Γ_N from DSMC)
      - Enable: Ligand elimination (P41_chem* + 2NH* → SiN_film*)
      - Enable: H abstraction (H* + NH* → NH₂*)
      - Enable: Etching (H* + Si-H* → H₂ + Si*)
      - Enable: HI desorption
      - Enable: Ion-enhanced reactions (if ion flux > 0)
      - Run KMC for t_plasma
   
   d. POST-PLASMA PURGE (t_purge = 2-5 s):
      - Disable: gas adsorption, plasma reactions
      - Enable: desorption events
      - Run KMC
   
5. After each cycle: record coverage(z) for all species
6. Output: coverage profiles, film thickness(z), conformality, I residue, pinch-off detection
```

---

## Key Outputs for Process Optimization

1. **Coverage vs Depth (per cycle)**: θ_P41_chem(z), θ_P41_phys(z), θ_SiN_film(z), θ_NHₓ(z), θ_SiI(z)
2. **Conformality**: CF = thickness(bottom) / thickness(top) vs cycle number
3. **Pinch-off Detection**: Top corner coverage > 0.9 ML → neck closure prediction
4. **Recipe Comparison**: 
   - Depo only vs N₂ inhibition (high_h2 vs high_h2_n2_inhibition)
   - Feed time sweep (0.3, 0.9, 1.5 s)
   - Pressure sweep (10, 15, 22 Torr)
5. **I Residue Profile**: θ_SiI(z) vs cycle → film quality
6. **Optimal N₂ Inhibition Dose**: Minimum inhibition to achieve CF > 0.9

---

## Validation Against Physics

| Phenomenon | KMC Must Capture | Check |
|------------|------------------|-------|
| Flux depletion (high NHₓ top) | Top saturates fast, bottom starved | θ_P41_chem(top) >> θ_P41_chem(bottom) at short feed |
| N₂ inhibition benefit | Flat NHₓ → uniform SC → deeper penetration | CF(DepoOnly) < CF(N2Inhib) at same feed time |
| Parasitic CVD (physisorption) | Si-I sites accumulate P41_phys → extra top growth | θ_P41_phys(top) > 0 after multiple cycles |
| Pinch-off | Top corner coverage → geometric closure | Detect when opening CD < 2 nm |

---

## White-Box Analogy
> KMC 就像**玩俄羅斯方塊，但方塊是 P41 分子、規則是表面化學、時間快轉 10¹² 倍**。MD 算出 P41 在 NH₂/NH/Si-H 上「落下並卡住」的機率，DSMC 算出「每秒丟幾個 P41 進溝槽、在哪個深度」。KMC 就用這些數字，快速模擬幾百個 ALD 循環，直接預測「底部覆蓋率會不會比頂部低、幾個循環會 pinch-off」——這就是良率的關鍵。

---

## Execution Plan
1. Parse `profile/site_map.json` → 3D lattice with termination tags
2. Parse `dsmc/results/flux_profile.json` → Γ_P41(z) interpolation
3. Implement event classes with rates from MD/DFT tables
4. Run baseline: Depo only, 0.9s feed, 200 cycles
5. Run variant: N₂ inhibition (high_h2_n2_inhibition), 0.9s feed, 200 cycles
6. Sweep feed time (0.3, 0.9, 1.5s) for both recipes
7. Output coverage profiles → `kmc/results/coverage_vs_depth_cycle{N}.csv`
8. Generate conformality plot → `kmc/results/conformality_vs_cycle.png`
