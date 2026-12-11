# ============================================================
# LAMMPS input: P41 (SiH2I2) thermal sticking coefficient at 723 K
# Per md/MD_protocol.md Phase 1 (no ions)
# Usage: mpirun -np N lmp -in in.p41_thermal.md -var SURFACE NH2
# ============================================================

# ---------- Units & style ----------
units           metal
atom_style      charge
boundary        p p p
dimension       3

# ---------- Variables ----------
variable        SURFACE index NH2          # NH2 | NH | Si-N-Si | Si-H
variable        DATA_FILE string surface_${SURFACE}.data
variable        P41_MOL string molecule_p41.txt
variable        T target 723.0
variable        DT timestep 0.0005         # 0.5 fs (metal units: ps)
variable        INJECT_INTERVAL 1000       # steps between P41 deposits
variable        TOTAL_STEPS 2000000        # 1 ns @ 0.5 fs
variable        SEED 12345

# ---------- Force field ----------
# ReaxFF for Si/N/H/I. ffield.reax must be obtained from literature
# (e.g. Senftle et al.) and validated against DFT before production.
pair_style      reax/c 10.0
pair_coeff      * * ffield.reax Si N H I

# QEQ (charge equilibration) for ReaxFF
fix             qeq all qeq/reax 1 0.0 10.0 1.0e-6 reaxff

# ---------- Read surface slab (from QE-optimized structure) ----------
read_data       ${DATA_FILE}

# ---------- Groups ----------
group           bottom region bottom_layers
group           mobile subtract all bottom
group           surface_atoms region top_surface

# ---------- Thermostat & dynamics ----------
# Bottom layers held at 723 K (thermal bath), mobile region NVE
fix             thermostat bottom temp/rescale 1 ${T} ${T} 0.1 1.0
fix             nve_mobile mobile nve

# Fix bottom 2 layers (prevent slab drift)
fix             fix_bottom bottom setforce 0.0 0.0 0.0

# ---------- P41 molecule definition ----------
molecule        p41_mol ${P41_MOL}

# Injection region: 5 Angstrom above surface (z direction)
# Assumes surface normal is +z; adjust lo/hi per slab geometry
region          inject_region block 0 50 0 50 75 80 units box

# Deposit one P41 molecule every INJECT_INTERVAL steps
# velocity toward surface (negative z), thermal energy spread
fix             inject_p41 mobile deposit 1 ${INJECT_INTERVAL} ${SEED} inject \
                    vx 0 vy 0 vz -1 \
                    energy 0.1 0.2 0.05 0.5 \
                    molecule p41_mol 10 10 10 \
                    units box

# ---------- Output ----------
thermo          1000
thermo_style    custom step temp etotal pe ke press px py pz

dump            traj all custom 5000 dump/traj_${SURFACE}.lammpstrj id type x y z vx vy vz charge
dump_modify     traj sort id

# ---------- Run ----------
timestep        ${DT}
run             ${TOTAL_STEPS}

# ---------- Post-run: compute sticking coefficient ----------
# (Done offline in Python: count stuck P41 vs total injected from traj)
