#!/bin/bash
#SBATCH --job-name=p41_md
#SBATCH --partition=compute        # 依實際叢集修改
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=logs/md/md_%A.out
#SBATCH --error=logs/md/md_%A.err

# ============================================================
# LAMMPS MD submission script (723 K, ReaxFF)
# Usage: sbatch scripts/md/submit_md.sh <surface> <mode>
#   surface: NH2 | NH | Si-N-Si | Si-H
#   mode:    thermal | ion
# ============================================================

set -euo pipefail

# --- 依實際叢集環境修改 module 名稱 ---
# module purge
# module load openmpi/4.1.x
# module load lammps/2023

SURFACE="${1:-NH2}"
MODE="${2:-thermal}"

WORKSPACE="/Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow"
INPUT_DIR="$WORKSPACE/md/inputs"
LOG_DIR="$WORKSPACE/logs/md"
mkdir -p "$LOG_DIR"

case "$MODE" in
    thermal)
        INPUT_FILE="$INPUT_DIR/in.p41_thermal.md"
        ;;
    ion)
        INPUT_FILE="$INPUT_DIR/in.p41_ion.md"
        ;;
    *)
        echo "ERROR: Unknown mode '$MODE'. Use 'thermal' or 'ion'."
        exit 1
        ;;
esac

if [ ! -f "$INPUT_FILE" ]; then
    echo "ERROR: Input file not found: $INPUT_FILE"
    exit 1
fi

DATA_FILE="$INPUT_DIR/surface_${SURFACE}.data"
if [ ! -f "$DATA_FILE" ]; then
    echo "ERROR: LAMMPS data file not found: $DATA_FILE"
    echo "       Run scripts/md/qe_to_lammps.py first to generate .data from QE output."
    exit 1
fi

FF_REAX="$INPUT_DIR/ffield.reax"
if [ ! -f "$FF_REAX" ]; then
    echo "WARNING: ffield.reax not found at $FF_REAX"
    echo "         Obtain ReaxFF Si/N/H/I parameters from literature before running."
fi

echo "========================================"
echo "LAMMPS MD: P41 on $SURFACE ($MODE mode)"
echo "Input:     $INPUT_FILE"
echo "Data:      $DATA_FILE"
echo "Start:     $(date)"
echo "========================================"

# Run LAMMPS (single run; for multiple orientations, submit array job)
mpirun -np "$SLURM_NTASKS" lmp -in "$INPUT_FILE" -var SURFACE "$SURFACE" > "$LOG_DIR/md_${SURFACE}_${MODE}.out" 2>&1

EXIT_CODE=$?
echo "End: $(date)"
echo "Exit code: $EXIT_CODE"

exit "$EXIT_CODE"
