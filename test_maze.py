"""TDD tests for 64-Maze Blitz solver (main.py).

Run:  python3 test_maze.py [N [SEED]]   (N = random mazes per family,
default 500; SEED default 20261209)
Checks:
  1. Sample from the bounty brief -> ["8", "-1"] exactly.
  2. Kit public examples BYTE-identical (solve + join + trailing LF,
     compared as bytes against examples/reference/*.out).
  3. Random mazes (all families) vs naive reference BFS (tuples + set).
  4. main() file I/O: $MAKEFUN_INPUT_DIR/<id>.in -> $MAKEFUN_OUTPUT_DIR/
     <id>.out, byte-identical to the reference; two runs byte-identical.
  5. stdin/stdout fallback: sample piped in -> "8\\n-1\\n" on stdout.
Exit non-zero on any mismatch.
"""
import os
import random
import subprocess
import sys
import tempfile
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main  # noqa: E402  (fails until main.py exists -- TDD red phase)

SAMPLE_IN = (
    b"2\n"
    b"4 5\n"
    b"S.#..\n"
    b"..#..\n"
    b".#..E\n"
    b".....\n"
    b"3 3\n"
    b"S#E\n"
    b"###\n"
    b"...\n"
)
SAMPLE_OUT = ["8", "-1"]
KIT = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..",
    "maze-blitz-kit-20261209",
    "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit"))


def naive_bfs(grid, R, C):
    """Obviously-correct reference: BFS over (r, c) tuples with a set."""
    s = e = None
    for r in range(R):
        for c in range(C):
            ch = grid[r][c]
            if ch == "S":
                s = (r, c)
            elif ch == "E":
                e = (r, c)
    if s is None or e is None:
        raise ValueError("missing S/E")
    dq = deque([(s[0], s[1], 0)])
    seen = {s}
    while dq:
        r, c, d = dq.popleft()
        if (r, c) == e:
            return d
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in seen \
                    and grid[nr][nc] != "#":
                seen.add((nr, nc))
                dq.append((nr, nc, d + 1))
    return -1


def naive_solve_all(data: bytes):
    """Independent parser + naive BFS per maze (no shared code with main)."""
    lines = data.decode().splitlines()
    t = int(lines[0])
    idx = 1
    out = []
    for _ in range(t):
        R, C = map(int, lines[idx].split())
        idx += 1
        grid = lines[idx:idx + R]
        idx += R
        out.append(str(naive_bfs(grid, R, C)))
    return out


def _place_se(g, rng):
    opens = [(r, c) for r in range(len(g)) for c in range(len(g[0]))
             if g[r][c] == "."]
    if len(opens) < 2:
        return None
    (sr, sc), (er, ec) = rng.sample(opens, 2)
    g[sr][sc] = "S"
    g[er][ec] = "E"
    return ["".join(row) for row in g]


def gen_maze(rng, R, C, kind):
    """Generate one maze (list of str rows) with exactly one S and one E."""
    if kind == "open":
        g = [["."] * C for _ in range(R)]
        return _place_se(g, rng)
    if kind.startswith("walls"):
        p = float(kind[5:])
        g = [["#" if rng.random() < p else "." for _ in range(C)]
             for _ in range(R)]
        return _place_se(g, rng)
    if kind == "serpentine":
        g = [["#"] * C for _ in range(R)]
        r, c = 0, 0
        g[r][c] = "."
        horiz = True
        while True:
            if horiz:
                step = 1 if c == 0 else -1
                while 0 <= c + step < C:
                    c += step
                    g[r][c] = "."
                if r + 1 >= R:
                    break
                r += 1
                g[r][c] = "."
                horiz = False
            else:
                if r + 1 >= R:
                    break
                r += 1
                g[r][c] = "."
                horiz = True
        return _place_se(g, rng)
    if kind == "pocket":
        g = [["."] * C for _ in range(R)]
        pr, pc = rng.randrange(max(1, R - 4)), rng.randrange(max(1, C - 4))
        for rr in range(pr, min(pr + 4, R)):
            for cc in range(pc, min(pc + 4, C)):
                g[rr][cc] = "#"
        g[pr + 1][pc + 1] = "."
        rest = [(r, c) for r in range(R) for c in range(C)
                if g[r][c] == "." and (r, c) != (pr + 1, pc + 1)]
        if not rest:
            return None
        er, ec = rng.choice(rest)
        g[pr + 1][pc + 1] = "S"
        g[er][ec] = "E"
        return ["".join(row) for row in g]
    if kind == "pocket-door":
        # Same pocket, but one wall cell left open as a door: reachable.
        g = [["."] * C for _ in range(R)]
        pr, pc = rng.randrange(max(1, R - 4)), rng.randrange(max(1, C - 4))
        for rr in range(pr, min(pr + 4, R)):
            for cc in range(pc, min(pc + 4, C)):
                g[rr][cc] = "#"
        g[pr + 1][pc + 1] = "."
        door = (pr, pc + 1) if pr + 1 < R else (pr + 1, pc)
        if g[door[0]][door[1]] == "#":
            g[door[0]][door[1]] = "."
        rest = [(r, c) for r in range(R) for c in range(C)
                if g[r][c] == "." and (r, c) != (pr + 1, pc + 1)]
        if not rest:
            return None
        er, ec = rng.choice(rest)
        g[pr + 1][pc + 1] = "S"
        g[er][ec] = "E"
        return ["".join(row) for row in g]
    if kind == "rooms":
        # Rooms joined by doors: wall grid with rectangular rooms + gaps.
        g = [["#"] * C for _ in range(R)]
        rh, cw = max(2, R // 4), max(2, C // 4)
        for br in range(0, R - 1, rh):
            for bc in range(0, C - 1, cw):
                for rr in range(br, min(br + rh - 1, R)):
                    for cc in range(bc, min(bc + cw - 1, C)):
                        g[rr][cc] = "."
                # door to the room below / right
                if br + rh - 1 < R:
                    g[min(br + rh - 1, R - 1)][bc] = "."
                if bc + cw - 1 < C:
                    g[br][min(bc + cw - 1, C - 1)] = "."
        return _place_se(g, rng)
    if kind in ("perfect", "braided"):
        # Perfect maze via iterative DFS carve (odd dims); braided = some
        # walls removed afterwards to add loops.
        R2, C2 = (R // 2) * 2 + 1, (C // 2) * 2 + 1
        g = [["#"] * C2 for _ in range(R2)]
        stack = [(0, 0)]
        g[0][0] = "."
        seen = {(0, 0)}
        while stack:
            r, c = stack[-1]
            nbrs = []
            for dr, dc in ((0, 2), (0, -2), (2, 0), (-2, 0)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < R2 and 0 <= nc < C2 and (nr, nc) not in seen:
                    nbrs.append((nr, nc, dr, dc))
            if not nbrs:
                stack.pop()
                continue
            nr, nc, dr, dc = rng.choice(nbrs)
            seen.add((nr, nc))
            g[r + dr // 2][c + dc // 2] = "."
            g[nr][nc] = "."
            stack.append((nr, nc))
        if kind == "braided":
            for _ in range((R2 * C2) // 12):
                r, c = rng.randrange(1, R2 - 1), rng.randrange(1, C2 - 1)
                if g[r][c] == "#" and g[r][c - 1] == "." \
                        and g[r][c + 1] == ".":
                    g[r][c] = "."
        # crop/pad back to requested R x C by taking the top-left block
        g = [row[:C] for row in g[:R]]
        while len(g) < R:
            g.append(["."] * C)
        g = [row + ["."] * (C - len(row)) if len(row) < C else row
             for row in g]
        return _place_se(g, rng)
    if kind == "cave":
        # Cellular-automata cave: random fill, 4 smoothing passes, rims rock.
        g = [["#" if rng.random() < 0.45 else "." for _ in range(C)]
             for _ in range(R)]
        for _ in range(4):
            ng = [row[:] for row in g]
            for r in range(1, R - 1):
                for c in range(1, C - 1):
                    walls = sum(1 for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                                if g[r + dr][c + dc] == "#")
                    ng[r][c] = "#" if walls >= 5 else "."
            g = ng
        for r in range(R):
            g[r][0] = g[r][C - 1] = "#"
        for c in range(C):
            g[0][c] = g[R - 1][c] = "#"
        return _place_se(g, rng)
    if kind == "corridor":
        # 2xN or Nx2 corridor (the hidden test's 2x120 / 120x2 shapes).
        if rng.random() < 0.5:
            R, C = 2, rng.choice([30, 60, 120])
        else:
            R, C = rng.choice([30, 60, 120]), 2
        g = [["."] * C for _ in range(R)]
        if rng.random() < 0.5:  # sometimes a wall blocks the corridor
            if R == 2:
                g[rng.randrange(2)][rng.randrange(1, C - 1)] = "#"
            else:
                g[rng.randrange(1, R - 1)][rng.randrange(2)] = "#"
        return _place_se(g, rng)
    if kind == "diagonal":
        # E reachable only across a diagonal (no straight neighbour path).
        g = [["#"] * C for _ in range(R)]
        sr, sc = rng.randrange(R - 1), rng.randrange(C - 1)
        g[sr][sc] = "S"
        g[sr + 1][sc + 1] = "E"
        g[sr][sc + 1] = "."
        g[sr + 1][sc] = "."
        return ["".join(row) for row in g]
    raise ValueError(kind)


def batch_bytes(rng, mazes):
    parts = [str(len(mazes)).encode()]
    for rows in mazes:
        R, C = len(rows), len(rows[0])
        parts.append(f"{R} {C}".encode())
        parts.extend(r.encode() for r in rows)
    return b"\n".join(parts) + b"\n"


def check_kit_examples():
    if not os.path.isdir(os.path.join(KIT, "examples")):
        print("kit examples: SKIPPED (kit dir not present in this checkout)")
        return
    n = 0
    for cid in ("ex1-brief", "ex2-edges", "p1-practice"):
        with open(os.path.join(KIT, "examples", "input", cid + ".in"),
                  "rb") as f:
            data = f.read()
        with open(os.path.join(KIT, "examples", "reference", cid + ".out"),
                  "rb") as f:
            want = f.read()
        # True byte comparison: what main() writes, byte for byte.
        got = ("\n".join(main.solve_all(data)) + "\n").encode()
        assert got == want, f"{cid}: bytes differ:\n got {got[:80]!r}\n" \
            f"want {want[:80]!r}"
        n += 1
    print(f"kit examples: {n}/3 BYTE-identical OK")


def check_main_file_io():
    if not os.path.isdir(os.path.join(KIT, "examples")):
        print("main() file I/O: SKIPPED (kit dir not present)")
        return
    with tempfile.TemporaryDirectory() as td:
        ind, outd = os.path.join(td, "in"), os.path.join(td, "out")
        os.makedirs(ind)
        for cid in ("ex1-brief", "ex2-edges", "p1-practice"):
            for f in os.listdir(ind):
                os.remove(os.path.join(ind, f))
            with open(os.path.join(KIT, "examples", "input", cid + ".in"),
                      "rb") as f:
                data = f.read()
            with open(os.path.join(ind, cid + ".in"), "wb") as f:
                f.write(data)
            # run main() in-process with env vars set
            old_in, old_out = os.environ.get("MAKEFUN_INPUT_DIR"), \
                os.environ.get("MAKEFUN_OUTPUT_DIR")
            os.environ["MAKEFUN_INPUT_DIR"] = ind
            os.environ["MAKEFUN_OUTPUT_DIR"] = outd
            try:
                main.main()
                main.main()  # second run: determinism
                first = open(os.path.join(outd, cid + ".out"), "rb").read()
                main.main()
                second = open(os.path.join(outd, cid + ".out"), "rb").read()
            finally:
                if old_in is None:
                    os.environ.pop("MAKEFUN_INPUT_DIR", None)
                else:
                    os.environ["MAKEFUN_INPUT_DIR"] = old_in
                if old_out is None:
                    os.environ.pop("MAKEFUN_OUTPUT_DIR", None)
                else:
                    os.environ["MAKEFUN_OUTPUT_DIR"] = old_out
            with open(os.path.join(KIT, "examples", "reference",
                                   cid + ".out"), "rb") as f:
                want = f.read()
            assert first == want, f"main() {cid}: output bytes differ"
            assert first == second, f"main() {cid}: 2 runs differ"
    print("main() file I/O: 3/3 byte-identical + 2-run deterministic OK")


def check_stdin_fallback():
    # Point the input dir at an EMPTY temp dir so file mode finds nothing
    # and the stdin fallback triggers (on this dev machine /input holds
    # stale manual-test files, which would otherwise win).
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, MAKEFUN_INPUT_DIR=td,
                   MAKEFUN_OUTPUT_DIR=td)
        p = subprocess.run([sys.executable,
                            os.path.join(os.path.dirname(
                                os.path.abspath(__file__)), "main.py")],
                           input=SAMPLE_IN, capture_output=True, env=env)
    assert p.returncode == 0, p.stderr.decode()[-300:]
    assert p.stdout == b"8\n-1\n", f"stdin fallback: {p.stdout!r}"
    print("stdin/stdout fallback: OK (8, -1)")


def main_test():
    # 1. sample
    got = main.solve_all(SAMPLE_IN)
    assert got == SAMPLE_OUT, f"sample: got {got}, want {SAMPLE_OUT}"
    print("sample: OK (8, -1)")
    # 2. kit examples (byte comparison)
    check_kit_examples()
    # 3. main() file I/O + determinism
    check_main_file_io()
    # 4. stdin fallback
    check_stdin_fallback()
    # 5. random families vs naive reference
    per_family = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261209
    rng = random.Random(seed)
    kinds = ["open", "walls0.2", "walls0.3", "walls0.4", "walls0.45",
             "serpentine", "pocket", "pocket-door", "rooms", "perfect",
             "braided", "cave", "corridor", "diagonal"]
    total = 0
    for kind in kinds:
        bad = 0
        for i in range(per_family):
            R = rng.choice([2, 2, 3, 5, 8, 13, 30, 60, 120])
            C = rng.choice([2, 2, 3, 5, 8, 13, 30, 60, 120])
            if kind in ("serpentine", "perfect", "braided", "cave"):
                R = rng.choice([5, 13, 30, 60])
                C = rng.choice([5, 13, 30, 60])
            if kind == "rooms":
                R = rng.choice([8, 16, 40, 80])
                C = rng.choice([8, 16, 40, 80])
            rows = gen_maze(rng, R, C, kind)
            if rows is None:
                continue
            data = batch_bytes(rng, [rows])
            want = naive_solve_all(data)
            got = main.solve_all(data)
            total += 1
            if got != want:
                bad += 1
                if bad <= 3:
                    print(f"MISMATCH kind={kind} R={R} C={C} "
                          f"want={want} got={got}")
                    print("\n".join(rows))
        status = "OK" if bad == 0 else f"FAIL ({bad} mismatches)"
        print(f"family {kind}: {per_family} mazes -> {status}")
        assert bad == 0, f"family {kind} failed"
    # 6. T=64 batch (one batch of 64 mixed mazes, as the hidden tests do)
    batch = []
    while len(batch) < 64:
        rows = gen_maze(rng, rng.choice([5, 13, 30, 60]),
                        rng.choice([5, 13, 30, 60]),
                        rng.choice(kinds))
        if rows is not None:
            batch.append(rows)
    data = batch_bytes(rng, batch)
    assert main.solve_all(data) == naive_solve_all(data), "T=64 mismatch"
    total += 64
    print("batch T=64 mixed: OK")
    print(f"random: {total} mazes (seed {seed}), 100% match with naive "
          f"reference BFS")
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main_test()
