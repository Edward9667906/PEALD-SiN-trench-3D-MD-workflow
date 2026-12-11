#!/usr/bin/env python3
"""
Build Si3N4 slab models with four surface terminations (NH2, NH, Si-N-Si, Si-H)
and place SiH2I2 (P41) molecules above the surface in multiple initial orientations.

Per AGENTS.md:
- Exactly four termination types: NH2, NH, Si-N-Si, Si-H. Si≡N is excluded.
- Bulk cell read from dft/inputs/Si3N4.cif (real beta-Si3N4, a=b=7.6045 Å, c=2.9052 Å, γ=120°).
- Slab cut along (001) with vacuum; termination groups added to top-surface Si atoms.
- Output: one .xyz per (termination, orientation) under dft/inputs/surfaces/,
  plus a Quantum ESPRESSO pw.x input template per file.

Usage:
    python scripts/build_surface.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

from ase import Atoms
from ase.io import read, write
from ase.build import surface

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------
CIF_PATH = Path("dft/inputs/Si3N4.cif")
OUT_DIR = Path("dft/inputs/surfaces")
OUT_DIR.mkdir(parents=True, exist_ok=True)

SLAB_MILLER = (0, 0, 1)      # cut along (001)
SLAB_LAYERS = 6              # number of bulk unit cells repeated along c
VACUUM_A = 15.0              # Angstrom, vacuum added on top of slab

# SiH2I2 bond geometry (idealized; optimize with QE before production)
SI_H = 1.48  # Angstrom
SI_I = 2.43  # Angstrom

TERMINATIONS = ["NH2", "NH", "Si-N-Si", "Si-H"]

# Number of distinct P41 initial orientations per termination
N_ORIENTATIONS = 6

# Distance from top surface Si to P41 Si (physisorption starting gap)
P41_GAP_A = 4.0


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------------

def rotation_matrix(axis: str, angle_deg: float) -> List[List[float]]:
    """3x3 rotation matrix about x/y/z axis (degrees)."""
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    if axis == "x":
        return [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]
    if axis == "y":
        return [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]
    if axis == "z":
        return [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]
    raise ValueError(axis)


def rotate_points(points: List[Tuple[float, float, float]], mat: List[List[float]]) -> List[Tuple[float, float, float]]:
    out = []
    for x, y, z in points:
        out.append((
            mat[0][0]*x + mat[0][1]*y + mat[0][2]*z,
            mat[1][0]*x + mat[1][1]*y + mat[1][2]*z,
            mat[2][0]*x + mat[2][1]*y + mat[2][2]*z,
        ))
    return out


def build_p41_molecule() -> Atoms:
    """Idealized SiH2I2: Si at origin, two H and two I in tetrahedral arrangement."""
    dirs = [
        (1.0, 1.0, 1.0),
        (1.0, -1.0, -1.0),
        (-1.0, 1.0, -1.0),
        (-1.0, -1.0, 1.0),
    ]
    norm = math.sqrt(3.0)
    dirs = [(x/norm, y/norm, z/norm) for x, y, z in dirs]

    atoms = [("Si", (0.0, 0.0, 0.0))]
    for i, (dx, dy, dz) in enumerate(dirs[:2]):
        atoms.append(("H", (dx*SI_H, dy*SI_H, dz*SI_H)))
    for i, (dx, dy, dz) in enumerate(dirs[2:]):
        atoms.append(("I", (dx*SI_I, dy*SI_I, dz*SI_I)))

    symbols = [a[0] for a in atoms]
    positions = [a[1] for a in atoms]
    return Atoms(symbols=symbols, positions=positions)


def build_real_slab(cif_path: Path, miller: Tuple[int, int, int] = SLAB_MILLER,
                    layers: int = SLAB_LAYERS, vacuum: float = VACUUM_A) -> Atoms:
    """Read beta-Si3N4 bulk CIF and cut a (001) slab with vacuum."""
    bulk = read(str(cif_path))
    slab = surface(bulk, miller, layers, vacuum=vacuum)
    return slab


def apply_termination(slab: Atoms, termination: str) -> Atoms:
    """
    Add termination groups to top-surface Si atoms of the slab.
    Chemistry is idealized; replace with curated surface structures before production DFT.
    """
    symbols = list(slab.get_chemical_symbols())
    positions = slab.get_positions().tolist()
    cell = slab.get_cell()

    zs = slab.get_positions()[:, 2]
    top_z = float(zs.max())
    # Top-surface Si atoms: within 1.0 Å of the highest z
    top_si_indices = [i for i, (sym, z) in enumerate(zip(symbols, zs))
                      if sym == "Si" and abs(float(z) - top_z) < 1.0]

    if not top_si_indices:
        raise ValueError(f"No top-surface Si found for termination '{termination}'")

    for si_idx in top_si_indices:
        sx, sy, sz = positions[si_idx]

        if termination == "Si-H":
            symbols.append("H")
            positions.append((sx, sy, sz + SI_H))

        elif termination == "NH2":
            symbols.append("N")
            positions.append((sx, sy, sz + 1.7))  # Si-N ~1.7 A
            n_idx = len(symbols) - 1
            for dx, dy in ((0.6, 0.0), (-0.3, 0.5)):
                symbols.append("H")
                positions.append((
                    positions[n_idx][0] + dx,
                    positions[n_idx][1] + dy,
                    positions[n_idx][2] + 0.6,
                ))

        elif termination == "NH":
            symbols.append("N")
            positions.append((sx, sy, sz + 1.7))
            symbols.append("H")
            positions.append((sx + 0.6, sy, sz + 1.7 + 0.6))

        elif termination == "Si-N-Si":
            symbols.append("N")
            positions.append((sx, sy, sz + 1.7))
            symbols.append("Si")
            positions.append((sx, sy, sz + 1.7 + 1.7))  # N-Si cap

        else:
            raise ValueError(f"Unknown termination: {termination}")

    return Atoms(symbols=symbols, positions=positions, cell=cell, pbc=(True, True, False))


def generate_orientations(p41: Atoms, n: int = 6) -> List[Atoms]:
    """Generate n distinct initial orientations of P41 (rotation about x and y)."""
    oris = []
    angles = [(0, 0), (90, 0), (0, 90), (90, 90), (45, 45), (180, 45)]
    for i in range(n):
        ax, ay = angles[i % len(angles)]
        mx = rotation_matrix("x", ax)
        my = rotation_matrix("y", ay)
        pos = rotate_points(p41.get_positions().tolist(), mx)
        pos = rotate_points(pos, my)
        oris.append(Atoms(symbols=p41.get_chemical_symbols(), positions=pos))
    return oris


def write_qe_input(template_path: Path, atoms: Atoms, pseudo_dir: str = "./pseudo/"):
    """Write a minimal Quantum ESPRESSO pw.x input file (scf)."""
    symbols = atoms.get_chemical_symbols()
    unique_symbols = sorted(set(symbols))
    positions = atoms.get_positions()
    cell = atoms.get_cell()
    scaled = atoms.get_scaled_positions()  # fractional coordinates for non-orthogonal cell

    lines = []
    lines.append("&control")
    lines.append("    calculation = 'scf'")
    lines.append("    prefix = 'p41_surface'")
    lines.append("    outdir = './tmp/'")
    lines.append(f"    pseudo_dir = '{pseudo_dir}'")
    lines.append("/")
    lines.append("")
    lines.append("&system")
    lines.append("    ibrav = 0")
    lines.append(f"    nat = {len(symbols)}")
    lines.append(f"    ntyp = {len(unique_symbols)}")
    lines.append("    ecutwfc = 50.0")
    lines.append("    ecutrho = 500.0")
    lines.append("/")
    lines.append("")
    lines.append("&electrons")
    lines.append("    mixing_beta = 0.7")
    lines.append("    conv_thr = 1.0d-8")
    lines.append("/")
    lines.append("")
    lines.append("CELL_PARAMETERS angstrom")
    for row in cell:
        lines.append(f"  {row[0]:.10f}  {row[1]:.10f}  {row[2]:.10f}")
    lines.append("")
    lines.append("ATOMIC_SPECIES")
    mass_map = {"Si": 28.085, "N": 14.007, "H": 1.008, "I": 126.90}
    for sym in unique_symbols:
        lines.append(f" {sym}  {mass_map.get(sym, 1.0):.3f}  {sym}.pbe-n-kjpaw_psl.1.0.0.UPF")
    lines.append("")
    lines.append("ATOMIC_POSITIONS crystal")
    for sym, (fx, fy, fz) in zip(symbols, scaled):
        lines.append(f" {sym}  {fx:.8f}  {fy:.8f}  {fz:.8f}")
    lines.append("")
    lines.append("K_POINTS gamma")
    lines.append("")
    template_path.write_text("\n".join(lines))


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    if not CIF_PATH.exists():
        raise FileNotFoundError(f"CIF not found: {CIF_PATH.resolve()}")

    p41 = build_p41_molecule()
    orientations = generate_orientations(p41, N_ORIENTATIONS)

    slab = build_real_slab(CIF_PATH)

    manifest = {
        "cif_path": str(CIF_PATH.resolve()),
        "slab_miller": SLAB_MILLER,
        "slab_layers": SLAB_LAYERS,
        "vacuum_A": VACUUM_A,
        "cell": slab.get_cell().tolist(),
        "terminations": TERMINATIONS,
        "n_orientations": N_ORIENTATIONS,
        "files": [],
    }

    for term in TERMINATIONS:
        term_slab = apply_termination(slab, term)
        zs = term_slab.get_positions()[:, 2]
        surface_z = float(zs.max())

        # Slab center in x-y for placing P41
        slab_pos = term_slab.get_positions()
        center_xy = slab_pos[:, :2].mean(axis=0)

        for i, ori in enumerate(orientations):
            mol_pos = ori.get_positions().copy()
            si_idx = ori.get_chemical_symbols().index("Si")
            si_z = float(mol_pos[si_idx][2])
            mol_center_xy = mol_pos[:, :2].mean(axis=0)

            # Translate: Si of P41 -> surface_z + P41_GAP_A ; center x-y on slab center
            shift_z = surface_z + P41_GAP_A - si_z
            mol_pos[:, 2] += shift_z
            mol_pos[:, 0] += (center_xy[0] - mol_center_xy[0])
            mol_pos[:, 1] += (center_xy[1] - mol_center_xy[1])

            combined = term_slab.copy()
            combined.extend(Atoms(symbols=ori.get_chemical_symbols(), positions=mol_pos))

            fname = f"p41_on_{term.replace('-', '_')}_ori{i+1}.xyz"
            fpath = OUT_DIR / fname
            write(fpath, combined)

            qe_path = fpath.with_suffix(".in")
            write_qe_input(qe_path, combined)

            manifest["files"].append({
                "termination": term,
                "orientation": i + 1,
                "structure": str(fpath),
                "qe_input": str(qe_path),
                "natoms": len(combined),
            })

    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"Generated {len(manifest['files'])} surface+P41 structures in {OUT_DIR}")
    print(f"Manifest written to {manifest_path}")
    print(f"Slab cell: {slab.get_cell().tolist()}")
    print("NOTE: Termination chemistry is idealized. Replace with curated surface structures before production DFT.")


if __name__ == "__main__":
    main()
