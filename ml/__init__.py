"""PlantDoc AI — ML Subsystem (Root Forwarder)

Enables execution from project root:
python -m ml.training.train
python -m ml.evaluation.evaluate
python -m ml.inference.predict
"""

import os
import sys
from pathlib import Path

# Add backend directory to sys.path so backend.ml is accessible as ml
BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
