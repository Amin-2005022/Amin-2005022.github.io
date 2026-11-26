"""
Lab 06 - Comparing Two Alternatives: the t-test
Course: 0613-310 System Configuration and Performance Evaluation Lab

Question: is selection sort really faster than insertion sort,
          or is the difference just run-to-run noise?

Each run creates a new random list and times BOTH algorithms on that same list.
The program then:
  - summarizes each algorithm (mean, SD, 95% confidence interval)
  - runs an UNPAIRED t-test (Welch) by hand and checks it with SciPy
  - runs a PAIRED t-test by hand and checks it with SciPy
  - decides at significance level alpha = 0.05
  - saves the times to a CSV file and draws a chart

Before the first run:   pip install numpy scipy matplotlib
"""
import csv
import math
import time
import random
import statistics

from scipy import stats
import matplotlib.pyplot as plt

SIZE = 2000        # numbers in each list to sort
RUNS = 30          # number of runs for each algorithm
ALPHA = 0.05       # significance level (5%)


# ---------------------------------------------------------------- algorithms
def insertion_sort(data):
    a = data[:]
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a


def selection_sort(data):
    a = data[:]
    n = len(a)
    for i in range(n):
        smallest = i
        for j in range(i + 1, n):
            if a[j] < a[smallest]:
                smallest = j
        a[i], a[smallest] = a[smallest], a[i]
    return a


def time_once(func, data):
    start = time.perf_counter()
    result = func(data)
    elapsed = time.perf_counter() - start
    assert result == sorted(data), "the algorithm did not sort correctly"
    return elapsed


# ---------------------------------------------------------------- measurement
def measure():
    print(f"{'Run':<5}{'Insertion (s)':>15}{'Selection (s)':>15}{'Difference (s)':>17}")
    print("-" * 52)
    warm = [random.random() for _ in range(SIZE)]
    insertion_sort(warm)                  # warm-up runs, not recorded
    selection_sort(warm)

    a_times, b_times = [], []
    for run in range(1, RUNS + 1):
        random.seed(run)                  # run i always gets the same list
        data = [random.random() for _ in range(SIZE)]
        if run % 2:                       # alternate the order to be fair
            a = time_once(insertion_sort, data)
            b = time_once(selection_sort, data)
        else:
            b = time_once(selection_sort, data)
            a = time_once(insertion_sort, data)
        a_times.append(a)
        b_times.append(b)
        print(f"{run:<5}{a:>15.4f}{b:>15.4f}{a - b:>17.4f}")
    return a_times, b_times


# ---------------------------------------------------------------- statistics
def describe(name, data):
    n = len(data)
    mean = statistics.mean(data)
    sd = statistics.stdev(data)
    half = stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n)
    print(f"{name:<11} mean = {mean:.4f} s   SD = {sd:.4f} s   "
          f"95% CI = [{mean - half:.4f}, {mean + half:.4f}]")
    return mean, sd


def unpaired_t_test(a, b):
    """Welch's t-test: two independent samples, variances may differ."""
    n1, n2 = len(a), len(b)
    m1, m2 = statistics.mean(a), statistics.mean(b)
    v1, v2 = statistics.variance(a), statistics.variance(b)
    se = math.sqrt(v1 / n1 + v2 / n2)
    t = (m1 - m2) / se
    df = (v1 / n1 + v2 / n2) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    p = 2 * stats.t.sf(abs(t), df)
    return t, df, p


def paired_t_test(a, b):
    """Paired t-test: the same input list was used for both algorithms."""
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean_d = statistics.mean(d)
    sd_d = statistics.stdev(d)
    t = mean_d / (sd_d / math.sqrt(n))
    df = n - 1
    p = 2 * stats.t.sf(abs(t), df)
    half = stats.t.ppf(0.975, df) * sd_d / math.sqrt(n)
    return t, df, p, mean_d, half


def decide(p):
    if p < ALPHA:
        return f"p = {p:.4g} < {ALPHA}  ->  reject H0: the difference is significant"
    return f"p = {p:.4g} >= {ALPHA}  ->  cannot reject H0: no significant difference"


# ---------------------------------------------------------------- output
def save_csv(a, b):
    with open("lab6_ttest_times.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["run", "insertion_s", "selection_s"])
        for run, (x, y) in enumerate(zip(a, b), start=1):
            writer.writerow([run, f"{x:.6f}", f"{y:.6f}"])
    print("\nSaved the times to lab6_ttest_times.csv")


def plot(a, b):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    ax1.boxplot([a, b])
    ax1.set_xticks([1, 2])
    ax1.set_xticklabels(["Insertion sort", "Selection sort"])
    ax1.set_ylabel("Time (s)")
    ax1.set_title("Times of both algorithms")

    d = [x - y for x, y in zip(a, b)]
    ax2.bar(range(1, len(d) + 1), d, color="#0B4F9C")
    ax2.axhline(0, color="black")
    ax2.set_xlabel("Run number")
    ax2.set_ylabel("Insertion - Selection (s)")
    ax2.set_title("Paired difference in each run")
    fig.tight_layout()
    fig.savefig("lab6_ttest.png", dpi=120)
    print("Saved the chart to lab6_ttest.png")
    plt.show()


def main():
    print("=" * 60)
    print("LAB 06: t-TEST  -  INSERTION SORT vs SELECTION SORT")
    print("=" * 60)
    print(f"List size = {SIZE}, runs = {RUNS}, alpha = {ALPHA}\n")
    a, b = measure()

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    m1, _ = describe("Insertion", a)
    m2, _ = describe("Selection", b)
    print(f"Difference of means = {m1 - m2:.4f} s  ({(m1 - m2) / m2 * 100:+.1f} % vs selection)")

    print("\nH0: both algorithms have the same mean time")
    print("H1: the mean times are different")

    t, df, p = unpaired_t_test(a, b)
    check = stats.ttest_ind(a, b, equal_var=False)
    print("\nUnpaired t-test (Welch)")
    print(f"  by hand : t = {t:.3f}, df = {df:.1f}, p = {p:.4g}")
    print(f"  SciPy   : t = {check.statistic:.3f}, p = {check.pvalue:.4g}")
    print(f"  {decide(p)}")

    t, df, p, mean_d, half = paired_t_test(a, b)
    check = stats.ttest_rel(a, b)
    print("\nPaired t-test (same list for both algorithms in each run)")
    print(f"  by hand : t = {t:.3f}, df = {df}, p = {p:.4g}")
    print(f"  SciPy   : t = {check.statistic:.3f}, p = {check.pvalue:.4g}")
    print(f"  95% CI of the mean difference = [{mean_d - half:.4f}, {mean_d + half:.4f}] s")
    print(f"  {decide(p)}")

    save_csv(a, b)
    plot(a, b)


if __name__ == "__main__":
    main()
