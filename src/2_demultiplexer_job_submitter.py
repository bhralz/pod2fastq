#!/usr/bin/env python3
import subprocess
import tempfile
import os

# ── SETTINGS ─────────────────────────────────────
OUTPUT_DIR = "../demultiplexed_fastq"

script = f"""#!/bin/bash
#SBATCH -J dorado_demux
#SBATCH --nodes=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=10:00:00
#SBATCH --partition=clara
#SBATCH -w clara[02,04-06,10]
#SBATCH --gpus=v100
#SBATCH --output=slurm_logs/dorado_demux-%j.out
#SBATCH --error=slurm_logs/dorado_demux-%j.err
#SBATCH --mail-user=alizade.behruz@gmail.com
#SBATCH --mail-type=BEGIN,END,FAIL

source $(conda info --base)/etc/profile.d/conda.sh
conda activate POD2FAST

mkdir -p {OUTPUT_DIR}

# Basecall to BAM
dorado basecaller dna_r10.4.1_e8.2_400bps_sup@v5.0.0 ../data \\
    --recursive \\
    --device cuda:0 \\
    --kit-name SQK-RBK114-24 \\
    --min-qscore 6 \\
    --verbose \\
    > {OUTPUT_DIR}/calls.bam

# Demultiplex BAM to FASTQ
dorado demux \\
    --output-dir {OUTPUT_DIR} \\
    --emit-fastq \\
    {OUTPUT_DIR}/calls.bam

echo "Output files:"
ls -lh {OUTPUT_DIR}/
"""

os.makedirs("slurm_logs", exist_ok=True)

tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False)
tmp.write(script)
tmp.close()
os.chmod(tmp.name, 0o755)

res = subprocess.run(['sbatch', tmp.name], capture_output=True, text=True)

if res.returncode == 0:
    print(f"Job submitted: {res.stdout.strip()}")
    print(f"Output will be in: {OUTPUT_DIR}/")
else:
    print(f"Failed: {res.stderr.strip()}")

os.unlink(tmp.name)