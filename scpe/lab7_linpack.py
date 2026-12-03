"""
Lab 07 - Popular Benchmarks: a LINPACK-style GFLOPS test
Course 0613-310  System Configuration and Performance Evaluation Lab

What this program does
  1. Solves Ax = b (the LINPACK problem) with NumPy for several matrix sizes n.
  2. Counts the floating-point operations: 2/3 n^3 + 2 n^2.
  3. GFLOPS = operations / time / 1e9, with mean, SD and 95% CI over RUNS runs.
  4. Compares pure Python matrix multiplication (Lab 03) with NumPy.
  5. Compares the best result with the CPU's theoretical peak.

Install once:  pip install numpy scipy matplotlib psutil
Run:           python lab7_linpack.py
Close other programs first: measure on an idle system.
"""

import csv
import os
import platform
import statistics
import time

import numpy as np
from scipy import stats
import matplotlib.pyplot as plt

SIZES = [250, 500, 1000, 2000, 3000]   # matrix sizes n
RUNS = 5                               # timed runs per size
PY_N = 120                             # size for the pure Python comparison

# Theoretical peak = cores x GHz x FLOPs per cycle.
# 0 means "detect automatically"; type your own CPU's values to be exact.
CORES = 0
CPU_GHZ = 0.0
FLOPS_PER_CYCLE = 16    # 16 for most modern Intel/AMD CPUs (AVX2 + FMA, double)


# ----------------------------------------------------------------------------
# 1. The LINPACK problem: solve Ax = b
# ----------------------------------------------------------------------------
def linpack_flops(n):
    """Operations needed to solve an n x n system (LU factorisation + solve)."""
    return 2 / 3 * n ** 3 + 2 * n ** 2


def time_solve(n, seed):
    """Make a random system, solve it, check the answer, return seconds."""
    rng = np.random.default_rng(seed)
    a = rng.random((n, n))
    b = rng.random(n)
    start = time.perf_counter()
    x = np.linalg.solve(a, b)
    elapsed = time.perf_counter() - start
    residual = np.linalg.norm(a @ x - b) / np.linalg.norm(b)
    assert residual < 1e-6, "wrong answer - the timing would be meaningless"
    return elapsed


def describe(values):
    """Mean, SD and 95% CI half-width (t-distribution, as in Lab 05)."""
    n = len(values)
    mean = statistics.mean(values)
    sd = statistics.stdev(values)
    half = stats.t.ppf(0.975, n - 1) * sd / n ** 0.5
    return mean, sd, half


def run_linpack():
    print(f"{'n':>6} {'operations':>14} {'mean time (s)':>14} {'GFLOPS':>9} "
          f"{'SD':>7} {'95% CI':>18}")
    print("-" * 73)
    results = []
    for n in SIZES:
        time_solve(n, seed=0)                       # warm-up, not timed
        times = [time_solve(n, seed=run) for run in range(1, RUNS + 1)]
        gflops = [linpack_flops(n) / t / 1e9 for t in times]
        mean, sd, half = describe(gflops)
        results.append({"n": n, "times": times, "gflops": gflops,
                        "mean": mean, "sd": sd, "half": half})
        print(f"{n:>6} {linpack_flops(n):>14.3e} {statistics.mean(times):>14.4f} "
              f"{mean:>9.2f} {sd:>7.2f}   [{mean - half:6.2f}, {mean + half:6.2f}]")
    return results


# ----------------------------------------------------------------------------
# 2. Same work, different software: pure Python vs NumPy
# ----------------------------------------------------------------------------
def python_matmul(a, b):
    """Triple loop from Lab 03."""
    n = len(a)
    c = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            total = 0.0
            for k in range(n):
                total += a[i][k] * b[k][j]
            c[i][j] = total
    return c


def compare_python_numpy():
    n = PY_N
    rng = np.random.default_rng(7)
    a, b = rng.random((n, n)), rng.random((n, n))
    flops = 2 * n ** 3                             # n^3 multiplies + n^3 adds

    start = time.perf_counter()
    c_py = python_matmul(a.tolist(), b.tolist())
    t_py = time.perf_counter() - start

    a @ b                                           # warm-up
    reps = 50
    start = time.perf_counter()
    for _ in range(reps):
        c_np = a @ b
    t_np = (time.perf_counter() - start) / reps

    assert np.allclose(c_py, c_np), "the two results must match"
    g_py, g_np = flops / t_py / 1e9, flops / t_np / 1e9
    print(f"\nMatrix multiplication, n = {n}  ({flops:.2e} operations)")
    print(f"  Pure Python : {t_py:10.4f} s   {g_py:10.4f} GFLOPS")
    print(f"  NumPy       : {t_np:10.6f} s   {g_np:10.2f} GFLOPS")
    print(f"  NumPy is about {t_py / t_np:,.0f} times faster on the same machine")
    return g_py, g_np


# ----------------------------------------------------------------------------
# 3. Theoretical peak and efficiency
# ----------------------------------------------------------------------------
def detect_cpu():
    cores, ghz = CORES, CPU_GHZ
    try:
        import psutil
        if not cores:
            cores = psutil.cpu_count(logical=False) or os.cpu_count()
        if not ghz:
            freq = psutil.cpu_freq()
            if freq and freq.max:
                ghz = freq.max / 1000
            elif freq and freq.current:
                ghz = freq.current / 1000
    except ImportError:
        pass
    cores = cores or os.cpu_count() or 1
    ghz = ghz or 2.5
    return cores, ghz


def peak_report(best):
    cores, ghz = detect_cpu()
    peak = cores * ghz * FLOPS_PER_CYCLE
    print(f"\nCPU: {platform.processor() or platform.machine()}")
    print(f"Theoretical peak = {cores} cores x {ghz:.2f} GHz x "
          f"{FLOPS_PER_CYCLE} FLOPs/cycle = {peak:.1f} GFLOPS")
    print(f"Best measured    = {best:.1f} GFLOPS")
    print(f"Efficiency       = {best / peak * 100:.1f} % of peak")
    return cores, ghz, peak


# ----------------------------------------------------------------------------
# 4. Save and plot
# ----------------------------------------------------------------------------
def save_csv(results):
    with open("lab7_linpack.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "run", "time_s", "gflops"])
        for r in results:
            for i, (t, g) in enumerate(zip(r["times"], r["gflops"]), 1):
                w.writerow([r["n"], i, f"{t:.6f}", f"{g:.3f}"])
    print("\nSaved the runs to lab7_linpack.csv")


def plot(results, peak):
    plt.rcParams.update({"font.size": 14, "font.weight": "bold",
                         "axes.labelweight": "bold", "axes.titleweight": "bold"})
    fig, ax = plt.subplots(figsize=(9, 5.5))
    labels = [str(r["n"]) for r in results]
    ax.bar(labels, [r["mean"] for r in results],
           yerr=[r["half"] for r in results], capsize=8, color="#0B4F9C")
    ax.axhline(peak, color="#B35400", linestyle="--", linewidth=2.5)
    ax.text(len(labels) - 1, peak, f"peak {peak:.0f}", color="#B35400",
            ha="right", va="bottom", fontweight="bold")
    ax.set_xlabel("Matrix size n")
    ax.set_ylabel("GFLOPS (mean, 95% CI)")
    ax.set_title("LINPACK-style benchmark: np.linalg.solve")
    ax.set_ylim(0, peak * 1.15)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig("lab7_linpack.png", dpi=150)
    print("Saved the chart to lab7_linpack.png")


def main():
    print("=" * 73)
    print("LAB 07: LINPACK-STYLE BENCHMARK  -  SOLVING Ax = b")
    print("=" * 73)
    print(f"Sizes = {SIZES}, runs per size = {RUNS}\n")
    results = run_linpack()
    compare_python_numpy()
    best = max(r["mean"] for r in results)
    _, _, peak = peak_report(best)
    save_csv(results)
    plot(results, peak)


if __name__ == "__main__":
    main()
