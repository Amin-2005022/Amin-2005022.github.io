"""
Lab 06 - Comparing More Than Two Alternatives: one-way ANOVA
Course: 0613-310 System Configuration and Performance Evaluation Lab

Question: do bubble sort, insertion sort and selection sort have the same
          mean run time, or does at least one of them differ?

Each run creates a new random list and times all three algorithms on it.
The program then:
  - summarizes each algorithm (mean, SD)
  - builds the ANOVA table by hand (SS, df, MS, F) and checks it with SciPy
  - finds the critical F value and the p-value, and decides at alpha = 0.05
  - if ANOVA finds a difference, compares every pair with a t-test
    (Bonferroni: alpha divided by the number of pairs)
  - draws a box plot of the three algorithms

Before the first run:   pip install numpy scipy matplotlib
"""
import csv
import time
import random
import statistics
from itertools import combinations

from scipy import stats
import matplotlib.pyplot as plt

SIZE = 2000        # numbers in each list to sort
RUNS = 30          # number of runs for each algorithm
ALPHA = 0.05       # significance level (5%)


# ---------------------------------------------------------------- algorithms
def bubble_sort(data):
    a = data[:]
    n = len(a)
    for i in range(n):
        for j in range(n - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
    return a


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


ALGORITHMS = {"Bubble": bubble_sort, "Insertion": insertion_sort, "Selection": selection_sort}


def time_once(func, data):
    start = time.perf_counter()
    result = func(data)
    elapsed = time.perf_counter() - start
    assert result == sorted(data), "the algorithm did not sort correctly"
    return elapsed


# ---------------------------------------------------------------- measurement
def measure():
    names = list(ALGORITHMS)
    times = {name: [] for name in names}
    warm = [random.random() for _ in range(SIZE)]
    for func in ALGORITHMS.values():       # warm-up runs, not recorded
        func(warm)

    print(f"{'Run':<5}" + "".join(f"{name + ' (s)':>16}" for name in names))
    print("-" * 53)
    for run in range(1, RUNS + 1):
        random.seed(run)                   # run i always gets the same list
        data = [random.random() for _ in range(SIZE)]
        order = names[run % 3:] + names[:run % 3]    # rotate the order to be fair
        for name in order:
            times[name].append(time_once(ALGORITHMS[name], data))
        print(f"{run:<5}" + "".join(f"{times[name][-1]:>16.4f}" for name in names))
    return times


# ---------------------------------------------------------------- statistics
def anova_table(groups):
    """One-way ANOVA by hand. Returns SS, df and MS for between, within, total."""
    all_values = [x for g in groups for x in g]
    grand_mean = statistics.mean(all_values)
    k, n_total = len(groups), len(all_values)

    ss_between = sum(len(g) * (statistics.mean(g) - grand_mean) ** 2 for g in groups)
    ss_within = sum((x - statistics.mean(g)) ** 2 for g in groups for x in g)
    ss_total = sum((x - grand_mean) ** 2 for x in all_values)

    df_between, df_within = k - 1, n_total - k
    ms_between = ss_between / df_between
    ms_within = ss_within / df_within
    f_value = ms_between / ms_within
    return {
        "ss_between": ss_between, "ss_within": ss_within, "ss_total": ss_total,
        "df_between": df_between, "df_within": df_within, "df_total": n_total - 1,
        "ms_between": ms_between, "ms_within": ms_within, "f": f_value,
    }


def print_anova(t):
    f_critical = stats.f.ppf(1 - ALPHA, t["df_between"], t["df_within"])
    p = stats.f.sf(t["f"], t["df_between"], t["df_within"])
    print(f"\n{'Source':<10}{'SS':>12}{'df':>6}{'MS':>14}{'F':>10}")
    print("-" * 52)
    print(f"{'Between':<10}{t['ss_between']:>12.5f}{t['df_between']:>6}"
          f"{t['ms_between']:>14.6f}{t['f']:>10.2f}")
    print(f"{'Within':<10}{t['ss_within']:>12.5f}{t['df_within']:>6}{t['ms_within']:>14.6f}")
    print(f"{'Total':<10}{t['ss_total']:>12.5f}{t['df_total']:>6}")
    print(f"\nCritical F (alpha = {ALPHA}) = {f_critical:.3f}")
    print(f"p-value = {p:.4g}")
    return f_critical, p


def pairwise(times):
    pairs = list(combinations(times, 2))
    alpha_each = ALPHA / len(pairs)
    print(f"\nWhich pairs differ? Welch t-tests, Bonferroni alpha = "
          f"{ALPHA} / {len(pairs)} = {alpha_each:.4f}")
    for x, y in pairs:
        result = stats.ttest_ind(times[x], times[y], equal_var=False)
        verdict = "different" if result.pvalue < alpha_each else "no significant difference"
        print(f"  {x:<9} vs {y:<9}: t = {result.statistic:8.2f}, "
              f"p = {result.pvalue:.3g}  ->  {verdict}")


def save_csv(times):
    names = list(times)
    with open("lab6_anova_times.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["run"] + [f"{name.lower()}_s" for name in names])
        for run in range(len(times[names[0]])):
            writer.writerow([run + 1] + [f"{times[name][run]:.6f}" for name in names])
    print("\nSaved the times to lab6_anova_times.csv")


def plot(times):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.boxplot(list(times.values()))
    ax.set_xticks(range(1, len(times) + 1))
    ax.set_xticklabels([f"{name} sort" for name in times])
    ax.set_ylabel("Time (s)")
    ax.set_title(f"Three sorting algorithms, list size {SIZE}, {RUNS} runs each")
    fig.tight_layout()
    fig.savefig("lab6_anova.png", dpi=120)
    print("Saved the chart to lab6_anova.png")
    plt.show()


def main():
    print("=" * 60)
    print("LAB 06: ONE-WAY ANOVA  -  THREE SORTING ALGORITHMS")
    print("=" * 60)
    print(f"List size = {SIZE}, runs = {RUNS}, alpha = {ALPHA}\n")
    times = measure()

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for name, data in times.items():
        print(f"{name:<10} mean = {statistics.mean(data):.4f} s   "
              f"SD = {statistics.stdev(data):.4f} s")

    print("\nH0: all three algorithms have the same mean time")
    print("H1: at least one mean is different")
    table = anova_table(list(times.values()))
    f_critical, p = print_anova(table)
    check = stats.f_oneway(*times.values())
    print(f"SciPy check: F = {check.statistic:.2f}, p = {check.pvalue:.4g}")

    if p < ALPHA:
        print(f"\nF = {table['f']:.2f} > {f_critical:.3f}  ->  reject H0: "
              "at least one algorithm differs")
        pairwise(times)
    else:
        print(f"\nF = {table['f']:.2f} <= {f_critical:.3f}  ->  cannot reject H0: "
              "no significant difference")
    save_csv(times)
    plot(times)


if __name__ == "__main__":
    main()
