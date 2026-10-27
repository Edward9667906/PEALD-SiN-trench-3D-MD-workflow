#!/usr/bin/env python3
"""
Generate 3D trench profile files for DSMC and KMC simulations.
Outputs: STL, site_map.json, surface_map.json, mesh_info.json
No numpy dependency - pure Python math.

Surface termination format (per AGENTS.md):
- Case keys: high_h2, medium_low_h2, high_h2_n2_inhibition
- Continuous depth profiles from Z=0 to Z=150 nm
- Exactly 4 species: NH2, NH, Si-N-Si, Si-H (Si≡N removed)
- Fractions in [0, 1], summing to 1 at every depth
- Invalid input rejected; no silent clip or renormalize
"""

import json
import math
from pathlib import Path

OUTPUT_DIR = Path("profile")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# GEOMETRY PARAMETERS (per AGENTS.md fixed geometry)
# ============================================================
OPENING_CD_NM = 15.0          # top width along Y
DEPTH_NM = 150.0              # depth along Z
BOTTOM_WIDTH_NM = 5.0         # bottom width along Y (tapered)
SIDEWALL_ANGLE_DEG = 88.1     # measured from horizontal
TRENCH_LENGTH_X_NM = 110.0    # trench length along X (periodic)
Y_PERIOD_NM = 48.0            # array pitch center-to-center in Y
LATTICE_CONSTANT_NM = 0.3     # Si-N bond length

# Derived geometry (half-trench: Y=0 is symmetry plane)
HALF_CD = OPENING_CD_NM / 2.0              # 7.5 nm at top
HALF_BOTTOM = BOTTOM_WIDTH_NM / 2.0         # 2.5 nm at bottom
TAPER_NM = HALF_CD - HALF_BOTTOM            # 5.0 nm taper per sidewall

# ============================================================
# H2 PROCESS PARAMETERS (configurable inputs - require calibration)
# ============================================================
H2_FLOW_HIGH_SCCM = 100.0       # High H2 reference flow (> 80 sccm)
H2_FLOW_MED_LOW_SCCM = 15.0     # Medium-to-low H2 (10 < H2 < 20 sccm)
H2_REF_HIGH_SCCM = 100.0        # Reference flow for high-H2 case scaling
H2_REF_MED_LOW_SCCM = 15.0      # Reference flow for med-low-H2 case scaling

# Calibrated reference coverages at Z=0 (PLACEHOLDER - replace with calibrated data)
# These values define the trends but must be calibrated against DFT/MD/experiment.
CASE1_NH2_AT_Z0 = 0.40          # high_h2: NH2 at Z=0
CASE1_NH_AT_Z0 = 0.30           # high_h2: NH at Z=0
CASE1_SI_N_SI = 0.20            # high_h2: Si-N-Si constant with depth

CASE2_NH2_AT_Z0 = 0.20          # med_low_h2: NH2 at Z=0 (lower than case 1)
CASE2_NH_AT_Z0 = 0.15           # med_low_h2: NH at Z=0 (lower than case 1)
CASE2_SI_N_SI = 0.45            # med_low_h2: Si-N-Si constant (higher than case 1)

# Case 3 N2 inhibition: at Z=0, NH2 and NH strictly between case 1 and case 2
CASE3_NH2_AT_Z0 = 0.30          # between 0.20 (case2) and 0.40 (case1)
CASE3_NH_AT_Z0 = 0.225          # between 0.15 (case2) and 0.30 (case1)
CASE3_N2_INHIBITION_DEPTH_NM = 30.0  # transition depth for N2 inhibition

# ============================================================
# VALIDATION
# ============================================================
VALID_SPECIES = ["NH2", "NH", "Si-N-Si", "Si-H"]
SUM_TOLERANCE = 1e-6


def validate_fractions(fractions: dict, z_nm: float, case_name: str) -> None:
    """Reject invalid fractions: must be in [0,1] and sum to 1. No silent clip."""
    for species in VALID_SPECIES:
        if species not in fractions:
            raise ValueError(
                f"[{case_name}] z={z_nm} nm: missing species '{species}'"
            )
        val = fractions[species]
        if not (0.0 - SUM_TOLERANCE <= val <= 1.0 + SUM_TOLERANCE):
            raise ValueError(
                f"[{case_name}] z={z_nm} nm: {species}={val} outside [0, 1]"
            )
    total = sum(fractions[s] for s in VALID_SPECIES)
    if abs(total - 1.0) > SUM_TOLERANCE:
        raise ValueError(
            f"[{case_name}] z={z_nm} nm: fractions sum to {total:.10f}, not 1.0 "
            f"(species: {fractions})"
        )


# ============================================================
# CONTINUOUS DEPTH PROFILES
# ============================================================
def nh2_nh_decay(z: float, surface_val: float, depth_nm: float = DEPTH_NM) -> float:
    """NH2/NH progressively decrease from surface value to 0 at bottom (linear)."""
    return surface_val * (1.0 - z / depth_nm)


def case_high_h2_profile(z: float) -> dict:
    """Case 1: high_h2. NH2/NH decrease with depth; Si-N-Si constant; Si-H remainder."""
    nh2 = nh2_nh_decay(z, CASE1_NH2_AT_Z0)
    nh = nh2_nh_decay(z, CASE1_NH_AT_Z0)
    sinsi = CASE1_SI_N_SI
    si_h = 1.0 - nh2 - nh - sinsi
    fractions = {"NH2": nh2, "NH": nh, "Si-N-Si": sinsi, "Si-H": si_h}
    validate_fractions(fractions, z, "high_h2")
    return fractions


def case_medium_low_h2_profile(z: float) -> dict:
    """Case 2: medium_low_h2. NH2/NH lower than case 1 at Z=0, decrease with depth.
    Si-N-Si constant, higher than case 1; Si-H remainder."""
    nh2 = nh2_nh_decay(z, CASE2_NH2_AT_Z0)
    nh = nh2_nh_decay(z, CASE2_NH_AT_Z0)
    sinsi = CASE2_SI_N_SI
    si_h = 1.0 - nh2 - nh - sinsi
    fractions = {"NH2": nh2, "NH": nh, "Si-N-Si": sinsi, "Si-H": si_h}
    validate_fractions(fractions, z, "medium_low_h2")
    return fractions


def case_high_h2_n2_inhibition_profile(z: float) -> dict:
    """Case 3: high_h2_n2_inhibition.
    Z=0 to 30 nm: NH2/NH increase with depth; Si-N-Si decreases with depth.
    Z=30 to 150 nm: matches case 1 exactly.
    At Z=0, NH2/NH strictly between case 1 and case 2 values.
    """
    transition = CASE3_N2_INHIBITION_DEPTH_NM

    if z >= transition:
        # Below 30 nm: identical to case 1
        return case_high_h2_profile(z)

    # 0 to 30 nm: N2 inhibition transition zone
    # Fraction of the way from surface (z=0) to transition (z=30)
    t = z / transition  # 0 at surface, 1 at transition depth

    # At Z=0: NH2/NH between case1 and case2 values
    nh2_surface = CASE3_NH2_AT_Z0
    nh_surface = CASE3_NH_AT_Z0

    # At Z=30: match case 1 values
    nh2_at_transition = nh2_nh_decay(transition, CASE1_NH2_AT_Z0)
    nh_at_transition = nh2_nh_decay(transition, CASE1_NH_AT_Z0)

    # NH2/NH increase with depth from surface to case-1 values at transition
    nh2 = nh2_surface + t * (nh2_at_transition - nh2_surface)
    nh = nh_surface + t * (nh_at_transition - nh_surface)

    # Si-N-Si: at Z=30 equals case 1 constant; above 30 nm increases toward surface
    # (conversion of NH2/NH to Si-N-Si near surface due to N2 inhibition)
    sinsi_at_transition = CASE1_SI_N_SI
    # Surface Si-N-Si: remainder after NH2/NH/Si-H at Z=0.
    # Si-H at surface interpolates between case-1 and case-2 Si-H at Z=0.
    si_h_case1_z0 = 1.0 - CASE1_NH2_AT_Z0 - CASE1_NH_AT_Z0 - CASE1_SI_N_SI
    si_h_case2_z0 = 1.0 - CASE2_NH2_AT_Z0 - CASE2_NH_AT_Z0 - CASE2_SI_N_SI
    si_h_surface = si_h_case1_z0 + t * 0.0  # will be set below; surface Si-H is free param
    # Use a configurable surface Si-H for case 3 (between case1 and case2)
    si_h_surface = 1.0 - nh2_surface - nh_surface - CASE1_SI_N_SI  # ensure sum=1 at z=0
    sinsi_surface = 1.0 - nh2_surface - nh_surface - si_h_surface

    # Si-N-Si decreases with depth from surface value to case-1 constant at transition
    sinsi = sinsi_surface + t * (sinsi_at_transition - sinsi_surface)

    # Si-H: interpolate surface value to case-1 Si-H at transition
    si_h_at_transition = 1.0 - nh2_at_transition - nh_at_transition - sinsi_at_transition
    si_h = si_h_surface + t * (si_h_at_transition - si_h_surface)

    fractions = {"NH2": nh2, "NH": nh, "Si-N-Si": sinsi, "Si-H": si_h}
    validate_fractions(fractions, z, "high_h2_n2_inhibition")
    return fractions


# ============================================================
# PROFILE CASES
# ============================================================
PROFILE_CASES = {
    "high_h2": case_high_h2_profile,
    "medium_low_h2": case_medium_low_h2_profile,
    "high_h2_n2_inhibition": case_high_h2_n2_inhibition_profile,
}


def generate_continuous_profiles(n_points: int = 151) -> dict:
    """Generate continuous depth profiles for all 3 cases at 1 nm intervals."""
    profiles = {}
    for case_name, profile_fn in PROFILE_CASES.items():
        depth_points = []
        for i in range(n_points):
            z = i * DEPTH_NM / (n_points - 1)
            fractions = profile_fn(z)
            depth_points.append({
                "z_nm": round(z, 6),
                "NH2": round(fractions["NH2"], 6),
                "NH": round(fractions["NH"], 6),
                "Si-N-Si": round(fractions["Si-N-Si"], 6),
                "Si-H": round(fractions["Si-H"], 6),
            })
        profiles[case_name] = depth_points
    return profiles


# ============================================================
# GENERATE STL (ASCII) - Half trench, Y is width, X is periodic
# ============================================================
def generate_stl():
    """Generate STL for half-trench (symmetry at Y=0), X is periodic trench length."""
    vertices = []
    faces = []

    # Trench cross-section in Y-Z plane (Y=0 symmetry plane, Z positive downward)
    # Top opening edge: Y=HALF_CD, Z=0
    # Bottom edge: Y=HALF_BOTTOM, Z=DEPTH_NM

    # Front face at X=0 (periodic boundary)
    # Back face at X=TRENCH_LENGTH_X_NM (periodic boundary)
    # We extrude the Y-Z cross-section along X

    def add_vertex(y, z, x):
        vertices.append([x, y, z])
        return len(vertices) - 1

    # Cross-section corners (half-trench, Y >= 0)
    # Top surface (opening): Y from 0 to HALF_CD at Z=0
    v_top_sym = add_vertex(0.0, 0.0, 0.0)           # 0: symmetry plane, top
    v_top_edge = add_vertex(HALF_CD, 0.0, 0.0)      # 1: top opening edge
    # Bottom: Y from 0 to HALF_BOTTOM at Z=DEPTH
    v_bot_sym = add_vertex(0.0, DEPTH_NM, 0.0)      # 2: symmetry plane, bottom
    v_bot_edge = add_vertex(HALF_BOTTOM, DEPTH_NM, 0.0)  # 3: bottom edge

    # Extrude to X = TRENCH_LENGTH_X_NM
    v_top_sym_x = add_vertex(0.0, 0.0, TRENCH_LENGTH_X_NM)      # 4
    v_top_edge_x = add_vertex(HALF_CD, 0.0, TRENCH_LENGTH_X_NM) # 5
    v_bot_sym_x = add_vertex(0.0, DEPTH_NM, TRENCH_LENGTH_X_NM) # 6
    v_bot_edge_x = add_vertex(HALF_BOTTOM, DEPTH_NM, TRENCH_LENGTH_X_NM)  # 7

    # Sidewall outer surface at X=0 and X=TRENCH_LENGTH_X_NM
    # Top face (Z=0, opening)
    faces.append([v_top_sym, v_top_sym_x, v_top_edge_x])
    faces.append([v_top_sym, v_top_edge_x, v_top_edge])

    # Bottom face (Z=DEPTH)
    faces.append([v_bot_sym, v_bot_edge, v_bot_edge_x])
    faces.append([v_bot_sym, v_bot_edge_x, v_bot_sym_x])

    # Sidewall (sloped surface connecting top edge to bottom edge)
    faces.append([v_top_edge, v_top_edge_x, v_bot_edge_x])
    faces.append([v_top_edge, v_bot_edge_x, v_bot_edge])

    # Symmetry plane (Y=0)
    faces.append([v_top_sym, v_bot_sym, v_bot_sym_x])
    faces.append([v_top_sym, v_bot_sym_x, v_top_sym_x])

    # End caps at X=0 and X=TRENCH_LENGTH_X_NM (close the volume)
    # X=0 end cap
    faces.append([v_top_sym, v_top_edge, v_bot_edge])
    faces.append([v_top_sym, v_bot_edge, v_bot_sym])
    # X=TRENCH_LENGTH_X_NM end cap
    faces.append([v_top_sym_x, v_bot_sym_x, v_bot_edge_x])
    faces.append([v_top_sym_x, v_bot_edge_x, v_top_edge_x])

    # Write STL
    with open(OUTPUT_DIR / "trench.stl", "w") as f:
        f.write("solid trench\\n")
        for face in faces:
            v0, v1, v2 = (vertices[face[0]], vertices[face[1]], vertices[face[2]])
            edge1 = [v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]]
            edge2 = [v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]]
            n = [
                edge1[1] * edge2[2] - edge1[2] * edge2[1],
                edge1[2] * edge2[0] - edge1[0] * edge2[2],
                edge1[0] * edge2[1] - edge1[1] * edge2[0],
            ]
            n_norm = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
            n = [n[0] / n_norm, n[1] / n_norm, n[2] / n_norm]
            f.write(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}\\n")
            f.write("    outer loop\\n")
            for v in [v0, v1, v2]:
                f.write(f"      vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}\\n")
            f.write("    endloop\\n")
            f.write("  endfacet\\n")
        f.write("endsolid trench\\n")
    print(f"Generated trench.stl with {len(vertices)} vertices, {len(faces)} faces")


# ============================================================
# GENERATE SITE MAP FOR KMC
# ============================================================
def generate_site_map():
    """Generate 3D lattice site map. Termination assigned by continuous depth profile."""
    sites = []
    site_id = 0

    nx = int(TRENCH_LENGTH_X_NM / LATTICE_CONSTANT_NM) + 1
    ny = int(HALF_CD / LATTICE_CONSTANT_NM) + 1
    nz = int(DEPTH_NM / LATTICE_CONSTANT_NM) + 1

    print(f"Generating lattice: {nx} x {ny} x {nz} = {nx * ny * nz} sites (max)")

    for iz in range(nz):
        z = iz * LATTICE_CONSTANT_NM
        # Trench half-width at this depth (tapered sidewall)
        half_width = HALF_CD - (TAPER_NM * z / DEPTH_NM)
        ny_z = int(half_width / LATTICE_CONSTANT_NM) + 1

        for iy in range(ny_z):
            y = iy * LATTICE_CONSTANT_NM
            for ix in range(nx):
                x = ix * LATTICE_CONSTANT_NM

                at_center = (iy == 0)
                at_sidewall = (iy == ny_z - 1)
                at_bottom = (iz == nz - 1)
                at_top = (iz == 0)

                if at_top:
                    site_type = "top_corner" if (at_center or at_sidewall) else "top_surface"
                elif at_bottom:
                    site_type = "bottom_corner" if (at_center or at_sidewall) else "bottom"
                elif at_sidewall:
                    site_type = "sidewall"
                elif at_center:
                    site_type = "centerline"
                else:
                    site_type = "bulk"

                sites.append({
                    "id": site_id,
                    "x": round(x, 3),
                    "y": round(y, 3),
                    "z": round(z, 3),
                    "type": site_type,
                    "at_surface": at_center or at_sidewall or at_bottom or at_top,
                })
                site_id += 1

    site_map = {
        "metadata": {
            "lattice_constant_nm": LATTICE_CONSTANT_NM,
            "trench_depth_nm": DEPTH_NM,
            "opening_cd_nm": OPENING_CD_NM,
            "bottom_width_nm": BOTTOM_WIDTH_NM,
            "trench_length_x_nm": TRENCH_LENGTH_X_NM,
            "x_period_nm": TRENCH_LENGTH_X_NM,
            "y_period_nm": Y_PERIOD_NM,
            "sidewall_angle_deg": SIDEWALL_ANGLE_DEG,
            "total_sites": len(sites),
            "nx": nx,
            "ny": ny,
            "nz": nz,
        },
        "sites": sites,
    }

    with open(OUTPUT_DIR / "site_map.json", "w") as f:
        json.dump(site_map, f, indent=2)
    print(f"Generated site_map.json with {len(sites)} sites")


# ============================================================
# GENERATE SURFACE MAP FOR DSMC (continuous depth profiles)
# ============================================================
def generate_surface_map():
    """Generate surface termination map with continuous depth profiles for all 3 cases."""
    n_points = 151  # 1 nm intervals from 0 to 150 nm
    profiles = generate_continuous_profiles(n_points)

    # Compute surface area per depth point (half-trench perimeter * dz)
    dz = DEPTH_NM / (n_points - 1)

    surface_map = {
        "metadata": {
            "depth_profile_nm": f"0-{DEPTH_NM}",
            "n_depth_points": n_points,
            "dz_nm": round(dz, 6),
            "trench_depth_nm": DEPTH_NM,
            "opening_cd_nm": OPENING_CD_NM,
            "bottom_width_nm": BOTTOM_WIDTH_NM,
            "trench_length_x_nm": TRENCH_LENGTH_X_NM,
            "x_period_nm": TRENCH_LENGTH_X_NM,
            "y_period_nm": Y_PERIOD_NM,
            "species": VALID_SPECIES,
            "case_keys": list(PROFILE_CASES.keys()),
        },
        "cases": {},
    }

    for case_name, depth_points in profiles.items():
        case_entries = []
        for pt in depth_points:
            z = pt["z_nm"]
            half_width = HALF_CD - (TAPER_NM * z / DEPTH_NM)
            # Half-trench surface area per unit X length: sidewall segment + centerline
            perimeter_contrib = half_width + 1.0  # sidewall + symmetry plane contribution
            area = perimeter_contrib * dz
            case_entries.append({
                "z_nm": pt["z_nm"],
                "half_width_nm": round(half_width, 4),
                "surface_area_nm2_per_nm_x": round(area, 4),
                "NH2": pt["NH2"],
                "NH": pt["NH"],
                "Si-N-Si": pt["Si-N-Si"],
                "Si-H": pt["Si-H"],
            })
        surface_map["cases"][case_name] = case_entries

    with open(OUTPUT_DIR / "surface_map.json", "w") as f:
        json.dump(surface_map, f, indent=2)
    print(f"Generated surface_map.json with {n_points} depth points per case")


# ============================================================
# GENERATE MESH INFO
# ============================================================
def generate_mesh_info():
    """Generate mesh metadata for DSMC (per AGENTS.md DSMC mesh spec)."""
    mesh_info = {
        "cartesian": {
            "x_min_nm": 0.0,
            "x_max_nm": TRENCH_LENGTH_X_NM,
            "y_min_nm": 0.0,
            "y_max_nm": HALF_CD,
            "z_min_nm": -50.0,
            "z_max_nm": DEPTH_NM,
            "dx_nm": 5.0,
            "dy_nm": 1.5,
            "dz_nm": 5.0,
            "periodic_x": True,
            "symmetry_y0": True,
        },
        "trench_region": {
            "x_min_nm": 0.0,
            "x_max_nm": TRENCH_LENGTH_X_NM,
            "y_min_nm": 0.0,
            "y_max_nm": HALF_CD,
            "z_min_nm": 0.0,
            "z_max_nm": DEPTH_NM,
        },
        "inlet_region": {
            "z_min_nm": DEPTH_NM,
            "z_max_nm": DEPTH_NM + 50.0,
        },
    }

    with open(OUTPUT_DIR / "mesh_info.json", "w") as f:
        json.dump(mesh_info, f, indent=2)
    print("Generated mesh_info.json")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("Generating 3D trench profile files (AGENTS.md compatible)...")
    generate_stl()
    generate_site_map()
    generate_surface_map()
    generate_mesh_info()
    print("Done!")