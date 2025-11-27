#!/usr/bin/env python3

import subprocess
from pathlib import Path
from tqdm import tqdm

class DoradoBasecaller:
    def __init__(self, model: str = "dna_r10.4.1_e8.2_400bps_hac@v5.0.0"):
        """
        Uses conda-installed Dorado (assumes it's in PATH via conda activate)
        """
        # Check if dorado is available
        result = subprocess.run(["which", "dorado"], capture_output=True, text=True)
        if result.returncode != 0:
            raise FileNotFoundError(
                "Dorado not found in PATH. Make sure you've activated the conda environment."
            )
        
        self.dorado_bin = "dorado"
        self.model = model
        print(f"Found Dorado at: {result.stdout.strip()}")
        
        # Download model if not already present
        self._download_model()
    
    def _download_model(self):
        """Download the basecalling model if not present"""
        print(f"Checking/downloading model: {self.model}")
        result = subprocess.run(
            ["dorado", "download", "--model", self.model],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            print(f"Warning: Model download failed. It may already exist.")
            print(result.stderr)

    def basecall_pod5(self, pod5_path: Path, output_fastq: Path) -> None:
        """
        Run dorado basecaller on a single pod5 file.
        """
        output_fastq.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            self.dorado_bin,
            "basecaller",
            self.model,
            str(pod5_path),
            "--device", "cuda:0",
            "--emit-fastq",
            "--recursive"
        ]

        with open(output_fastq, "w") as outfile:
            result = subprocess.run(
                cmd,
                stdout=outfile,
                stderr=subprocess.PIPE,
                text=True
            )

        if result.returncode != 0:
            raise RuntimeError(f"Dorado failed on {pod5_path}\n{result.stderr}")

        # Compress
        subprocess.run(["gzip", str(output_fastq)], check=True)


def main():
    script_dir = Path(__file__).parent.resolve()
    data_dir = script_dir.parent / "data"
    processed_dir = script_dir.parent / "processed"
    processed_dir.mkdir(exist_ok=True)

    pod5_files = sorted(data_dir.glob("*.pod5"))
    if not pod5_files:
        print("No .pod5 files found in ../data/")
        return

    basecaller = DoradoBasecaller()
    print(f"Using model: {basecaller.model}")
    print(f"Input dir: {data_dir}")
    print(f"Output dir: {processed_dir}")
    print(f"Found {len(pod5_files)} .pod5 files\n")

    for pod5_file in tqdm(pod5_files, desc="Basecalling", unit="file"):
        stem = pod5_file.stem
        output_fastq = processed_dir / f"{stem}.fastq"
        output_gz = processed_dir / f"{stem}.fastq.gz"
        
        if output_gz.exists():
            tqdm.write(f"Skipping (already exists): {output_gz.name}")
            continue

        try:
            basecaller.basecall_pod5(pod5_file, output_fastq)
            tqdm.write(f"Done: {output_gz.name}")
        except Exception as e:
            tqdm.write(f"Failed {pod5_file.name}: {e}")

    print("\nAll done! FastQs are in ../processed/")


if __name__ == "__main__":
    main()