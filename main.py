"""0/1 Knapsack Blitz — exact solver (Python 3.13, stdlib only).

Reads a batch of 0/1 knapsack instances from standard input:
    T
    per case: N W, then N lines: weight value

Writes one line per case: the exact maximum achievable total value
within capacity W. Exact only — no heuristics, no approximation.

Adaptive strategy (chosen per case, all exact):
  * N <= 36 (after filtering) : meet-in-the-middle.
  * N*W or N*V small          : DP by weight / by value, single
                               list-comprehension updates (fastest pure
                               Python form measured here).
  * otherwise                : Pareto-frontier DP (dict of non-dominated
                               (weight, value) states, pruned each round)
                               with a 40k-state guard; if the frontier
                               explodes (near-correlated weights/values),
                               fall back to DP-by-weight.
"""

import bisect
import os
import sys

INF = 10 ** 18


def _read_input_bytes():
    """Read the whole input. Primary source is stdin; if stdin is empty,
    fall back to the single *.in file under MAKEFUN_INPUT_DIR."""
    data = sys.stdin.buffer.read()
    if data:
        return data
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    except OSError:
        return data
    if len(names) == 1:
        try:
            with open(os.path.join(input_dir, names[0]), "rb") as f:
                return f.read()
        except OSError:
            return data
    return data


def _enum_pruned(part, cap):
    """All subset (weight, value) pairs of part with weight <= cap,
    pruned to the Pareto frontier (sorted by weight, strictly
    increasing value)."""
    states = [(0, 0)]
    for w, v in part:
        states += [(sw + w, sv + v) for sw, sv in states if sw + w <= cap]
    states.sort()
    pruned = []
    best = -1
    for w, v in states:
        if v > best:
            best = v
            pruned.append((w, v))
    return pruned


def _meet_in_the_middle(items, cap):
    half = len(items) // 2
    left = _enum_pruned(items[:half], cap)
    right = _enum_pruned(items[half:], cap)
    rweights = [w for w, _ in right]
    best = 0
    for w, v in left:
        i = bisect.bisect_right(rweights, cap - w) - 1
        if i >= 0:
            total = v + right[i][1]
            if total > best:
                best = total
    return best


class _ParetoExploded(Exception):
    """Raised when the Pareto frontier grows past its guard: the instance
    is (near-)correlated, so the frontier is huge and DP-by-weight is the
    better exact method."""


def _dp_by_weight(items, cap):
    # Single list comprehension over zip: the fastest pure-Python form
    # measured here (5.96 s vs 9.13 s for the map(max, ...) form on
    # N=300, W=200000 random data).
    dp = [0] * (cap + 1)
    for w, v in items:
        dp[w:] = [a if a >= b else b
                  for a, b in zip(dp[w:], [x + v for x in dp[:cap + 1 - w]])]
    return dp[cap]


def _dp_by_value(items, cap, total_value):
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b else b
                  for a, b in zip(dp[v:], [x + w for x in dp[:total_value + 1 - v]])]
    best = 0
    for value, weight in enumerate(dp):
        if weight <= cap and value > best:
            best = value
    return best


def _branch_and_bound(items, cap, node_limit=3_000_000):
    """Exact branch-and-bound (best-first DFS, fractional-knapsack bound).

    Last resort for large-W instances where the Pareto frontier explodes
    (near-correlated weights/values) and DP-by-weight cannot fit in memory.
    Items are sorted by value/weight ratio; the bound from a node is the
    fractional fill of the remaining capacity, found with prefix sums +
    binary search. Returns the optimum, or None if the node budget runs
    out (caller then falls back to unbounded Pareto DP)."""
    order = sorted(items, key=lambda iv: (iv[1] / iv[0], iv[1]), reverse=True)
    n = len(order)
    pref_w = [0] * (n + 1)
    pref_v = [0] * (n + 1)
    for i, (w, v) in enumerate(order):
        pref_w[i + 1] = pref_w[i] + w
        pref_v[i + 1] = pref_v[i] + v
    ratios = [v / w for w, v in order]

    # Greedy incumbent.
    best = 0
    rem = cap
    for w, v in order:
        if w <= rem:
            rem -= w
            best += v

    import bisect as _bisect

    def bound(i, value, rem_cap):
        # Largest j >= i with pref_w[j] - pref_w[i] <= rem_cap.
        target = pref_w[i] + rem_cap
        j = _bisect.bisect_right(pref_w, target, i + 1, n + 1) - 1
        total = value + (pref_v[j] - pref_v[i])
        used = pref_w[j] - pref_w[i]
        if j < n:
            total += (rem_cap - used) * ratios[j]
        return total

    nodes = 0
    stack = [(0, 0, 0)]  # (index, weight used, value)
    while stack:
        i, used, value = stack.pop()
        nodes += 1
        if nodes > node_limit:
            return None
        if i == n:
            if value > best:
                best = value
            continue
        if bound(i, value, cap - used) <= best:
            continue
        w, v = order[i]
        # Exclude branch first so the include branch is explored first.
        stack.append((i + 1, used, value))
        if used + w <= cap:
            stack.append((i + 1, used + w, value + v))
    return best


def _pareto_dp(items, cap, state_limit=40_000):
    states = {0: 0}
    for w, v in items:
        additions = {}
        for sw, sv in states.items():
            nw = sw + w
            if nw <= cap:
                nv = sv + v
                if nv > states.get(nw, -1) and nv > additions.get(nw, -1):
                    additions[nw] = nv
        if additions:
            for nw, nv in additions.items():
                if nv > states.get(nw, -1):
                    states[nw] = nv
            ordered = sorted(states.items())
            pruned = {}
            best = -1
            for sw, sv in ordered:
                if sv > best:
                    best = sv
                    pruned[sw] = sv
            states = pruned
            if len(states) > state_limit:
                raise _ParetoExploded
    return max(states.values())


def knapsack(items, cap):
    """Exact optimum for one 0/1 knapsack instance."""
    if cap <= 0:
        return 0
    base = 0
    kept = []
    for w, v in items:
        if v <= 0 or w > cap:
            continue
        if w == 0:
            base += v
        else:
            kept.append((w, v))
    if not kept:
        return base

    n = len(kept)
    total_weight = sum(w for w, _ in kept)
    if total_weight <= cap:
        return base + sum(v for _, v in kept)
    if n <= 36:
        return base + _meet_in_the_middle(kept, cap)

    total_value = sum(v for _, v in kept)
    cost_weight = n * cap
    cost_value = n * total_value
    # Small tables: plain DP is predictable and fast enough.
    if cost_weight <= 8_000_000:
        return base + _dp_by_weight(kept, cap)
    if cost_value <= 8_000_000:
        return base + _dp_by_value(kept, cap, total_value)
    # Large tables: Pareto DP is usually far faster on uncorrelated data;
    # if its frontier explodes (near-correlated weights/values), fall back
    # to DP-by-weight while that table still fits in memory, else to
    # branch-and-bound, else to unbounded Pareto DP.
    try:
        return base + _pareto_dp(kept, cap)
    except _ParetoExploded:
        if cap <= 5_000_000:
            return base + _dp_by_weight(kept, cap)
        solved = _branch_and_bound(kept, cap)
        if solved is not None:
            return base + solved
        return base + _pareto_dp(kept, cap, state_limit=10 ** 9)


def solve() -> None:
    data = _read_input_bytes().split()
    if not data:
        return
    nums = list(map(int, data))
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        if idx + 1 >= len(nums):
            break
        n = nums[idx]
        cap = nums[idx + 1]
        idx += 2
        items = []
        for _ in range(n):
            if idx + 1 >= len(nums):
                break
            items.append((nums[idx], nums[idx + 1]))
            idx += 2
        out.append(str(knapsack(items, cap)))
    out_text = "\n".join(out)
        sys.stdout.write(out_text + "\n" if out_text else "")


if __name__ == "__main__":
    solve()
