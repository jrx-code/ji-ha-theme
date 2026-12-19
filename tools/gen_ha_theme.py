"""Compatibility entry point for DESIGN_ROOT OUTPUT.yaml."""
import shutil
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    root, output = map(Path, sys.argv[1:])
    subprocess.run([sys.executable, root/"tools/build.py"], check=True)
    shutil.copyfile(root/"generated/ji-engineering.yaml", output)
