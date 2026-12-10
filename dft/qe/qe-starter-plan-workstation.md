# QE starter plan — first converging calculation on a workstation

Goal: DFT and MD simulation with Quantum ESPRESSO and LAMMPS
Target system: SiH2I2 (P41) adsorption on SiN at 450°C, terminations NH2, NH, Si-N-Si, Si-H
Repo: https://github.com/Edward9667906/PEALD-SiN-trench-3D-MD-workflow
Milestone 1: a converging Quantum ESPRESSO calculation on a simple test system, on a workstation

## What "done" means for Milestone 1

- Quantum ESPRESSO runs on the workstation and finishes a self-consistent calculation.
- Total energy is stable to about 1 meV per atom when the cutoff and k-point mesh are increased.
- A geometry optimisation finishes with forces small enough to trust the structure, and the result can be reproduced from the saved input and output.
- The numbers are recorded in one place, so the later SiN slab work starts from a tested setup instead of guessing.

Do not start the full SiN slab, adsorption search, or NEB work until this milestone passes. Those calculations are much larger, and a bad cutoff or pseudopotential choice there is expensive to discover late.

## Workstation — confirmed 2026-12-10

48 CPU cores, 180 GB RAM, Linux. Quantum ESPRESSO 7.5, built with MPI, no GPU required. Company-internal workstation: results cannot be pasted back to Muse, so the step-by-step guide is written for self-checking on that machine.

RAM is not limiting for this work: these systems need a few GB to a few tens of GB, so 180 GB leaves ample headroom. Linux is the native case for QE/MPI, so no compatibility workarounds are expected.

Cores help unevenly, and the estimates below reflect that. Small systems (Si bulk, a Gamma-only molecule) do not parallelise well, so extra cores barely speed them up. Larger slabs do, so the full-slab numbers improve the most. All times are still order-of-magnitude estimates, not promises: actual time depends on clock speed, pseudopotential type, and k-point mesh.

## Test systems, in order

### Test 1 — Silicon bulk (cheapest sanity check)

Why first: 2 atoms, a known lattice constant, and a fast SCF. It proves the install, the pseudopotential, and the basic input work before any surface is involved.

Do:
- Run a single-point SCF at a reasonable starting cutoff and k-point mesh.
- Then vary the wavefunction cutoff in steps and record total energy per atom.
- Then vary the k-point mesh and record total energy per atom.
- Then do a small lattice-constant scan (a few values around the expected value) and find the minimum-energy lattice constant.

Pass when: energy changes by less than about 1 meV per atom between successive cutoff / k-point steps, and the relaxed lattice constant is close to the known value for silicon.

Estimated time on the 48-core workstation: minutes per SCF, and still mostly setup time. A full cutoff and k-point sweep should be well under an hour of compute. Extra cores help little here — a 2-atom cell has too little work to split.

Input file: `test1-si-bulk.in` (plain PBE, ecutwfc 40 Ry, 8x8x8 k-points).

### Test 2 — SiH2I2 molecule in a large cell (the gas-phase reference)

Why second: this is the P41 gas-phase energy that later adsorption energies are measured against (E_ads = E(slab+P41) - E(slab) - E(P41 gas)). Getting it right early avoids redoing every adsorption calculation later.

Do:
- Put one SiH2I2 molecule in a large cubic cell (about 15 Angstrom on a side, Gamma point only) so periodic images do not interact.
- Optimise its geometry and record the total energy, bond lengths, and final forces.
- Check the same cutoff convergence as in Test 1, at least at two cutoffs, because iodine is the heaviest element here and usually sets the cutoff.

Pass when: the geometry optimisation converges, forces are small, and the total energy is stable to about 1 meV per atom on increasing the cutoff.

Estimated time on the 48-core workstation: roughly 1-5 minutes per SCF, and roughly 10-30 minutes for a full geometry optimisation, depending on the starting geometry. Gamma-only, so extra cores help little.

Input file: `test2-sih2i2.in` (PBE-D3(BJ), 15 Angstrom box, Gamma point, ecutwfc 50 Ry). Run only after Test 1 passes.

### Test 3 — Small SiN slab, NH2 termination (first surface)

Why third: this is the first step toward the real system, but kept small on purpose. Start with a smaller cell than the repo's full 3x3 or 4x4 slab, prove convergence, then scale up.

Do:
- Build a thin SiN slab with a vacuum layer of about 15-20 Angstrom, NH2 termination on the top surface, bottom layers fixed as in the repo protocol.
- Run SCF convergence checks again: cutoff, k-point mesh in the plane (for example 3x3x1 as a starting point, then one denser mesh), and vacuum size.
- Optimise only the top layers at first.

Pass when: energy is stable to about 1 meV per atom on cutoff and k-point changes, and the relaxed top layers look chemically sensible (no atoms drifting into the vacuum, no broken bonds that were not intended).

Estimated time on the 48-core workstation: roughly 5-15 minutes per SCF for a 30-50 atom slab, and roughly 1-3 hours for a full relaxation. This is the first step where the extra cores pay off clearly.

## What the full SiN work will cost (so the workstation choice is clear)

These are estimates for the repo's full-size slab, not the starter tests above:

- Full slab, about 80-150 atoms, 3x3x1 k-points: roughly 10-25 minutes per SCF on 48 cores, and roughly 2-5 hours for a full relaxation.
- An NEB barrier calculation is where 48 cores change the picture most: instead of running 5-7 images serially, split the cores across images (for example 6 images x 8 cores each), so wall time is closer to a single image than to 6x. A first NEB pass is then roughly half a day to a day, not several days.
- Practical implication: do the convergence work on the small tests first, start NEB only on the most important reaction (P41 + NH2), and use fewer images for a first pass before refining.

## Setup checklist

- [ ] Quantum ESPRESSO 7.5 installed and pw.x runs (check version, MPI, and that a test SCF finishes).
- [ ] Pseudopotentials chosen and recorded — one consistent set for Si, N, H, and I, from a tested library, with the recommended cutoffs noted.
- [ ] A working folder layout: one folder per test, input and output saved together, with a short note of what was changed in each run.
- [ ] Test 1 (Si bulk) passes the convergence criteria above.
- [ ] Test 2 (SiH2I2 gas) passes, and its total energy is saved as the gas-phase reference.
- [ ] Test 3 (small NH2 SiN slab) passes, and its converged cutoff and k-point mesh are recorded.

## Common failure modes to watch for

- SCF does not converge: usually a mixing or smearing setting, a too-small cutoff, or a bad starting geometry. Fix the input on the small test, not on the large slab.
- Energy keeps drifting with cutoff: the cutoff is too low for the pseudopotential, especially for iodine. Increase it in steps until the energy flattens.
- Slab atoms move unexpectedly: the vacuum is too small, the bottom layers were not fixed, or the starting slab was not a sensible SiN structure. Check the structure before running a long relaxation.
- A job is much slower than estimated: check how many cores it is actually using, and whether it is running in parallel at all. A serial run on a 100-atom slab will look like a hang.

## After Milestone 1

1. Scale the slab to the repo size and repeat the convergence checks once.
2. Molecular adsorption of P41 on NH2, then dissociative adsorption.
3. NEB for the P41 + NH2 dissociation barrier, then the same for NH.
4. Use the resulting adsorption energy and barrier to validate the LAMMPS reactive force field before the first MD sticking run at 723 K.

## Files

- `qe-starter-plan-workstation.md` — this file
- `qe-step-by-step-guide.md` — detailed self-checking guide for Test 1-3
- `test1-si-bulk.in` — Test 1 input
- `test2-sih2i2.in` — Test 2 input, run only after Test 1 passes

Regenerated 2026-12-10 after the original two markdown files were accidentally deleted; Test 1 and Test 2 input files were not deleted.
