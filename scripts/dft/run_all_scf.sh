#!/bin/bash
# ============================================================
# 提交所有 SCF 計算的便利腳本
# 用法: bash scripts/dft/run_all_scf.sh
# ============================================================

set -euo pipefail

WORKSPACE="/Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow"
SBATCH_SCRIPT="$WORKSPACE/scripts/dft/submit_scf_array.sh"
LOG_DIR="$WORKSPACE/dft/logs"

mkdir -p "$LOG_DIR"

echo "Submitting SCF array job (24 structures)..."
JOB_ID=$(sbatch "$SBATCH_SCRIPT" | awk '{print $NF}')
echo "Job ID: $JOB_ID"
echo "Monitor with: squeue -j $JOB_ID"
echo "Or: scontrol show job $JOB_ID"
