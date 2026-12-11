#!/bin/bash
#SBATCH --job-name=p41_neb
#SBATCH --partition=compute        # 依實際叢集修改
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=logs/neb_%J.out
#SBATCH --error=logs/neb_%J.err

# ============================================================
# Quantum ESPRESSO CI-NEB job (活化能 Ea)
# 使用前需先準備初始與最終結構 (兩個 .in 檔)，並產生中間影像
# ============================================================

set -euo pipefail

# --- 依實際叢集環境修改 module 名稱 ---
# module purge
# module load openmpi/4.1.x
# module load quantum-espresso/7.2

WORKSPACE="/Users/itchiu/PEALD SiN trench 3D modeling MD simulation workflow"
INPUT_DIR="$WORKSPACE/dft/inputs/surfaces"
LOG_DIR="$WORKSPACE/dft/logs/neb"
mkdir -p "$LOG_DIR"

# 使用者需指定初始與最終結構檔（相對於 $INPUT_DIR）
# 範例：INITIAL="p41_on_NH2_ori1.in"   FINAL="p41_on_NH2_ori6.in"
INITIAL="${1:-p41_on_NH2_ori1.in}"
FINAL="${2:-p41_on_NH2_ori6.in}"

INITIAL_PATH="$INPUT_DIR/$INITIAL"
FINAL_PATH="$INPUT_DIR/$FINAL"

if [ ! -f "$INITIAL_PATH" ]; then
    echo "ERROR: Initial file not found: $INITIAL_PATH"
    exit 1
fi
if [ ! -f "$FINAL_PATH" ]; then
    echo "ERROR: Final file not found: $FINAL_PATH"
    exit 1
fi

NEB_DIR="$LOG_DIR/neb_${INITIAL%.in}_to_${FINAL%.in}"
mkdir -p "$NEB_DIR"

echo "========================================"
echo "CI-NEB calculation"
echo "Initial:  $INITIAL_PATH"
echo "Final:    $FINAL_PATH"
echo "Work dir: $NEB_DIR"
echo "Start:    $(date)"
echo "========================================"

# --- 步驟 1: 產生中間影像 (neb.x) ---
# 需要先把初始與最終結構複製到工作目錄，並建立 neb.in
cp "$INITIAL_PATH" "$NEB_DIR/00_initial.in"
cp "$FINAL_PATH"   "$NEB_DIR/01_final.in"

# 這裡需要使用者根據實際系統手寫 neb.in (含 &neb, &pp, ATOMIC_POSITIONS 等)
# 範例 neb.in 內容請見下方註解。
# QE 建議流程：
#   1. 手寫 neb.in 指定初始/最終結構與影像數
#   2. 執行 neb.x 產生中間影像
#   3. 執行 pw.x (neb) 對每個影像做 SCF
#   4. 執行 neb.x 做 CI-NEB 優化

cat > "$NEB_DIR/neb.in" << 'EOF'
&control
    calculation = 'neb'
    prefix = 'p41_neb'
    outdir = './tmp/'
    pseudo_dir = './pseudo/'
/
&system
    ibrav = 0
    ecutwfc = 50.0
    ecutrho = 500.0
/
&electrons
    mixing_beta = 0.7
    conv_thr = 1.0d-8
/
&neb
    nimage = 7
    init_wfc = 'from_scratch'
/
EOF

echo "NOTE: neb.in 範例已產生於 $NEB_DIR/neb.in"
echo "      使用者需檢查並補全 ATOMIC_POSITIONS、CELL_PARAMETERS 等內容"
echo "      然後手動執行：mpirun -np 16 neb.x -input neb.in"

echo "End: $(date)"
echo "CI-NEB setup completed. Review $NEB_DIR before running neb.x"
