"""Summarize each fixed input separately, without pooling seeds or policies."""
import csv
from collections import defaultdict
from math import comb
from pathlib import Path
from statistics import median, quantiles
import sys


def describe(values):
    data = sorted(values)
    n = len(data)
    q1, _, q3 = quantiles(data, method="inclusive")
    # Largest symmetric order-statistic cutoff with >=95% coverage.
    tail = 0
    k = 0
    while 40 * (tail + comb(n, k)) <= 2**n:
        tail += comb(n, k)
        k += 1
    low, high = (data[k-1], data[-k]) if k else ("", "")
    return [median(data), q1, q3, q3-q1, low, high]


def summarize(source, target):
    groups = defaultdict(dict)
    fields = ["input", "mode", "policy", "language"]
    with source.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = tuple(row[f] for f in fields)
            iteration = int(row["iteration"])
            if iteration in groups[key]:
                raise ValueError(f"Duplicate iteration for {key}")
            groups[key][iteration] = row
    if not groups:
        raise ValueError("No observations")
    expected = {(name, mode, policy, language)
                for name in {key[0] for key in groups}
                for mode, policies in (("cli", ["all"]), ("engine", ["fcfs", "priority", "sjf", "hybrid"]))
                for policy in policies for language in ("Python", "Rust")}
    if set(groups) != expected:
        raise ValueError("Missing or unexpected input, mode, policy or implementation")
    n = len(next(iter(groups.values())))
    if n < 2 or any(set(rows) != set(range(1, n+1)) for rows in groups.values()):
        raise ValueError("Expected complete groups with at least two observations")
    ratios = defaultdict(list)
    with target.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow([*fields, "metric", "n", "median", "q1", "q3", "iqr", "ci_low", "ci_high"])
        for key, rows in sorted(groups.items()):
            name, mode, _, language = key
            if mode == "cli":
                # The runner starts with Python on odd iterations and Rust on even ones.
                times = [float(rows[i]["elapsed_ms"]) for i in range(1, n + 1)]
                first, second = median(times[::2]), median(times[1::2])
                if language == "Rust":
                    first, second = second, first
                ratios[language].append(second / first)
                print(f"{name} {language} CLI first={first:.3f} ms second={second:.3f} ms")
            for metric in ("elapsed_ms", "peak_rss_kib"):
                if mode == "engine" and metric == "peak_rss_kib":
                    continue
                stats = describe([float(row[metric]) for row in rows.values()])
                writer.writerow([*key, metric, n, *[round(x, 9) if x != "" else "" for x in stats]])
    for language, values in ratios.items():
        print(f"{language} CLI slower second: {sum(r > 1 for r in values)}/{len(values)}, "
              f"median change {median(values) - 1:+.1%}")


if __name__ == "__main__":
    source = Path(sys.argv[1])
    summarize(source, source.with_name(source.stem + "_summary.csv"))
