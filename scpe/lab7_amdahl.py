"""
Lab 07 - Speedup and Amdahl's Law
Course 0613-310  System Configuration and Performance Evaluation Lab

What this program does
  1. Runs a prime-counting job with 1, 2, 4, ... worker processes.
     Part of the job is serial (only one core can do it), the rest is split.
  2. Measures speedup S(N) = T(1) / T(N) and efficiency S(N) / N.
  3. Estimates the parallel fraction p and compares with Amdahl's Law:
         S(N) = 1 / ((1 - p) + p / N)        maximum = 1 / (1 - p)
  4. Uses a t-test (Lab 06) to check that 2 workers are really faster than 1.

Install once:  pip install numpy scipy matplotlib
Run:           python lab7_amdahl.py
Close other programs first: measure on an idle system.
"""

import csv
import os
import statistics
import time
from multiprocessing import Pool

from scipy import stats
from scipy.optimize import minimize_scalar
import matplotlib.pyplot as plt

LIMIT = 1_500_000      # count primes below this number (the parallel part)
SERIAL_LIMIT = 200_000 # extra work that only one core may do (the serial part)
BLOCKS = 64            # the parallel part is cut into this many pieces
RUNS = 5               # timed runs per number of workers
ALPHA = 0.05


# ----------------------------------------------------------------------------
# The work: count primes by trial division (pure CPU work, no memory traffic)
# ----------------------------------------------------------------------------
def is_prime(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def count_primes(numbers):
    return sum(1 for n in numbers if is_prime(n))


def serial_part():
    """Stands for the steps that cannot be split: reading input, combining
    results, writing output. It always runs on ONE core."""
    return count_primes(range(SERIAL_LIMIT, 2 * SERIAL_LIMIT))


def run_job(workers):
    """Serial part, then the parallel part split across `workers` processes."""
    start = time.perf_counter()
    serial = serial_part()
    # cut the range into many small blocks; a free worker takes the next block,
    # so no worker sits idle while another still has a lot to do
    step = LIMIT // BLOCKS
    blocks = [range(max(2, i), min(i + step, LIMIT)) for i in range(0, LIMIT, step)]
    if workers == 1:
        parallel = sum(count_primes(b) for b in blocks)
    else:
        with Pool(workers) as pool:
            parallel = sum(pool.map(count_primes, blocks, chunksize=1))
    elapsed = time.perf_counter() - start
    return elapsed, serial + parallel


# ----------------------------------------------------------------------------
# Amdahl's Law
# ----------------------------------------------------------------------------
def amdahl(p, n):
    return 1 / ((1 - p) + p / n)


def p_from_speedup(s, n):
    """Solve Amdahl's Law for p, given one measured speedup s with n workers."""
    return (1 - 1 / s) / (1 - 1 / n)


def fit_p(counts, speedups):
    """The p that makes Amdahl's curve fit all measured speedups best."""
    def error(p):
        return sum((amdahl(p, n) - s) ** 2 for n, s in zip(counts, speedups))
    return minimize_scalar(error, bounds=(0, 1), method="bounded").x


def worker_counts():
    cores = os.cpu_count() or 1
    counts = [1]
    while counts[-1] * 2 <= cores:
        counts.append(counts[-1] * 2)
    if counts[-1] != cores:
        counts.append(cores)
    return counts, cores


# ----------------------------------------------------------------------------
# Main experiment
# ----------------------------------------------------------------------------
def main():
    counts, cores = worker_counts()
    print("=" * 70)
    print("LAB 07: SPEEDUP AND AMDAHL'S LAW  -  PARALLEL PRIME COUNTING")
    print("=" * 70)
    print(f"Logical CPUs = {cores}, workers tested = {counts}, runs = {RUNS}")

    run_job(1)                                      # warm-up, not timed
    times, answer = {}, None
    for n in counts:
        times[n] = []
        for _ in range(RUNS):
            t, result = run_job(n)
            answer = answer or result
            assert result == answer, "every run must find the same primes"
            times[n].append(t)

    t1 = statistics.mean(times[1])
    start = time.perf_counter()
    serial_part()
    t_serial = time.perf_counter() - start
    speedups = {n: t1 / statistics.mean(times[n]) for n in counts}

    print(f"\nPrimes found = {answer}")
    print(f"Serial part alone takes {t_serial:.3f} s of the {t1:.3f} s "
          f"-> true serial share = {t_serial / t1 * 100:.1f} %\n")
    print(f"{'Workers':>7} {'mean time (s)':>14} {'SD (s)':>8} {'Speedup':>8} "
          f"{'Efficiency':>11} {'p from this N':>14}")
    print("-" * 70)
    for n in counts:
        p_here = "-" if n == 1 else f"{p_from_speedup(speedups[n], n):.3f}"
        print(f"{n:>7} {statistics.mean(times[n]):>14.3f} "
              f"{statistics.stdev(times[n]):>8.3f} {speedups[n]:>8.2f} "
              f"{speedups[n] / n * 100:>10.0f}% {p_here:>14}")

    # Estimate p and predict
    many = [n for n in counts if n > 1]
    if many:
        p = fit_p(many, [speedups[n] for n in many])
        print(f"\nBest-fit parallel fraction p = {p:.3f}  "
              f"(serial part = {(1 - p) * 100:.1f} %)")
        print("Amdahl predictions with this p:")
        for n in (2, 4, 8, 16, 64):
            print(f"  {n:>3} workers -> speedup {amdahl(p, n):5.2f}")
        print(f"  limit (infinite workers) = 1 / (1 - p) = {1 / (1 - p):.2f}")

        # t-test from Lab 06: is 2 workers really faster than 1?
        a, b = times[1], times[2]
        t, pv = stats.ttest_ind(a, b, equal_var=False)
        print(f"\nWelch t-test, 1 vs 2 workers: t = {t:.2f}, p = {pv:.3g}")
        print("  p < 0.05 -> reject H0: the speedup is real" if pv < ALPHA
              else "  p >= 0.05 -> cannot reject H0: no clear speedup")
    else:
        p = None
        print("\nOnly 1 CPU: no parallel speedup is possible on this machine.")

    save_csv(times)
    plot(counts, speedups, p, cores)


def save_csv(times):
    with open("lab7_amdahl.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workers", "run", "time_s"])
        for n, ts in times.items():
            for i, t in enumerate(ts, 1):
                w.writerow([n, i, f"{t:.4f}"])
    print("\nSaved the runs to lab7_amdahl.csv")


def plot(counts, speedups, p, cores):
    plt.rcParams.update({"font.size": 14, "font.weight": "bold",
                         "axes.labelweight": "bold", "axes.titleweight": "bold"})
    fig, ax = plt.subplots(figsize=(9, 5.5))
    top = max(16, cores)
    ns = list(range(1, top + 1))
    ax.plot(ns, ns, color="gray", linestyle=":", linewidth=2, label="ideal: S = N")
    if p is not None:
        ax.plot(ns, [amdahl(p, n) for n in ns], color="#0B4F9C", linewidth=3,
                label=f"Amdahl, p = {p:.2f}")
        ax.axhline(1 / (1 - p), color="#B35400", linestyle="--", linewidth=2,
                   label=f"limit 1/(1-p) = {1 / (1 - p):.1f}")
    ax.plot(counts, [speedups[n] for n in counts], "o", color="#B35400",
            markersize=12, label="measured")
    ax.set_xlabel("Workers N")
    ax.set_ylabel("Speedup S(N)")
    ax.set_title("Measured speedup vs Amdahl's Law")
    ax.set_xlim(0.5, top + 0.5)
    ax.set_ylim(0, min(top, (1 / (1 - p) if p else top) * 1.3) + 1)
    ax.legend(loc="upper left", frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig("lab7_amdahl.png", dpi=150)
    print("Saved the chart to lab7_amdahl.png")


if __name__ == "__main__":      # required for multiprocessing on Windows
    main()
