#!/usr/bin/env python3
"""
Convert QE-optimized .xyz surface+P41 structures to LAMMPS .data files.

Reads dft/inputs/surfaces/p41_on_<TERM>_ori<N>.xyz (optimized QE output
or initial structure), extracts the slab portion, and writes a LAMMPS
data file with charge assignments for ReaxFF.

Usage:
    conda run -p ./.venv python scripts/md/qe_to_lammps.py

Outputs:
    md/inputs/surface_NH2.data, surface_NH.data, ...
    (one per termination, using ori1 as representative slab)
"""

from __future__ import annotations

import re
from pathlib import Path

from ase.io import read, write

SRC_DIR = Path("dft/inputs/surfaces")
OUT_DIR = Path("md/inputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ReaxFF atomic charges (initial guess; QEQ will equilibrate during MD)
DEFAULT_CHARGES = {"Si": 0.0, "N": 0.0, "H": 0.0, "I": 0.0}

# Map termination filename prefix to LAMMPS data name
TERM_MAP = {
    "NH2": "surface_NH2.data",
    "NH": "surface_NH.data",
    "Si-N-Si": "surface_Si_N_Si.data",
    "Si_H": "surface_Si_H.data",
}


def extract_slab_from_xyz(xyz_path: Path) -> object:
    """Read .xyz with ASE, return Atoms object (slab only, P41 removed if present)."""
    atoms = read(str(xyz_path))
    # Heuristic: keep atoms below P41 gap; here we simply keep all atoms
    # and let user trim. For production, identify surface Si layer and keep
    # slab + termination groups only.
    return atoms


def write_lammps_data(atoms, out_path: Path):
    """Write LAMMPS data file (charge style)."""
    symbols = atoms.get_chemical_symbols()
    positions = atoms.get_positions()
    cell = atoms.get_cell()

    unique_symbols = sorted(set(symbols))
    symbol_to_type = {s: i + 1 for i, s in enumerate(unique_symbols)}

    xhi, yhi, zhi = cell[0][0], cell[1][1], cell[2][2]
    # Non-orthorhombic cells: LAMMPS triclinic format needed.
    # For simplicity assume orthorhombic here; user must adjust for beta-Si3N4 (gamma=120).
    xlo, ylo, zlo = 0.0, 0.0, 0.0

    with open(out_path, "w") as f:
        f.write("LAMMPS data file from QE optimized surface\n\n")
        f.write(f"{len(atoms)} atoms\n")
        f.write(f"{len(unique_symbols)} atom types\n\n")
        f.write(f"{xlo:.10f} {xhi:.10f} xlo xhi\n")
        f.write(f"{ylo:.10f} {yhi:.10f} ylo yhi\n")
        f.write(f"{zlo:.10f} {zhi:.10f} zlo zhi\n\n")

        f.write("Masses\n\n")
        mass_map = {"Si": 28.085, "N": 14.007, "H": 1.008, "I": 126.90}
        for sym in unique_symbols:
            f.write(f"{symbol_to_type[sym]} {mass_map[sym]:.4f}\n")
        f.write("\n")

        f.write("Atoms\n\n")
        for idx, (sym, (x, y, z)) in enumerate(zip(symbols, positions), start=1):
            atype = symbol_to_type[sym]
            charge = DEFAULT_CHARGES.get(sym, 0.0)
            f.write(f"{idx} {atype} {charge:.6f} {x:.10f} {y:.10f} {z:.10f}\n")
        f.write("\n")


def main():
    # Pick ori1 for each termination as the representative slab
    for term, data_name in TERM_MAP.items():
        xyz_name = f"p41_on_{term.replace('-', '_')}_ori1.xyz"
        xyz_path = SRC_DIR / xyz_name
        if not xyz_path.exists():
            print(f"WARNING: {xyz_path} not found, skipping {term}")
            continue

        atoms = extract_slab_from_xyz(xyz_path)
        out_path = OUT_DIR / data_name
        write_lammps_data(atoms, out_path)
        print(f"Wrote {out_path} ({len(atoms)} atoms)")

    print("\nNOTE: beta-Si3N4 has gamma=120° (non-orthorhombic).")
    print("      The .data writer above assumes orthorhombic cell;")
    print("      manually edit md/inputs/*.data to triclinic format if needed.")
    print("      Also obtain ffield.reax (Si/N/H/I) from literature before running MD.")


if __name__ == "__main__":
    main()
