"""Generate repeatable mixed-class traffic on stdout."""
import argparse
import random

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=250)
    parser.add_argument("--seed", type=int, default=30)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    print("passenger_id,arrival_time,class,service_time")
    for i in range(1, args.count + 1):
        print(i, rng.randrange(100), rng.randint(1, 3), rng.randint(1, 12), sep=",")


def controlled(count, seed, load):
    """Pair service times to keep total work at 6 * count across seeds."""
    if count < 2 or count % 2 or load <= 0:
        raise ValueError("Use an even count >= 2 and a positive load")
    rng = random.Random(seed)
    services = []
    for _ in range(count // 2):
        service = rng.randint(1, 11)
        services.extend([service, 12 - service])
    rng.shuffle(services)
    horizon = round(sum(services) / (5 * load))
    rows = ["passenger_id,arrival_time,class,service_time"]
    for i, service in enumerate(services):
        fraction = (0, 1)[i] if i < 2 else rng.random()
        rows.append(f"{i+1},{round(fraction * horizon)},{rng.randint(1, 3)},{service}")
    return "\n".join(rows) + "\n"


def matrix(directory):
    cases = []
    for count in (10, 50, 100, 250, 500):
        for load in (0.8, 1.2, 2.4):
            for seed in (30, 31, 32):
                path = directory / f"n{count}_load{load}_seed{seed}.csv"
                path.write_text(controlled(count, seed, load), encoding="utf-8")
                cases.append((path, load, seed))
    random.Random(30).shuffle(cases)
    return cases
