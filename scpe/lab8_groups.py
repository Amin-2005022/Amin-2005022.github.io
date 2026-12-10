"""
Lab 08 - Workload Characterization: Step B, summarise and group
Course 0613-310  System Configuration and Performance Evaluation Lab

What this program does
  1. Reads lab8_processes.csv (made by lab8_collect.py).
  2. Summary: mean, median, SD, min, max of CPU time and memory.
  3. Top 10 programs by memory, and a histogram of memory use.
  4. Sorts the programs into K groups with k-means, using CPU time and
     memory (on a log scale), and describes each group.
  5. Saves charts and lab8_groups.csv (every process with its group).

Install once:  pip install psutil numpy matplotlib
Run:           python lab8_groups.py
               python lab8_groups.py lab8_example_processes.csv   (example data)
"""

import csv
import statistics
import sys

import numpy as np
import matplotlib.pyplot as plt

K = 3                      # number of groups
COLORS = ["#0B4F9C", "#B35400", "#2E7D32", "#6A1B9A", "#555555"]


# ----------------------------------------------------------------------------
# 1. Read the data
# ----------------------------------------------------------------------------
def read_csv(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["cpu_s"] = float(r["cpu_s"])
        r["memory_mb"] = float(r["memory_mb"])
        r["threads"] = int(r["threads"])
    return rows


# ----------------------------------------------------------------------------
# 2. Summarise
# ----------------------------------------------------------------------------
def summary(rows):
    print(f"\n{'Parameter':<14} {'Mean':>9} {'Median':>9} {'SD':>9} {'Min':>8} {'Max':>9}")
    print("-" * 62)
    for key, label in (("cpu_s", "CPU time (s)"), ("memory_mb", "Memory (MB)"),
                       ("threads", "Threads")):
        v = [r[key] for r in rows]
        print(f"{label:<14} {statistics.mean(v):>9.1f} {statistics.median(v):>9.1f} "
              f"{statistics.stdev(v):>9.1f} {min(v):>8.1f} {max(v):>9.1f}")
    mem = [r["memory_mb"] for r in rows]
    if statistics.median(mem) > 0:
        print(f"\nMean memory is {statistics.mean(mem) / statistics.median(mem):.1f} "
              "times the median: a few big programs pull the mean up.")


def top10(rows):
    print("\nTop 10 programs by memory:")
    top = sorted(rows, key=lambda r: r["memory_mb"], reverse=True)[:10]
    for i, r in enumerate(top, 1):
        print(f"  {i:>2}. {r['name']:<28} {r['memory_mb']:>8.1f} MB  {r['cpu_s']:>8.1f} s CPU")
    total = sum(r["memory_mb"] for r in rows)
    share = sum(r["memory_mb"] for r in top) / total * 100
    print(f"  These 10 use {share:.0f}% of all memory used by the "
          f"{len(rows)} processes.")


# ----------------------------------------------------------------------------
# 3. k-means, written out so you can follow every step
# ----------------------------------------------------------------------------
def kmeans_once(points, k, rng, rounds=100):
    # start: pick k random processes as the first centres
    centres = points[rng.choice(len(points), k, replace=False)].copy()
    for _ in range(rounds):
        # step 1: give every point to its nearest centre
        distance = np.linalg.norm(points[:, None, :] - centres[None, :, :], axis=2)
        group = distance.argmin(axis=1)
        # step 2: move every centre to the middle of its group
        new = np.array([points[group == g].mean(axis=0) if (group == g).any()
                        else centres[g] for g in range(k)])
        if np.allclose(new, centres):          # nothing moved: finished
            break
        centres = new
    spread = sum(((points[group == g] - centres[g]) ** 2).sum() for g in range(k))
    return group, centres, spread


def kmeans(points, k, tries=10):
    """Run k-means from 10 different starts and keep the tightest grouping."""
    rng = np.random.default_rng(8)
    best = min((kmeans_once(points, k, rng) for _ in range(tries)),
               key=lambda result: result[2])
    return best[0], best[1]


def describe_groups(rows, group):
    print(f"\nThe {K} groups found by k-means:")
    print(f"{'Group':<6} {'Count':>6} {'Median CPU (s)':>15} {'Median mem (MB)':>16}  Examples")
    print("-" * 80)
    # number the groups from light to heavy, by median memory
    order = sorted(range(K), key=lambda g: statistics.median(
        r["memory_mb"] for r, gg in zip(rows, group) if gg == g))
    rename = {old: new for new, old in enumerate(order, 1)}
    for g in order:
        members = [r for r, gg in zip(rows, group) if gg == g]
        names = []
        for r in sorted(members, key=lambda r: r["memory_mb"], reverse=True):
            if r["name"] not in names:
                names.append(r["name"])
        print(f"{rename[g]:<6} {len(members):>6} "
              f"{statistics.median(r['cpu_s'] for r in members):>15.1f} "
              f"{statistics.median(r['memory_mb'] for r in members):>16.1f}  "
              f"{', '.join(names[:3])}")
    print("\nNow give each group a name in your report, e.g. 'tiny background"
          " services', 'busy apps'.")
    return np.array([rename[g] for g in group])


# ----------------------------------------------------------------------------
# 4. Charts and output file
# ----------------------------------------------------------------------------
def plots(rows, group):
    plt.rcParams.update({"font.size": 13, "font.weight": "bold",
                         "axes.labelweight": "bold", "axes.titleweight": "bold"})
    mem = np.array([r["memory_mb"] for r in rows])
    cpu = np.array([r["cpu_s"] for r in rows])

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(mem, bins=30, color=COLORS[0], edgecolor="white")
    ax.set_xlabel("Memory used (MB)")
    ax.set_ylabel("Number of processes")
    ax.set_title("Most programs are small, a few are big")
    fig.tight_layout()
    fig.savefig("lab8_histogram.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6))
    for g in range(1, K + 1):
        sel = group == g
        ax.scatter(cpu[sel] + 0.01, mem[sel] + 0.1, s=50, color=COLORS[g - 1],
                   label=f"Group {g} ({sel.sum()})", alpha=0.8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("CPU time (s, log scale)")
    ax.set_ylabel("Memory (MB, log scale)")
    ax.set_title(f"Processes sorted into {K} groups by k-means")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig("lab8_groups.png", dpi=150)
    plt.close(fig)
    print("\nSaved charts: lab8_histogram.png, lab8_groups.png")


def save_csv(rows, group):
    with open("lab8_groups.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "cpu_s", "memory_mb", "threads", "group"])
        for r, g in zip(rows, group):
            w.writerow([r["name"], r["cpu_s"], r["memory_mb"], r["threads"], g])
    print("Saved every process with its group to lab8_groups.csv")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "lab8_processes.csv"
    rows = read_csv(path)
    print("=" * 62)
    print("LAB 08: CHARACTERIZING THE WORKLOAD")
    print("=" * 62)
    print(f"File: {path}   Processes: {len(rows)}")
    summary(rows)
    top10(rows)

    # log scale: so one huge program does not squash all the small ones
    points = np.column_stack([np.log10([r["cpu_s"] + 0.01 for r in rows]),
                              np.log10([r["memory_mb"] + 0.1 for r in rows])])
    # scaling: give CPU and memory the same weight (mean 0, SD 1 for each)
    points = (points - points.mean(axis=0)) / points.std(axis=0)
    group, _ = kmeans(points, K)
    group = describe_groups(rows, group)
    plots(rows, group)
    save_csv(rows, group)


if __name__ == "__main__":
    main()
