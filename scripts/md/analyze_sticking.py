#!/usr/bin/env python3
"""
Analyze LAMMPS dump trajectories to compute P41 Sticking Coefficient (SC).

Reads md/dump/traj_<TERM>.lammpstrj files, tracks injected P41 molecules,
and determines whether each stuck to the surface (P41 Si atom within cutoff
of surface atoms).

Outputs:
    md/results/sc_table.json  -> per-termination SC for DSMC/KMC
    md/results/sc_table.csv
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

DUMP_DIR = Path("md/dump")
OUT_DIR = Path("md/results")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# P41 atom types in LAMMPS (from md/inputs/molecule_p41.txt):
#   1 = Si, 2 = H, 3 = H, 4 = I, 5 = I
P41_SI_TYPE = 1
P41_TYPES = {1, 2, 3, 4, 5}

# Distance cutoff for "stuck" (P41 Si to surface Si/N, approx bond length)
STUCK_CUTOFF_A = 2.8  # Angstrom

TERMINATIONS = ["NH2", "NH", "Si-N-Si", "Si-H"]


def parse_dump(dump_path: Path) -> List[Dict]:
    """Parse a LAMMPS custom dump into list of frames.

    Each frame:
        {
          'step': int,
          'natoms': int,
          'box': [[xlo,xhi],[ylo,yhi],[zlo,zhi]],
          'atoms': [(id, type, x, y, z, charge), ...]
        }
    """
    frames: List[Dict] = []
    with open(dump_path, "r") as f:
        content = f.read()

    # Split by ITEM: TIMESTEP
    blocks = re.split(r"ITEM:\s*TIMESTEP", content)[1:]
    for block in blocks:
        lines = block.strip().split("\n")
        if not lines:
            continue

        # --- step ---
        try:
            step = int(lines[0].strip())
        except ValueError:
            continue

        # --- scan headers ---
        natoms = None
        box = None
        atom_lines_start = None

        for i, line in enumerate(lines):
            if line.startswith("ITEM: NUMBER OF ATOMS"):
                natoms = int(lines[i + 1].strip())
            elif line.startswith("ITEM: BOX BOUNDS"):
                box = []
                for j in range(3):
                    lo, hi = map(float, lines[i + 1 + j].split())
                    box.append([lo, hi])
            elif line.startswith("ITEM: ATOMS"):
                atom_lines_start = i + 1
                break

        if natoms is None or box is None or atom_lines_start is None:
            continue

        # --- read atoms ---
        atoms = []
        for j in range(atom_lines_start, atom_lines_start + natoms):
            if j >= len(lines):
                break
            parts = lines[j].split()
            if len(parts) < 6:
                continue
            atom_id = int(parts[0])
            atype = int(parts[1])
            x, y, z = float(parts[2]), float(parts[3]), float(parts[4])
            charge = float(parts[5]) if len(parts) > 5 else 0.0
            atoms.append((atom_id, atype, x, y, z, charge))

        frames.append(
            {
                "step": step,
                "natoms": natoms,
                "box": box,
                "atoms": atoms,
            }
        )

    return frames


def compute_sticking(frames: List[Dict]) -> Tuple[int, int, List[dict]]:
    """Heuristic sticking analysis.

    Returns (n_stuck, n_injected, events).

    Method (first pass):
      - n_injected: number of unique P41 Si atom IDs observed across all frames
                    (proxy for number of deposited molecules).
      - n_stuck:    P41 Si atoms within STUCK_CUTOFF_A of any non-P41 surface
                    atom in the FINAL frame.
    """
    n_injected = 0
    n_stuck = 0
    events: List[dict] = []

    if not frames:
        return 0, 0, events

    # Collect all unique P41 Si IDs ever seen (injection count proxy)
    all_p41_si_ids = set()
    for frame in frames:
        for (aid, atype, _x, _y, _z, _q) in frame["atoms"]:
            if atype == P41_SI_TYPE:
                all_p41_si_ids.add(aid)
    n_injected = len(all_p41_si_ids)

    # Surface atoms in final frame = everything that is NOT a P41 type
    last_frame = frames[-1]
    surface_atoms = [
        (x, y, z)
        for (aid, atype, x, y, z, q) in last_frame["atoms"]
        if atype not in P41_TYPES
    ]

    p41_si_in_last = [
        (aid, x, y, z)
        for (aid, atype, x, y, z, q) in last_frame["atoms"]
        if atype == P41_SI_TYPE
    ]

    for (aid, x, y, z) in p41_si_in_last:
        if surface_atoms:
            min_dist = min(
                ((x - sx) ** 2 + (y - sy) ** 2 + (z - sz) ** 2) ** 0.5
                for (sx, sy, sz) in surface_atoms
            )
        else:
            min_dist = float("inf")

        stuck = min_dist < STUCK_CUTOFF_A
        if stuck:
            n_stuck += 1

        events.append(
            {
                "atom_id": aid,
                "x": round(x, 4),
                "y": round(y, 4),
                "z": round(z, 4),
                "dist_to_surface_A": round(min_dist, 4),
                "stuck": stuck,
            }
        )

    return n_stuck, n_injected, events


def main() -> None:
    results: Dict[str, dict] = {}

    for term in TERMINATIONS:
        dump_files = (
            list(DUMP_DIR.glob(f"traj_{term}*.lammpstrj"))
            + list(DUMP_DIR.glob(f"traj_ion_{term}*.lammpstrj"))
        )

        if not dump_files:
            print(f"WARNING: No dump files found for termination '{term}' in {DUMP_DIR}")
            results[term] = {
                "n_stuck": 0,
                "n_injected": 0,
                "SC": None,
                "cutoff_A": STUCK_CUTOFF_A,
                "note": "no dump files",
            }
            continue

        dump_path = dump_files[0]
        print(f"Analyzing {dump_path} for termination {term}")
        frames = parse_dump(dump_path)
        n_stuck, n_injected, events = compute_sticking(frames)

        sc = (n_stuck / n_injected) if n_injected > 0 else None

        results[term] = {
            "dump_file": str(dump_path),
            "n_frames": len(frames),
            "n_stuck": n_stuck,
            "n_injected": n_injected,
            "SC": round(sc, 6) if sc is not None else None,
            "cutoff_A": STUCK_CUTOFF_A,
            "events_sample": events[:10],
        }
        if sc is not None:
            print(f"  {term}: SC = {sc:.4f} ({n_stuck}/{n_injected})")
        else:
            print(f"  {term}: no injected P41 detected")

    # --- Write JSON ---
    out_json = OUT_DIR / "sc_table.json"
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)

    # --- Write CSV ---
    out_csv = OUT_DIR / "sc_table.csv"
    with open(out_csv, "w") as f:
        f.write("termination,n_stuck,n_injected,SC,cutoff_A\n")
        for term, r in results.items():
            f.write(f"{term},{r['n_stuck']},{r['n_injected']},{r['SC']},{r['cutoff_A']}\n")

    print(f"\nResults written to {out_json} and {out_csv}")
    print(
        "\nNOTE: This is a first-pass heuristic. For production, track each injected "
        "P41 molecule across time and require sustained contact "
        "(>MIN_STUCK_FRAMES) before counting as stuck."
    )


if __name__ == "__main__":
    main()
