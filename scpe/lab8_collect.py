"""
Lab 08 - Workload Characterization: Step A, collect the workload
Course 0613-310  System Configuration and Performance Evaluation Lab

What this program does
  Takes a snapshot of every program (process) running on your computer and
  records, for each one:
      name       the program's name, e.g. chrome.exe
      cpu_s      CPU time used since it started (seconds)
      memory_mb  memory it is using now (MB)
      threads    number of threads
  and saves the table to lab8_processes.csv.

Install once:  pip install psutil numpy matplotlib
Run:           python lab8_collect.py
Tip: keep your normal apps open (browser, editor, music...) so the
snapshot shows your real workload.
"""

import csv

import psutil

OUTPUT = "lab8_processes.csv"


def collect():
    rows = []
    for proc in psutil.process_iter(["pid", "name", "cpu_times",
                                     "memory_info", "num_threads"]):
        info = proc.info
        # some system processes hide their details: skip them
        if not info["cpu_times"] or not info["memory_info"]:
            continue
        cpu_s = info["cpu_times"].user + info["cpu_times"].system
        memory_mb = info["memory_info"].rss / (1024 * 1024)
        rows.append({
            "pid": info["pid"],
            "name": info["name"] or "unknown",
            "cpu_s": round(cpu_s, 2),
            "memory_mb": round(memory_mb, 1),
            "threads": info["num_threads"] or 0,
        })
    return rows


def main():
    print("=" * 62)
    print("LAB 08: COLLECTING THE WORKLOAD OF THIS COMPUTER")
    print("=" * 62)
    rows = collect()

    with open(OUTPUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["pid", "name", "cpu_s",
                                               "memory_mb", "threads"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Processes recorded : {len(rows)}")
    print(f"Total memory used  : {sum(r['memory_mb'] for r in rows):,.0f} MB")
    print(f"Total CPU time     : {sum(r['cpu_s'] for r in rows):,.1f} s")
    print("\nThe 5 programs using the most memory:")
    for r in sorted(rows, key=lambda r: r["memory_mb"], reverse=True)[:5]:
        print(f"  {r['name']:<28} {r['memory_mb']:>9.1f} MB   {r['cpu_s']:>9.1f} s CPU")
    print(f"\nSaved to {OUTPUT}  -  next run: python lab8_groups.py")


if __name__ == "__main__":
    main()
