"""Compare full replay data, including intermediate states and events."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INPUTS = [ROOT / "inputs" / name for name in ("input_light.txt", "input.txt", "input_heavy.txt")]


def commands():
    subprocess.run(["cargo", "build", "--locked", "--release"], cwd=ROOT / "rust", check=True)
    binary = "skyport.exe" if sys.platform == "win32" else "skyport"
    return {
        "Python": [sys.executable, str(ROOT / "python/main.py")],
        "Rust": [str(ROOT / "rust/target/release" / binary)],
    }


def compare(programs, path):
    a, b = [json.loads(subprocess.check_output([*cmd, "--input", path, "--json"]))
            for cmd in programs.values()]
    if a != b:
        for key, run in a["runs"].items():
            other = b["runs"].get(key, {})
            for i, (x, y) in enumerate(zip(run["snapshots"], other.get("snapshots", []))):
                if x != y:
                    raise SystemExit(f"{path}: {key} snapshot {i} differs at tick {x['time']}")
            if run != other:
                raise SystemExit(f"{path}: {key} results differ")
        raise SystemExit(f"{path}: scheduler metadata differs")
    print(path.name, *(f"{key}={run['att']:.2f}" for key, run in a["runs"].items()))
    return a["runs"]


if __name__ == "__main__":
    programs = commands()
    for path in list(map(Path, sys.argv[1:])) or INPUTS:
        compare(programs, path)
