# ============================================================
# LAMMPS input: P41 + ion-assisted sticking at 723 K
# Per md/MD_protocol.md Phase 2 (ion assist)
# Usage: mpirun -np N lmp -in in.p41_ion.md -var SURFACE NH2 -var ION N2+
# ============================================================

units           metal
atom_style      charge
boundary        p p p
dimension       3

# ---------- Variables ----------
variable        SURFACE index NH2
variable        ION index N2+            # N2+ | H+ | N+
variable        DATA_FILE string surface_${SURFACE}.data
variable        P41_MOL string molecule_p41.txt
variable        T target 723.0
variable        DT timestep 0.0005
variable        TOTAL_STEPS 2000000
variable        SEED 12345

# Ion energy (eV) -> velocity in metal units
# E = 0.5 * m * v^2 ; metal units: mass=amu, velocity=A/ps, energy=eV
# conversion: 1 eV = 96.485 kJ/mol; v(A/ps) = sqrt(2*E*1000/(m*NA)) * 1e13 ...
# Simplified: set ion velocity directly below per species
variable        ION_ENERGY equal 50.0

# ---------- Force field ----------
pair_style      reax/c 10.0
pair_coeff      * * ffield.reax Si N H I

fix             qeq all qeq/reax 1 0.0 10.0 1.0e-6 reaxff

# ---------- Read surface ----------
read_data       ${DATA_FILE}

# ---------- Groups ----------
group           bottom region bottom_layers
group           mobile subtract all bottom

# ---------- Thermostat ----------
fix             thermostat bottom temp/rescale 1 ${T} ${T} 0.1 1.0
fix             nve_mobile mobile nve
fix             fix_bottom bottom setforce 0.0 0.0 0.0

# ---------- Molecules ----------
molecule        p41_mol ${P41_MOL}

# ---------- Regions ----------
region          inject_region block 0 50 0 50 75 80 units box

# ---------- P41 injection (thermal, pre-deposited or continuous) ----------
fix             inject_p41 mobile deposit 1 2000 ${SEED} inject \
                    vx 0 vy 0 vz -0.5 \
                    energy 0.1 0.2 0.05 0.5 \
                    molecule p41_mol 10 10 10 \
                    units box

# ---------- Ion injection (separate fix, sequential with P41) ----------
# Ion velocity set to match ION_ENERGY (50 eV typical)
# N2+ mass ~28 amu; H+ ~1 amu; N+ ~14 amu
# Adjust vz per ion species to achieve target energy
variable        ION_VZ equal -2.0          # placeholder; calibrate per species

fix             inject_ion mobile deposit 1 4000 ${SEED} inject \
                    vx 0 vy 0 vz ${ION_VZ} \
                    energy 0 0 0 0 \
                    units box

# Note: For ionic species, ensure charge is set in molecule file or via set command
# Example: group ion type N ; set group ion charge +/-1

# ---------- Output ----------
thermo          1000
thermo_style    custom step temp etotal pe ke

dump            traj all custom 5000 dump/traj_ion_${SURFACE}_${ION}.lammpstrj id type x y z charge

timestep        ${DT}
run             ${TOTAL_STEPS}
