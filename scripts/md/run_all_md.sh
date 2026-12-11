#!/bin/bash
# ============================================================
# Submit LAMMPS MD for all 4 terminations (thermal mode)
# Usage: bash scripts/md/run_all_md.sh
# ============================================================

set -euo pipefail

WORKSPACE="/Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow"
SBATCH_SCRIPT="$WORKSPACE/scripts/md/submit_md.sh"

echo "Submitting LAMMPS MD jobs for 4 terminations (thermal mode)..."
for SURFACE in NH2 NH "Si-N-Si" Si-H; do
    JOB_ID=$(sbatch "$SBATCH_SCRIPT" "$SURFACE" thermal | awk '{print $NF}')
    echo "  $SURFACE -> Job ID $JOB_ID"
done

echo "Monitor with: squeue -u $USER"
