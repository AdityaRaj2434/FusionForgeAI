"""
Fusion Forge revival launcher — main.py stays byte-identical.

Run the app (from this revival/ directory):
    .venv/bin/streamlit run launcher.py --server.headless true --server.port 8501

Streamlit executes this file; we install the revival adapter first, then
run the original main.py as __main__ in this directory (so its relative
index.html / style.css / script.js reads work exactly as written).
"""

import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))

import revival_adapter

revival_adapter.install()

if __name__ == "__main__":
    runpy.run_path(str(HERE / "main.py"), run_name="__main__")
