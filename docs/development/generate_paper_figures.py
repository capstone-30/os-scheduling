"""Generate the two paper figures from simulation traces and recorded CLI timings."""
import csv
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent.parent


def differences(filename):
    data = subprocess.check_output(
        [sys.executable, ROOT / "python/main.py", "--input", ROOT / "inputs" / filename, "--json"]
    )
    runs = json.loads(data)["runs"]
    sjf, hybrid = [
        {p["passengerId"]: p for p in runs[k]["bars"]} for k in ("sjf", "hybrid")
    ]
    assert sjf.keys() == hybrid.keys() and len(sjf) == 50
    return [sum(sjf[i][field] != hybrid[i][field] for i in sjf)
            for field in ("counterId", "startTime")]


INPUTS = ("input_light.txt", "input.txt", "input_heavy.txt")
LOADS = ("0.65", "1.31", "2.61")
OUT = DOCS / "figures"


def assignment_chart():
    rows = [differences(name) for name in INPUTS]
    fig, ax = plt.subplots(figsize=(3.45, 1.72), layout="constrained")
    for values, offset, label, color, hatch in zip(
        zip(*rows), (-0.18, 0.18), ("Counter", "Start time"),
        ("#214e72", "#da8231"), ("", "///")
    ):
        bars = ax.bar([i + offset for i in range(3)], values, 0.34,
                      label=label, color=color, edgecolor="white", hatch=hatch)
        ax.bar_label(bars, padding=1)
    ax.set_xticks(range(3), LOADS)
    ax.set(xlabel="Load", ylabel="Passengers (of 50)", ylim=(0, 52))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dddddd", linewidth=0.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    fig.savefig(OUT / "assignment_changes.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def timing_chart():
    with (DOCS / "benchmark_samples.csv").open(encoding="utf-8", newline="") as stream:
        samples = list(csv.DictReader(stream))
    fig, axes = plt.subplots(1, 2, figsize=(3.45, 1.72), layout="constrained")
    for ax, language in zip(axes, ("Python", "Rust")):
        for i, name in enumerate(INPUTS):
            values = [float(row["elapsed_ms"]) for row in samples
                      if row["mode"] == "cli" and row["language"] == language and row["input"] == name]
            assert len(values) == 30
            # Deterministic horizontal offsets keep repeated observations visible.
            offsets = [((j * 7) % 30 - 14.5) * 0.016 for j in range(30)]
            ax.scatter([i + dx for dx in offsets], values, s=9, color="#214e72",
                       linewidths=0, alpha=0.75)
            ax.hlines(median(values), i - 0.33, i + 0.33,
                      color="#bf5316", linewidth=1.5, zorder=3)
        ax.set_title(language, fontsize=8, weight="bold")
        ax.set_xticks(range(3), LOADS)
        ax.set(xlim=(-0.5, 2.5), xlabel="Load")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dddddd", linewidth=0.5)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Elapsed time (ms)")
    fig.savefig(OUT / "elapsed_time.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def main():
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 8, "pdf.fonttype": 42})
    OUT.mkdir(exist_ok=True)
    assignment_chart()
    timing_chart()


if __name__ == "__main__":
    main()
