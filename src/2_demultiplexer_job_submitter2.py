#!/usr/bin/env python3
import subprocess
import tempfile
import os

# ── SETTINGS ─────────────────────────────────────
OUTPUT_DIR = "../demultiplexed_fastq"
DEMUX_DIR  = "../demultiplexed_fastq/demuxed"   # <-- NEW: separate folder for demux output
MODEL = "dna_r10.4.1_e8.2_400bps_sup@v5.0.0"
KIT_NAME = "SQK-RBK114-24"
INPUT_DATA = "../data"
MIN_QSCORE = "6"
COMBINED_FASTQ = "calls.fastq"

script = f"""#!/bin/bash
#SBATCH -J dorado_basecall_demux
#SBATCH --nodes=1
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH --time=12:00:00
#SBATCH --partition=clara
#SBATCH -w clara[02,04-06,10]
#SBATCH --gpus=v100:1
#SBATCH --output=slurm_logs/dorado_full-%j.out
#SBATCH --error=slurm_logs/dorado_full-%j.err
#SBATCH --mail-user=alizade.behruz@gmail.com
#SBATCH --mail-type=BEGIN,END,FAIL

echo "Job started at $(date)"
source $(conda info --base)/etc/profile.d/conda.sh
conda activate POD2FAST

mkdir -p {OUTPUT_DIR}
mkdir -p {DEMUX_DIR}
mkdir -p slurm_logs

# Basecalling → calls.fastq
dorado basecaller {MODEL} {INPUT_DATA} \\
    --recursive \\
    --device cuda:0 \\
    --kit-name {KIT_NAME} \\
    --min-qscore {MIN_QSCORE} \\
    --emit-fastq \\
    --verbose \\
    > {OUTPUT_DIR}/{COMBINED_FASTQ}

# Demux into a separate subfolder (avoids Dorado's same-folder error)
dorado demux \\
    --kit-name {KIT_NAME} \\
    --output-dir {DEMUX_DIR} \\
    --emit-fastq \\
    {OUTPUT_DIR}/{COMBINED_FASTQ}

echo "Demultiplexed FASTQs are here:"
ls -lh {DEMUX_DIR}/*.fastq.gz

# Optional: clean up the combined file
rm -f {OUTPUT_DIR}/{COMBINED_FASTQ}

echo "=== DONE ==="
echo "Your final demultiplexed files are in: {DEMUX_DIR}/"
echo "  barcode01.fastq.gz  barcode02.fastq.gz  ...  unclassified.fastq.gz"
"""

os.makedirs("slurm_logs", exist_ok=True)
tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False)
tmp.write(script)
tmp.close()
os.chmod(tmp.name, 0o755)

res = subprocess.run(['sbatch', tmp.name], capture_output=True, text=True)
if res.returncode == 0:
    job_id = res.stdout.strip().split()[-1]
    print(f"SUCCESS! Job {job_id} submitted.")
    print(f"Demultiplexed files will be in:\n   {DEMUX_DIR}/")
    print("   → barcode01.fastq.gz (~52 reads)")
    print("   → barcode03.fastq.gz (~112 reads)")
    print("   → ...")
    print("   → unclassified.fastq.gz (~245 reads)")
else:
    print("Failed:", res.stderr.strip())

os.unlink(tmp.name)