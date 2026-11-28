import importlib.util
import os
from pathlib import Path

os.environ["PUBLISHER"] = "memory"

ROOT = Path(__file__).resolve().parents[3]
os.environ["CONTRACTS_DIR"] = str(ROOT / "contracts")


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "mock_generator", ROOT / "services/mock_lightspeed/app/generator.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen = _load_generator()
