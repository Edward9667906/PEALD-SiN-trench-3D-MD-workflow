# CCP Plasma Uniformity Study for PEALD SiN (SiH₂I₂/N₂‑H₂ plasma)

## Agreed Parameters from Grill‑Me Interview

### Goal
- Understand H₂ and fluid field effect (velocity, thermal, concentration boundary layer) during PEALD precursor dose and RF on‑stage.
- Impact on SiN uniformity → global Vt uniformity minimized.
- Offline U% 3σ < 3%, inline sidewall thickness < 3%.
- Offline characterized by ellipsometry (F1), inline by TEM.

### Key Parameters
- **Primary**: H₂ flow rate, electrode gap, pressure, RF power, time, temperature.
- **Secondary**: N₂/H₂ ratio (affects GPC and dry‑HF WER).

### Success Metrics
- Offline thickness uniformity (3σ) < 3% across wafer.
- Inline sidewall thickness variation < 3% (TEM).
- Inline thickness standard deviation ≤ 1% across 200 mm wafer.
- Offline/inline thickness difference ≤ 2 nm edge vs. center.

### Modeling Approach (Validated)
1. **DSMC** for low‑pressure plasma transport (transitional regime, Kn ≈ 0.001‑0.01).
   - Cell size ≤ λ/3 → **0.003 mm** (based on λ ≈ 0.009 mm at 22 Torr, 450 °C).
   - Time step ≤ τ/10 → **0.33 ns** (τ ≈ 3.3 ns).
   - Particles per cell → **50** per species for <5 % flux uncertainty.
   - Output: species fluxes (SiH₂I₂, NHₓ, H₂, etc.) and energy‑angle distributions.

2. **DFT** for surface energetics.
   - Compute adsorption energies and activation barriers for SiH₂I₂ and NHₓ on terminations: Si‑H, N‑H, N‑H₂, Si‑N‑Si, Si≡N.
   - Provide sticking probabilities Sᵢ(E) and reaction rates.

3. **KMC** for surface evolution.
   - Lattice: hexagonal SiN(001) with two‑basis (Si, N) sites.
   - Events:
     1. SiH₂I₂ adsorption on termination‑dependent sites (DFT‑derived Sᵢ).
     2. H‑abstraction by NH/NH₂ to form Si‑H/N‑H.
     3. N‑H formation via NH + N‑site.
     4. Si‑N bond formation via Si‑adatom + N‑site.
     5. Desorption of H₂ and HI (Arrhenius from DFT).
     6. Surface diffusion of Si and N adatoms (DFT barriers).
   - Coupling: DSMC flux Φ and f(E,θ) → site‑specific adsorption rate kₐ,ᵢ = Sᵢ(E)·Φ·⟨f(E,θ)⟩.
   - Surface reactions use analogous flux‑scaled rates from DFT barriers.

### Validation Plan
- GPC vs. H₂ flow (ellipsometry) → error ≤ 10 %.
- Offline thickness uniformity (3σ) ≤ 3%.
- Inline sidewall thickness variation (TEM) ≤ 3%.
- FTIR N‑H/Si‑H peak ratio within ±0.1 of experiment.

### Next Steps
- Implement DSMC simulation (e.g., using dsmcFoam or custom code) with above cell size, time step, particle count.
- Perform DFT calculations (VASP/Quantum ESPRESSO) for the listed terminations.
- Build KMC lattice (e.g., using kmos or custom) and couple DSMC fluxes.
- Run parametric sweep over H₂ flow (10‑200 sccm) and compare to experimental metrics.

## Artifacts Generated
- `dsmc_setup.py`: Python script that computes mean free path, Knudsen number, recommended DSMC cell size, time step, and example surface‑rate constants.
  - Output (see below).

```
Number density n = 2.938e+23 m^-3
Mean free path λ = 0.009 mm
Knudsen number Kn = 0.001
Recommended DSMC cell size = 0.003 mm
Mean collision time τ = 3.306 ns
Recommended DSMC time step = 0.331 ns
Target simulated particles per cell per species = 50
Example adsorption rate constant k = 4.038e+11 s^-1 (Ea=0.2 eV)
Impinging flux Φ = 2.024e+26 m^-2 s^-1
Adsorption rate per site (S=0.5) = 1.012e+26 m^-2 s^-1
```