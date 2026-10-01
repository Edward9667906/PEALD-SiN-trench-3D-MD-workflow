#!/usr/bin/env python3
"""
Generate 3D trench profile files for DSMC and KMC simulations.
Outputs: STL, site_map.json, surface_map.json, mesh_info.json
No numpy dependency - pure Python math.
"""

import json
from pathlib import Path
import math

OUTPUT_DIR = Path(".")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# GEOMETRY PARAMETERS
# ============================================================
OPENING_CD_NM = 15.0
DEPTH_NM = 150.0
BOTTOM_WIDTH_NM = 15.0  # vertical sidewalls
SIDEWALL_ANGLE_DEG = 90.0  # vertical
Y_PERIOD_NM = 50.0
LATTICE_CONSTANT_NM = 0.3

# Derived
HALF_CD = OPENING_CD_NM / 2
TAPER = (OPENING_CD_NM - BOTTOM_WIDTH_NM) / 2  # nm per sidewall

def cross_product(v1, v2):
    return [
        v1[1]*v2[2] - v1[2]*v2[1],
        v1[2]*v2[0] - v1[0]*v2[2],
        v1[0]*v2[1] - v1[1]*v2[0]
    ]

def vector_sub(v1, v2):
    return [v1[0]-v2[0], v1[1]-v2[1], v1[2]-v2[2]]

def norm(v):
    return math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])

def normalize(v):
    n = norm(v)
    return [v[0]/n, v[1]/n, v[2]/n]

# ============================================================
# GENERATE STL (ASCII) - Half trench (X >= 0), periodic in Y
# ============================================================
def generate_stl():
    """Generate STL for half-trench (symmetry at X=0)."""
    vertices = []
    faces = []
    
    # Define trench cross-section vertices (X-Z plane)
    z = 0
    x_left = 0.0
    x_right = HALF_CD
    
    # Top face (opening)
    vertices.append([x_left, 0, z])      # 0
    vertices.append([x_right, 0, z])     # 1
    vertices.append([x_right, Y_PERIOD_NM, z])  # 2
    vertices.append([x_left, Y_PERIOD_NM, z])   # 3
    
    # Bottom face
    z = DEPTH_NM
    x_right_bot = BOTTOM_WIDTH_NM / 2
    vertices.append([x_left, 0, z])      # 4
    vertices.append([x_right_bot, 0, z]) # 5
    vertices.append([x_right_bot, Y_PERIOD_NM, z]) # 6
    vertices.append([x_left, Y_PERIOD_NM, z])   # 7
    
    # Right sidewall
    z = 0
    vertices.append([x_right, 0, z])     # 8 (top right)
    vertices.append([x_right, Y_PERIOD_NM, z]) # 9
    z = DEPTH_NM
    vertices.append([x_right_bot, 0, z]) # 10 (bottom right)
    vertices.append([x_right_bot, Y_PERIOD_NM, z]) # 11
    
    # Front/back faces (Y=0, Y=Y_PERIOD) - periodic, but needed for closed STL
    # Front (Y=0)
    vertices.append([x_left, 0, 0])      # 12
    vertices.append([x_right, 0, 0])     # 13
    vertices.append([x_right_bot, 0, DEPTH_NM]) # 14
    vertices.append([x_left, 0, DEPTH_NM]) # 15
    # Back (Y=Y_PERIOD)
    vertices.append([x_left, Y_PERIOD_NM, 0]) # 16
    vertices.append([x_right, Y_PERIOD_NM, 0]) # 17
    vertices.append([x_right_bot, Y_PERIOD_NM, DEPTH_NM]) # 18
    vertices.append([x_left, Y_PERIOD_NM, DEPTH_NM]) # 19
    
    # Faces (triangles, CCW outward normal)
    # Top face (Z=0, normal +Z)
    faces.append([0, 2, 1])
    faces.append([0, 3, 2])
    # Bottom face (Z=DEPTH, normal -Z)
    faces.append([4, 5, 6])
    faces.append([4, 6, 7])
    # Right sidewall (normal +X)
    faces.append([8, 10, 9])
    faces.append([9, 10, 11])
    # Front face (Y=0, normal -Y)
    faces.append([12, 14, 13])
    faces.append([12, 15, 14])
    # Back face (Y=Y_PERIOD, normal +Y)
    faces.append([16, 17, 18])
    faces.append([16, 18, 19])
    # Symmetry plane (X=0, normal -X) - closes volume
    # These vertices are collinear (x=0), skip degenerate faces
    # Just add front/back face closure
    faces.append([12, 13, 15])  # front bottom edge
    faces.append([13, 14, 15])
    faces.append([16, 19, 17])  # back bottom edge
    faces.append([17, 19, 18])

    # Write STL
    with open(OUTPUT_DIR / "trench.stl", 'w') as f:
        f.write("solid trench\n")
        for face in faces:
            v0, v1, v2 = vertices[face[0]], vertices[face[1]], vertices[face[2]]
            # Compute normal
            edge1 = vector_sub(v1, v0)
            edge2 = vector_sub(v2, v0)
            n = cross_product(edge1, edge2)
            n = normalize(n)
            f.write(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}\n")
            f.write("    outer loop\n")
            for v in [v0, v1, v2]:
                f.write(f"      vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}\n")
            f.write("    endloop\n")
            f.write("  endfacet\n")
        f.write("endsolid trench\n")
    print(f"Generated trench.stl with {len(vertices)} vertices, {len(faces)} faces")


# ============================================================
# GENERATE SITE MAP FOR KMC
# ============================================================
def generate_site_map():
    """Generate 3D lattice site map with termination zones."""
    sites = []
    site_id = 0
    
    # 3D lattice covering trench volume + surface layer
    nx = int(HALF_CD / LATTICE_CONSTANT_NM) + 1
    ny = int(Y_PERIOD_NM / LATTICE_CONSTANT_NM) + 1
    nz = int(DEPTH_NM / LATTICE_CONSTANT_NM) + 1
    
    print(f"Generating lattice: {nx} x {ny} x {nz} = {nx*ny*nz} sites (max)")
    
    for iz in range(nz):
        z = iz * LATTICE_CONSTANT_NM
        # Trench width at this depth (tapered)
        half_width = HALF_CD - (TAPER * z / DEPTH_NM)
        nx_z = int(half_width / LATTICE_CONSTANT_NM) + 1
        
        for iy in range(ny):
            y = iy * LATTICE_CONSTANT_NM
            for ix in range(nx_z):
                x = ix * LATTICE_CONSTANT_NM
                
                # Classify site type
                at_left_wall = (ix == 0)
                at_right_wall = (ix == nx_z - 1)
                at_bottom = (iz == nz - 1)
                at_top = (iz == 0)
                at_wall = at_left_wall or at_right_wall or at_bottom
                
                if at_top:
                    site_type = "top_corner" if at_wall else "top_surface"
                elif at_wall:
                    if at_bottom:
                        site_type = "bottom_corner"
                    elif at_left_wall or at_right_wall:
                        site_type = "sidewall"
                    else:
                        site_type = "bottom"
                else:
                    site_type = "bulk"
                
                # Depth zone for termination assignment
                if z < 20:
                    zone = "zone_1_top"
                elif z < 60:
                    zone = "zone_2_upper"
                elif z < 100:
                    zone = "zone_3_mid"
                else:
                    zone = "zone_4_lower"
                
                sites.append({
                    "id": site_id,
                    "x": round(x, 3),
                    "y": round(y, 3),
                    "z": round(z, 3),
                    "type": site_type,
                    "zone": zone,
                    "at_surface": at_wall or at_top
                })
                site_id += 1
    
    # Termination maps for two recipes
    termination_map = {
        "depo_only": {
            "zone_1_top": {"NH2": 0.5, "NH": 0.3, "Si-H": 0.2},
            "zone_2_upper": {"NH2": 0.3, "NH": 0.4, "Si-H": 0.3},
            "zone_3_mid": {"NH": 0.4, "Si-N-Si": 0.4, "Si-H": 0.2},
            "zone_4_lower": {"Si-N-Si": 0.6, "Si≡N": 0.3, "Si-H": 0.1}
        },
        "n2_inhibition": {
            "zone_1_top": {"NH2": 0.1, "NH": 0.1, "Si-H": 0.8},
            "zone_2_upper": {"NH2": 0.1, "NH": 0.1, "Si-H": 0.8},
            "zone_3_mid": {"NH2": 0.1, "NH": 0.1, "Si-H": 0.8},
            "zone_4_lower": {"NH2": 0.1, "NH": 0.1, "Si-H": 0.8}
        }
    }
    
    site_map = {
        "metadata": {
            "lattice_constant_nm": LATTICE_CONSTANT_NM,
            "trench_depth_nm": DEPTH_NM,
            "opening_cd_nm": OPENING_CD_NM,
            "bottom_width_nm": BOTTOM_WIDTH_NM,
            "y_period_nm": Y_PERIOD_NM,
            "total_sites": len(sites),
            "nx_max": nx,
            "ny": ny,
            "nz": nz
        },
        "sites": sites,
        "termination_map": termination_map
    }
    
    with open(OUTPUT_DIR / "site_map.json", 'w') as f:
        json.dump(site_map, f, indent=2)
    print(f"Generated site_map.json with {len(sites)} sites")


# ============================================================
# GENERATE SURFACE MAP FOR DSMC
# ============================================================
def generate_surface_map():
    """Generate surface termination map for DSMC boundary conditions."""
    bin_size = 5.0
    n_bins = int(DEPTH_NM / bin_size)
    
    surface_map = {
        "metadata": {
            "depth_bin_size_nm": bin_size,
            "n_bins": n_bins,
            "trench_depth_nm": DEPTH_NM,
            "opening_cd_nm": OPENING_CD_NM,
            "y_period_nm": Y_PERIOD_NM
        },
        "bins": []
    }
    
    for i in range(n_bins):
        z_center = (i + 0.5) * bin_size
        half_width = HALF_CD - (TAPER * z_center / DEPTH_NM)
        perimeter = 2 * (half_width + Y_PERIOD_NM)
        area = perimeter * bin_size
        
        if z_center < 20:
            zone = "zone_1_top"
        elif z_center < 60:
            zone = "zone_2_upper"
        elif z_center < 100:
            zone = "zone_3_mid"
        else:
            zone = "zone_4_lower"
        
        # Depo only termination fractions
        if zone == "zone_1_top":
            nh2, nh, sih, sinsi, sin = 0.5, 0.3, 0.2, 0.0, 0.0
        elif zone == "zone_2_upper":
            nh2, nh, sih, sinsi, sin = 0.3, 0.4, 0.3, 0.0, 0.0
        elif zone == "zone_3_mid":
            nh2, nh, sih, sinsi, sin = 0.0, 0.4, 0.2, 0.4, 0.0
        else:  # zone_4_lower
            nh2, nh, sih, sinsi, sin = 0.0, 0.0, 0.1, 0.6, 0.3
        
        surface_map["bins"].append({
            "bin_index": i,
            "z_min_nm": i * bin_size,
            "z_max_nm": (i + 1) * bin_size,
            "z_center_nm": round(z_center, 1),
            "half_width_nm": round(half_width, 2),
            "surface_area_nm2": round(area, 1),
            "zone": zone,
            "depo_only": {
                "NH2": nh2,
                "NH": nh,
                "Si-H": sih,
                "Si-N-Si": sinsi,
                "Si≡N": sin
            },
            "n2_inhibition": {
                "NH2": 0.1,
                "NH": 0.1,
                "Si-H": 0.8,
                "Si-N-Si": 0.0,
                "Si≡N": 0.0
            }
        })
    
    with open(OUTPUT_DIR / "surface_map.json", 'w') as f:
        json.dump(surface_map, f, indent=2)
    print(f"Generated surface_map.json with {n_bins} depth bins")


# ============================================================
# GENERATE MESH INFO
# ============================================================
def generate_mesh_info():
    """Generate mesh metadata for DSMC."""
    mesh_info = {
        "cartesian": {
            "x_min_nm": -5.0,
            "x_max_nm": 20.0,
            "y_min_nm": 0.0,
            "y_max_nm": Y_PERIOD_NM,
            "z_min_nm": -20.0,
            "z_max_nm": DEPTH_NM + 10.0,
            "dx_nm": 2.0,
            "dy_nm": 5.0,
            "dz_nm": 5.0,
            "nx": 13,
            "ny": 10,
            "nz": 37,
            "total_cells": 13 * 10 * 37
        },
        "trench_region": {
            "x_min_nm": 0.0,
            "x_max_nm": HALF_CD,
            "y_min_nm": 0.0,
            "y_max_nm": Y_PERIOD_NM,
            "z_min_nm": 0.0,
            "z_max_nm": DEPTH_NM
        },
        "inlet_region": {
            "z_min_nm": DEPTH_NM + 10.0,
            "z_max_nm": DEPTH_NM + 30.0
        },
        "outlet_region": {
            "z_min_nm": -20.0,
            "z_max_nm": 0.0
        }
    }
    
    with open(OUTPUT_DIR / "mesh_info.json", 'w') as f:
        json.dump(mesh_info, f, indent=2)
    print("Generated mesh_info.json")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("Generating 3D trench profile files...")
    generate_stl()
    generate_site_map()
    generate_surface_map()
    generate_mesh_info()
    print("Done!")