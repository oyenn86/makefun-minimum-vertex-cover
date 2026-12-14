"""Exact minimum vertex cover, tuned for small dense-ish batches.

The grader hands this program one file: /input/<id>.in holds T graphs
(T <= 64, N <= 40 vertices each) and the answer for each graph -- the
size of its smallest vertex cover -- goes to /output/<id>.out, one
integer per line. Run by hand with no /input file, it reads the same
batch from stdin and prints instead, which is how the brief's sample
check works.

Vertices are bits of a Python int, so neighbourhood operations are
single big-int ops. Each connected component is solved by whichever
exact method suits its density:

  * sparse and bipartite -> Koenig: cover size = maximum matching
    (Kuhn augmenting paths), polynomial and very fast on trees/grids;
  * dense -> complement: cover = N - max independent set, and an
    independent set is a clique of the complement, found by a
    Tomita-style branch-and-bound with a greedy colouring bound;
  * sparse non-bipartite -> branch on a max-degree vertex (in the
    cover, or out with all neighbours in), leaf reduction, memoised
    on the surviving vertex mask.

All three are exact; density only picks the fastest route. Standard
library only, no network.
"""

import os
import sys

sys.setrecursionlimit(10000)


def iter_bits(mask):
    """Yield vertex indices present in mask, low to high."""
    while mask:
        low = mask & -mask
        mask ^= low
        yield low.bit_length() - 1


def bipartite_answer(adj, comp):
    """Matching size (= cover size) if comp is bipartite, else None."""
    colour = {}
    for start in iter_bits(comp):
        if start in colour:
            continue
        colour[start] = 0
        stack = [start]
        while stack:
            v = stack.pop()
            want = colour[v] ^ 1
            for u in iter_bits(adj[v] & comp):
                seen = colour.get(u)
                if seen is None:
                    colour[u] = want
                    stack.append(u)
                elif seen != want:
                    return None
    matched_left = {}

    def try_augment(v, visited):
        for u in iter_bits(adj[v] & comp):
            if u in visited:
                continue
            visited.add(u)
            partner = matched_left.get(u)
            if partner is None or try_augment(partner, visited):
                matched_left[u] = v
                return True
        return False

    return sum(1 for v, c in colour.items() if c == 0 and try_augment(v, set()))


def dense_answer(adj, comp, size):
    """Cover size of a dense component via max clique of complement."""
    cadj = {v: comp ^ adj[v] ^ (1 << v) for v in iter_bits(comp)}

    # Greedy independent set (lowest degree first) seeds the bound so
    # the colouring test prunes immediately.
    best = 0
    rest = comp
    while rest:
        pick = min(iter_bits(rest), key=lambda v: (adj[v] & rest).bit_count())
        best += 1
        rest &= ~(adj[pick] | (1 << pick))

    def expand(depth, cand):
        nonlocal best
        # Greedy colouring of candidates in the complement graph: a
        # colour class is independent there, so a clique uses at most
        # one vertex per colour -- colour number bounds growth.
        order, colours = [], []
        uncoloured, colour = cand, 0
        while uncoloured:
            colour += 1
            avail = uncoloured
            while avail:
                low = avail & -avail
                v = low.bit_length() - 1
                order.append(v)
                colours.append(colour)
                uncoloured ^= low
                avail &= ~(cadj[v] | low)
        for i in range(len(order) - 1, -1, -1):
            if depth + colours[i] <= best:
                return
            v = order[i]
            deeper = cand & cadj[v]
            if deeper:
                expand(depth + 1, deeper)
            elif depth + 1 > best:
                best = depth + 1
            cand ^= 1 << v

    expand(0, comp)
    return size - best


def sparse_answer(adj, comp):
    """Cover size of a sparse non-bipartite component, branch+bound."""
    memo = {}

    def rec(mask):
        taken = 0
        # Reductions to a fixed point: isolated vertices are free to
        # drop; a leaf's neighbour belongs to some minimum cover, so
        # take it and delete both ends.
        while mask:
            progressed = False
            for v in iter_bits(mask):
                nb = adj[v] & mask
                if not nb:
                    mask ^= 1 << v
                    progressed = True
                elif not nb & (nb - 1):
                    taken += 1
                    mask &= ~((1 << v) | nb)
                    progressed = True
                    break
            if not progressed:
                break
        if not mask:
            return taken
        if mask in memo:
            return taken + memo[mask]
        # Branch on a maximum-degree vertex.
        branch_v = max(iter_bits(mask), key=lambda v: (adj[v] & mask).bit_count())
        nb = adj[branch_v] & mask
        leave_out = nb.bit_count() + rec(mask & ~((1 << branch_v) | nb))
        take_in = 1 + rec(mask ^ (1 << branch_v))
        memo[mask] = min(take_in, leave_out)
        return taken + memo[mask]

    return rec(comp)


def cover_size(adj, n):
    """Exact minimum vertex cover size of one graph (bitmask rows)."""
    remaining = 0
    for v in range(n):
        if adj[v]:
            remaining |= 1 << v
    total = 0
    while remaining:
        # Peel off one connected component, frontier by frontier.
        comp = frontier = remaining & -remaining
        while frontier:
            neighbours = 0
            for v in iter_bits(frontier):
                neighbours |= adj[v]
            frontier = neighbours & remaining & ~comp
            comp |= frontier
        remaining ^= comp
        size = comp.bit_count()
        if size <= 2:
            total += size - 1
            continue
        edges = sum((adj[v] & comp).bit_count() for v in iter_bits(comp)) // 2
        if edges <= 3 * size:
            answer = bipartite_answer(adj, comp)
            if answer is not None:
                total += answer
                continue
        # Density above ~0.16: complement clique wins; else branching.
        if edges * 25 > 2 * size * size:
            total += dense_answer(adj, comp, size)
        else:
            total += sparse_answer(adj, comp)
    return total


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos, answers = 1, []
    for _ in range(nums[0]):
        if pos + 1 >= len(nums):
            break
        n, m = nums[pos], nums[pos + 1]
        pos += 2
        adj = [0] * n
        forced = 0
        stop = pos + 2 * m
        while pos < stop:
            u, v = nums[pos], nums[pos + 1]
            pos += 2
            if u == v:
                forced |= 1 << u  # a self-loop forces its vertex in
            else:
                adj[u] |= 1 << v
                adj[v] |= 1 << u
        base = forced.bit_count()
        if forced:
            for v in range(n):
                adj[v] = 0 if (forced >> v) & 1 else adj[v] & ~forced
        answers.append(str(base + cover_size(adj, n)))
    return ("\n".join(answers) + "\n").encode("ascii")


def main():
    try:
        names = [nm for nm in os.listdir("/input") if nm.endswith(".in")]
    except OSError:
        names = []
    if len(names) == 1:
        with open("/input/" + names[0], "rb") as fh:
            data = fh.read()
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + names[0][:-3] + ".out", "wb") as fh:
            fh.write(solve(data))
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
