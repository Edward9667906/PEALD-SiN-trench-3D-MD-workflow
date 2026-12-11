#!/bin/bash
#SBATCH --job-name=p41_scf
#SBATCH --partition=compute        # 依實際叢集修改 (例如: normal, cpu, all)
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=16       # MPI 核心數，依叢集節點 CPU 核心數調整
#SBATCH --cpus-per-task=1
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=logs/scf_%A_%a.out
#SBATCH --error=logs/scf_%A_%a.err
#SBATCH --array=0-23               # 24 個結構 (4 終端 x 6 取向)

# ============================================================
# Quantum ESPRESSO SCF array job
# 依序對 dft/inputs/surfaces/*.in 做 pw.x 計算
# ============================================================

set -euo pipefail

# --- 依實際叢集環境修改 module 名稱 ---
# module purge
# module load openmpi/4.1.x
# module load quantum-espresso/7.2

# 如果叢集沒有 module，直接指定 binary 路徑：
# export PATH="/path/to/qe-7.2/bin:$PATH"

WORKSPACE="/Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow"
INPUT_DIR="$WORKSPACE/dft/inputs/surfaces"
LOG_DIR="$WORKSPACE/dft/logs/scf"
mkdir -p "$LOG_DIR"

# 將所有 .in 檔案排序後，依陣列索引取出一個
mapfile -t INPUT_FILES < <(ls "$INPUT_DIR"/*.in | sort)

if [ "${#INPUT_FILES[@]}" -eq 0 ]; then
    echo "ERROR: No .in files found in $INPUT_DIR"
    exit 1
fi

INDEX=$SLURM_ARRAY_TASK_ID
INPUT="${INPUT_FILES[$INDEX]}"
BASENAME=$(basename "$INPUT" .in)
OUTDIR="$LOG_DIR/$BASENAME"
mkdir -p "$OUTDIR"

echo "========================================"
echo "SLURM_ARRAY_TASK_ID: $INDEX"
echo "Input file: $INPUT"
echo "Output dir: $OUTDIR"
echo "Start time: $(date)"
echo "========================================"

# 執行 pw.x (SCF)
mpirun -np "$SLURM_NTASKS" pw.x -input "$INPUT" > "$OUTDIR/${BASENAME}.out" 2>&1

EXIT_CODE=$?
echo "End time: $(date)"
echo "Exit code: $EXIT_CODE"

if [ "$EXIT_CODE" -ne 0 ]; then
    echo "ERROR: pw.x failed for $BASENAME"
    exit "$EXIT_CODE"
fi

echo "SCF completed for $BASENAME"
