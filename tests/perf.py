"""Performance + cross-strategy checks for makefun-knapsack-blitz main.py.

1. Cross-checks: _pareto_dp vs _dp_by_weight vs _dp_by_value vs
   _meet_in_the_middle on medium random instances (all must agree).
2. Timed end-to-end runs of main.py on hard instances per strategy:
   MITM (N=36, huge W), DP-by-weight (N=100-300, moderate W),
   DP-by-value (small values, huge W), Pareto (N=60-100, huge W).
Usage: python3 tests/perf.py
"""

import random
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import (  # noqa: E402
    _dp_by_value,
    _dp_by_weight,
    _meet_in_the_middle,
    _pareto_dp,
    knapsack,
)

MAIN = Path(__file__).resolve().parent.parent / "main.py"


def time_main(stdin_text, label):
    t0 = time.perf_counter()
    proc = subprocess.run([sys.executable, str(MAIN)], input=stdin_text.encode(),
                          capture_output=True, timeout=600)
    dt = time.perf_counter() - t0
    assert proc.returncode == 0, proc.stderr.decode()[:2000]
    print(f"{label}: {dt:.3f}s -> {proc.stdout.decode().strip()[:60]}", flush=True)
    return dt


def main():
    rng = random.Random(20261211)
    print("== cross-strategy agreement ==", flush=True)
    for trial in range(12):
        n = rng.randint(20, 45)
        cap = rng.randint(5_000, 20_000)
        items = [(rng.randint(1, 500), rng.randint(1, 500)) for _ in range(n)]
        total_value = sum(v for _, v in items)
        ref = _dp_by_weight(items, cap)
        got_pareto = _pareto_dp(items, cap)
        got_value = _dp_by_value(items, cap, total_value)
        got_mitm = _meet_in_the_middle(items, cap) if n <= 36 else None
        got_api = knapsack(items, cap)
        ok = got_pareto == ref and got_value == ref and got_api == ref
        ok = ok and (got_mitm is None or got_mitm == ref)
        print(f"trial {trial}: n={n} cap={cap} ref={ref} "
              f"pareto={got_pareto} value={got_value} mitm={got_mitm} "
              f"api={got_api} {'OK' if ok else 'MISMATCH'}", flush=True)
        assert ok

    print("== timed end-to-end runs ==", flush=True)
    # 1. MITM: N=36, W=1e9
    items = [(rng.randint(1, 10**9), rng.randint(1, 10**9)) for _ in range(36)]
    text = "1\n36 1000000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "MITM N=36 W=1e9")
    # 2. DP by weight: N=100, W=100k
    items = [(rng.randint(1, 1000), rng.randint(1, 1000)) for _ in range(100)]
    text = "1\n100 100000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "DP-weight N=100 W=1e5")
    # 3. DP by weight: N=300, W=200k (N*W = 6e7, at threshold)
    items = [(rng.randint(1, 1000), rng.randint(1, 1000)) for _ in range(300)]
    text = "1\n300 200000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "DP-weight N=300 W=2e5")
    # 4. DP by value: N=200, tiny values, huge W
    items = [(rng.randint(1, 10**9), rng.randint(1, 10)) for _ in range(200)]
    text = "1\n200 1000000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "DP-value N=200 values<=10 W=1e9")
    # 5. Pareto random: N=100, W=1e9
    items = [(rng.randint(1, 10**9), rng.randint(1, 10**9)) for _ in range(100)]
    text = "1\n100 1000000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "Pareto N=100 W=1e9 random")
    # 6. Pareto adversarial: weights 1..100, values = weights, W=1e9
    items = [(i, i) for i in range(1, 101)]
    text = "1\n100 1000000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "Pareto N=100 weights=values=1..100 W=1e9 (expect 5050)")
    # 7. Pareto hard random: N=60, W=1e12
    items = [(rng.randint(1, 10**12), rng.randint(1, 10**12)) for _ in range(60)]
    text = "1\n60 1000000000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "Pareto N=60 W=1e12 random")
    # 8. Batch: T=20 mixed small cases
    parts = ["20"]
    for _ in range(20):
        n = rng.randint(5, 30)
        cap = rng.randint(50, 5000)
        parts.append(f"{n} {cap}")
        for _ in range(n):
            parts.append(f"{rng.randint(1, 500)} {rng.randint(1, 500)}")
    time_main("\n".join(parts) + "\n", "Batch T=20 mixed small")

    print("== hard correlated cases (Pareto guard -> branch-and-bound) ==", flush=True)
    # 9. values == weights, N=50, W=1e7, total weight > W: answer is the
    # largest subset sum <= W, verified with a bitset subset-sum.
    items = [(rng.randint(1, 10**6), 0) for _ in range(50)]
    items = [(w, w) for w, _ in items]
    bits = 1
    for w, _ in items:
        bits |= bits << w
    ref = (bits & ((1 << 10_000_001) - 1)).bit_length() - 1
    text = "1\n50 10000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    t0 = time.perf_counter()
    proc = subprocess.run([sys.executable, str(MAIN)], input=text.encode(),
                          capture_output=True, timeout=300)
    dt = time.perf_counter() - t0
    got = proc.stdout.decode().strip()
    print(f"correlated N=50 W=1e7: {dt:.2f}s -> {got} ref={ref} "
          f"{'OK' if got == str(ref) else 'MISMATCH'}", flush=True)
    assert got == str(ref)
    # 10. All items fit (total weight < W): must return instantly.
    items = [(rng.randint(1, 10**6), 0) for _ in range(50)]
    items = [(w, w) for w, _ in items]
    expect = sum(w for w, _ in items)
    text = "1\n50 1000000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    t0 = time.perf_counter()
    proc = subprocess.run([sys.executable, str(MAIN)], input=text.encode(),
                          capture_output=True, timeout=60)
    dt = time.perf_counter() - t0
    got = proc.stdout.decode().strip()
    print(f"all-fit N=50 W=1e9: {dt:.3f}s -> {got} expect={expect} "
          f"{'OK' if got == str(expect) else 'MISMATCH'}", flush=True)
    assert got == str(expect)
    # 11. Strongly correlated binding: v = w + 100, N=50, W=1e7.
    items = [(rng.randint(1, 10**6), 0) for _ in range(50)]
    items = [(w, w + 100) for w, _ in items]
    text = "1\n50 10000000\n" + "".join(f"{w} {v}\n" for w, v in items)
    time_main(text, "strongly-correlated N=50 W=1e7")


if __name__ == "__main__":
    main()
