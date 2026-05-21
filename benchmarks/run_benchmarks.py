"""Measure fresh CLI processes and resident policy engines on macOS or Linux."""
import argparse
from contextlib import ExitStack
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

from compare_results import INPUTS, ROOT, commands, compare, rust_executable
from generate_inputs import matrix


def measure(cmd, path):
    start = time.perf_counter_ns()
    with subprocess.Popen([*cmd, "--input", path, "--compare"], stdout=subprocess.DEVNULL) as proc:
        _, status, usage = os.wait4(proc.pid, 0)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        proc.returncode = os.waitstatus_to_exitcode(status)
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, proc.args)
    return elapsed, usage.ru_maxrss / (1024 if sys.platform == "darwin" else 1)


def final_atts(run):
    metrics = run["snapshots"][-1]["metrics"]
    classes = metrics["classAtt"]
    return [metrics["overallAtt"], classes["FIRST"], classes["BUSINESS"], classes["ECONOMY"]]


def check_cli(programs, path, runs):
    expected = [(run["name"], final_atts(run)) for run in runs.values()]
    for cmd in programs.values():
        lines = subprocess.check_output([*cmd, "--input", path, "--compare"], text=True)
        rows = [line.rsplit(maxsplit=4) for line in lines.splitlines()[1:]]
        if [(name, list(map(float, values))) for name, *values in rows] != expected:
            raise ValueError(f"{path}: CLI differs from replay")


def request(worker, key, run, verify):
    print(key + ("!" if verify else ""), file=worker.stdin, flush=True)
    ns, tick, overall, classes, *extra = json.loads(worker.stdout.readline())
    atts = [round(value, 2) for value in (overall, *classes)]
    if tick != run["snapshots"][-1]["time"] or atts != final_atts(run):
        raise ValueError(f"{key}: engine differs from replay")
    if verify:
        expected = [[b["passengerId"], int(b["counterId"][1:]), b["startTime"],
                     b["completionTime"]] for b in run["bars"]]
        if extra != [expected]:
            raise ValueError(f"{key}: assignments differ from replay")
    return ns / 1e6


def benchmark(programs, engines, path, load, seed, repeat, writer):
    runs = compare(programs, path)
    check_cli(programs, path, runs)
    ticks = {key: run["snapshots"][-1]["time"] for key, run in runs.items()}
    prefix = [path.name, hashlib.sha256(path.read_bytes()).hexdigest(),
              len(next(iter(runs.values()))["bars"]), load, seed]
    names = list(programs)
    for i in range(repeat + 1):
        for name in (names if i % 2 else names[::-1]):
            ms, rss = measure(programs[name], path)
            if i:
                writer.writerow([*prefix, "cli", "all", sum(ticks.values()), name, i, ms, rss])

    with ExitStack() as stack:
        workers = {}
        for name, cmd in engines.items():
            workers[name] = stack.enter_context(subprocess.Popen(
                [*cmd, path], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
        keys = list(runs)
        for i in range(repeat + 1):
            offset = i % len(keys)
            for key in keys[offset:] + keys[:offset]:
                for name in (names if i % 2 else names[::-1]):
                    ms = request(workers[name], key, runs[key], i == 0)
                    if i:
                        writer.writerow([*prefix, "engine", key, ticks[key], name, i, ms, None])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=int, default=30)
    parser.add_argument("--matrix", action="store_true", help="append 45 controlled workloads")
    parser.add_argument("inputs", nargs="*", type=Path)
    args = parser.parse_args()
    if sys.platform not in ("darwin", "linux") or args.repeat < 1 or not __debug__:
        parser.error("Use macOS or Linux, enabled assertions and a positive repeat count")
    programs = commands()
    engines = {
        "Python": [sys.executable, ROOT / "benchmarks/engine_worker.py"],
        "Rust": [rust_executable("--example", "engine_worker")],
    }
    output = ROOT / "benchmarks/results/samples.csv"
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["input", "sha256", "count", "target_load", "seed", "mode", "policy",
                         "last_tick_sum", "language", "iteration", "elapsed_ms", "peak_rss_kib"])
        cases = [(p, None, None) for p in args.inputs or INPUTS]
        if args.matrix:
            cases.extend(matrix(Path(temp)))
        for case in cases:
            benchmark(programs, engines, *case, args.repeat, writer)
            stream.flush()
    print(platform.platform(), sys.version, subprocess.check_output(["rustc", "-V"], text=True))
    print(output)


if __name__ == "__main__":
    main()
