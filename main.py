import os
import sys

# Futoshiki solver.
#
# Each cell keeps a bitmask of the values it can still take (bit v-1 set
# means value v is possible).  A work queue propagates every shrinkage:
#   * a cell reduced to one value removes that value from its row/column;
#   * an inequality a < b trims b to values above a's smallest possible
#     value and a to values below b's largest possible value, so bounds
#     travel through chains of still-empty cells;
#   * a row/column in which some value fits in exactly one cell forces
#     that cell (hidden single), and a value fitting nowhere is a
#     contradiction.  Only rows/columns touched by a shrinkage are
#     rescanned for this.
# Static chain bounds seed the domains: a cell sitting above a chain of
# k "<" steps cannot hold a value <= k, and symmetrically from above.
# Search then branches on the undecided cell with the fewest remaining
# values (ties broken toward the cell in the most inequalities), trying
# its values smallest first, copying the small domain list per guess.

_TABLES = {}


def _tables(n):
    tables = _TABLES.get(n)
    if tables is None:
        peers = []
        for r in range(n):
            for c in range(n):
                cell_peers = [r * n + cc for cc in range(n) if cc != c]
                cell_peers += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(cell_peers))
        units = []
        for r in range(n):
            units.append(tuple(r * n + c for c in range(n)))
        for c in range(n):
            units.append(tuple(r * n + c for r in range(n)))
        row_of = [i // n for i in range(n * n)]
        col_unit = [n + i % n for i in range(n * n)]
        tables = (peers, units, row_of, col_unit)
        _TABLES[n] = tables
    return tables


def _solve(n, givens, inequalities):
    m = n * n
    full = (1 << n) - 1
    peers, units, row_of, col_unit = _tables(n)

    smaller = [[] for _ in range(m)]   # smaller[i]: cells that must exceed i
    bigger = [[] for _ in range(m)]    # bigger[i]: cells that must be below i
    for a, b in inequalities:
        smaller[a].append(b)
        bigger[b].append(a)
    smaller = [tuple(x) for x in smaller]
    bigger = [tuple(x) for x in bigger]
    degree = [len(smaller[i]) + len(bigger[i]) for i in range(m)]

    # Longest "<" chain below / above each cell, by memoised walk on the
    # inequality DAG (edges point from the smaller cell to the larger).
    below = [-1] * m
    above = [-1] * m

    def chain_down(i):
        v = below[i]
        if v < 0:
            v = 0
            for j in bigger[i]:
                w = chain_down(j) + 1
                if w > v:
                    v = w
            below[i] = v
        return v

    def chain_up(i):
        v = above[i]
        if v < 0:
            v = 0
            for j in smaller[i]:
                w = chain_up(j) + 1
                if w > v:
                    v = w
            above[i] = v
        return v

    dom = [0] * m
    for i in range(m):
        g = givens[i]
        if g:
            dom[i] = 1 << (g - 1)
        else:
            lo = chain_down(i)          # values <= lo are impossible
            hi = n - chain_up(i)        # values > hi are impossible
            dom[i] = full & ~((1 << lo) - 1) & ((1 << hi) - 1)

    def propagate(dom, queue):
        dirty = bytearray(2 * n)
        dirty_list = []
        for i in queue:
            r = row_of[i]
            if not dirty[r]:
                dirty[r] = 1
                dirty_list.append(r)
            cu = col_unit[i]
            if not dirty[cu]:
                dirty[cu] = 1
                dirty_list.append(cu)
        while queue or dirty_list:
            while queue:
                i = queue.pop()
                d = dom[i]
                if not d:
                    return False
                if d & (d - 1) == 0:
                    bit = d
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & bit:
                            pd &= ~bit
                            if not pd:
                                return False
                            dom[p] = pd
                            queue.append(p)
                            r = row_of[p]
                            if not dirty[r]:
                                dirty[r] = 1
                                dirty_list.append(r)
                            cu = col_unit[p]
                            if not dirty[cu]:
                                dirty[cu] = 1
                                dirty_list.append(cu)
                # Inequality bounds from cell i.
                keep_above = full & ~((1 << ((d & -d).bit_length())) - 1)
                for j in smaller[i]:
                    jd = dom[j]
                    nd = jd & keep_above
                    if nd != jd:
                        if not nd:
                            return False
                        dom[j] = nd
                        queue.append(j)
                        r = row_of[j]
                        if not dirty[r]:
                            dirty[r] = 1
                            dirty_list.append(r)
                        cu = col_unit[j]
                        if not dirty[cu]:
                            dirty[cu] = 1
                            dirty_list.append(cu)
                keep_below = (1 << (d.bit_length() - 1)) - 1
                for j in bigger[i]:
                    jd = dom[j]
                    nd = jd & keep_below
                    if nd != jd:
                        if not nd:
                            return False
                        dom[j] = nd
                        queue.append(j)
                        r = row_of[j]
                        if not dirty[r]:
                            dirty[r] = 1
                            dirty_list.append(r)
                        cu = col_unit[j]
                        if not dirty[cu]:
                            dirty[cu] = 1
                            dirty_list.append(cu)
            # Hidden singles in the rows/columns that changed.
            while dirty_list:
                u = dirty_list.pop()
                dirty[u] = 0
                once = 0
                twice = 0
                for i in units[u]:
                    d = dom[i]
                    twice |= once & d
                    once |= d
                if once != full:
                    return False
                singles = once & ~twice
                if singles:
                    for i in units[u]:
                        d = dom[i]
                        hit = d & singles
                        if hit and d != hit:
                            dom[i] = hit
                            queue.append(i)
                            r = row_of[i]
                            if not dirty[r]:
                                dirty[r] = 1
                                dirty_list.append(r)
                            cu = col_unit[i]
                            if not dirty[cu]:
                                dirty[cu] = 1
                                dirty_list.append(cu)
            # loop again if hidden singles queued new shrinkages
        return True

    def search(dom):
        # Branch on the undecided cell with the fewest values left.
        best = -1
        best_count = n + 1
        best_degree = -1
        for i in range(m):
            count = dom[i].bit_count()
            if count > 1 and (
                count < best_count
                or (count == best_count and degree[i] > best_degree)
            ):
                best = i
                best_count = count
                best_degree = degree[i]
                if count == 2 and degree[i] >= 4:
                    break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[best] = bit
            if propagate(child, [best]):
                solved = search(child)
                if solved is not None:
                    return solved
        return None

    if not propagate(dom, list(range(m))):
        return None
    solved = search(dom)
    return [mask.bit_length() for mask in solved]


def solve_text(data):
    nums = iter(map(int, data.split()))
    try:
        t = next(nums)
    except StopIteration:
        return ""
    out_lines = []
    for _ in range(t):
        n = next(nums)
        k = next(nums)
        givens = [next(nums) for _ in range(n * n)]
        inequalities = []
        for _ in range(k):
            r1 = next(nums)
            c1 = next(nums)
            r2 = next(nums)
            c2 = next(nums)
            inequalities.append((r1 * n + c1, r2 * n + c2))
        grid = _solve(n, givens, inequalities)
        for r in range(n):
            out_lines.append(" ".join(map(str, grid[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    try:
        for entry in sorted(os.listdir(in_dir)):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is None:
        # Run by hand: read the batch from stdin, print the grids.
        sys.stdout.write(solve_text(sys.stdin.read()))
        return
    with open(os.path.join(in_dir, name), "r") as fh:
        result = solve_text(fh.read())
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
