"""Test runner for makefun-knapsack-blitz main.py.

Hand-built cases (classic + edge cases) plus random small instances
cross-checked against exhaustive subset enumeration.
Usage: python3 tests/cases.py
Exit 0 only when every case passes.
"""

import itertools
import random
import subprocess
import sys
from pathlib import Path

MAIN = Path(__file__).resolve().parent.parent / "main.py"

# (name, stdin_text, expected_stdout)
CASES = [
    ("classic",
     "1\n3 50\n10 60\n20 100\n30 120\n",
     "220"),
    ("nothing-fits",
     "1\n2 5\n10 100\n6 50\n",
     "0"),
    ("zero-capacity",
     "1\n2 0\n1 10\n2 20\n",
     "0"),
    ("zero-weight-item",
     "1\n3 10\n0 7\n5 10\n6 12\n",
     "19"),
    ("zero-value-item",
     "1\n2 10\n5 0\n5 10\n",
     "10"),
    ("single-item-fits",
     "1\n1 5\n5 42\n",
     "42"),
    ("single-item-too-heavy",
     "1\n1 5\n6 42\n",
     "0"),
    ("no-items",
     "1\n0 10\n",
     "0"),
    ("two-cases",
     "2\n3 50\n10 60\n20 100\n30 120\n2 5\n10 100\n6 50\n",
     "220\n0"),
    ("exact-fill",
     "1\n4 10\n5 10\n4 40\n6 30\n3 50\n",
     "90"),
    ("value-tie-break",
     "1\n3 10\n5 10\n5 10\n5 10\n",
     "20"),
    ("large-values",
     "1\n3 1000000000\n500000000 1000000000\n500000000 1000000000\n1 1\n",
     "2000000000"),
    ("weight-one-many",
     "1\n5 3\n1 5\n1 4\n1 3\n1 2\n1 1\n",
     "12"),
    ("all-fit",
     "1\n3 100\n10 5\n20 7\n30 9\n",
     "21"),
    ("strongly-correlated-small",
     "1\n4 10\n6 106\n5 105\n4 104\n3 103\n",
     "210"),
]


def run_main(stdin_text):
    proc = subprocess.run(
        [sys.executable, str(MAIN)],
        input=stdin_text.encode(),
        capture_output=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"main.py exited {proc.returncode}: {proc.stderr.decode()}")
    return proc.stdout.decode().strip()


def brute_force(items, cap):
    best = 0
    n = len(items)
    for mask in range(1 << n):
        w = 0
        v = 0
        for i in range(n):
            if mask & (1 << i):
                w += items[i][0]
                v += items[i][1]
        if w <= cap and v > best:
            best = v
    return best


def main():
    failures = 0
    for name, stdin_text, expected in CASES:
        got = run_main(stdin_text)
        ok = got == expected.strip()
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: got={got!r} expected={expected.strip()!r}")
        failures += 0 if ok else 1

    rng = random.Random(20261211)
    for trial in range(80):
        n = rng.randint(0, 16)
        cap = rng.randint(0, 40)
        items = [(rng.randint(0, 15), rng.randint(0, 30)) for _ in range(n)]
        stdin_text = f"1\n{n} {cap}\n"
        stdin_text += "".join(f"{w} {v}\n" for w, v in items)
        expected = str(brute_force(items, cap))
        got = run_main(stdin_text)
        if got != expected:
            failures += 1
            print(f"[FAIL] random trial {trial} n={n} cap={cap} items={items}")
            print(f"got={got!r} expected={expected!r}")
    print(f"random trials: 80 done, failures={failures}")
    print("ALL PASS" if failures == 0 else f"{failures} FAILURES")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
