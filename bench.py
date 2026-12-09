"""Benchmarks for maze-blitz main.py (local VM, Python 3.12).

Measures wall time of a full process run (interpreter start included,
like the grader's 0.75 s cap) via subprocess, plus in-process solve_all()
CPU time. Also times a plain one-way BFS (option B == house reference
shape) on the same inputs to quantify the bidirectional win.

Usage: python3 bench.py
"""
import os
import random
import subprocess
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main  # noqa: E402
from test_maze import gen_maze, batch_bytes  # noqa: E402

KIT = os.path.normpath(os.path.join(
    HERE, "..", "maze-blitz-kit-20261209",
    "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit"))


def plain_bfs(g, w, n, s, e):
    """Option B: one-way BFS, flat padded grid (house reference shape)."""
    dist = [-1] * n
    dist[s] = 0
    q = deque([s])
    while q:
        u = q.popleft()
        du = dist[u] + 1
        for v in (u - 1, u + 1, u - w, u + w):
            if g[v] != 35 and dist[v] == -1:
                if v == e:
                    return du
                dist[v] = du
                q.append(v)
    return -1


def plain_solve_all(data: bytes):
    toks = data.split()
    t = int(toks[0])
    i = 1
    out = []
    for _ in range(t):
        r = int(toks[i])
        c = int(toks[i + 1])
        i += 2
        w = c + 2
        n = (r + 2) * w
        g = bytearray(b"#" * n)
        for rr in range(r):
            g[(rr + 1) * w + 1:(rr + 1) * w + 1 + c] = toks[i]
            i += 1
        out.append(str(plain_bfs(g, w, n, g.find(b"S"), g.find(b"E"))))
    return out


def time_subprocess(data: bytes, reps=5):
    """Full process wall time via main()'s real file mode (as grading):
    data -> temp MAKEFUN_INPUT_DIR/case.in, run python3 main.py, read
    temp MAKEFUN_OUTPUT_DIR/case.out. Median of reps."""
    import tempfile
    times = []
    for _ in range(reps):
        with tempfile.TemporaryDirectory() as td:
            ind, outd = os.path.join(td, "in"), os.path.join(td, "out")
            os.makedirs(ind)
            with open(os.path.join(ind, "case.in"), "wb") as f:
                f.write(data)
            env = dict(os.environ, MAKEFUN_INPUT_DIR=ind,
                       MAKEFUN_OUTPUT_DIR=outd)
            t0 = time.perf_counter()
            p = subprocess.run([sys.executable,
                                os.path.join(HERE, "main.py")],
                               env=env, capture_output=True)
            assert p.returncode == 0, p.stderr.decode()[-500:]
            times.append(time.perf_counter() - t0)
            with open(os.path.join(outd, "case.out"), "rb") as f:
                out = f.read()
            want = ("\n".join(main.solve_all(data)) + "\n").encode()
            assert out == want, "subprocess output mismatch"
    times.sort()
    return times[len(times) // 2]


def make_batch(kind, count, R, C, seed):
    rng = random.Random(seed)
    mazes = []
    while len(mazes) < count:
        rows = gen_maze(rng, R, C, kind)
        if rows is not None:
            mazes.append(rows)
    return batch_bytes(rng, mazes)


def main_bench():
    print(f"python: {sys.version.split()[0]} | cpu count: {os.cpu_count()}")
    # null-entry baseline: interpreter start + import only
    null_t = time_subprocess(b"1\n2 2\nSE\n..\n", reps=5)
    print(f"null-ish baseline (start+import+solve 2x2): {null_t*1000:.1f} ms")

    cases = []
    with open(os.path.join(KIT, "examples", "input", "p1-practice.in"),
              "rb") as f:
        cases.append(("practice (40 maze, 212k cells)", f.read()))
    cases.append(("W2 open 17x120x120 (245k cells)",
                  make_batch("open", 17, 120, 120, 11)))
    cases.append(("W3 dense-walls0.4 17x120x120 (245k cells)",
                  make_batch("walls0.4", 17, 120, 120, 22)))
    cases.append(("W4 pocket-unreachable 17x120x120 (245k cells)",
                  make_batch("pocket", 17, 120, 120, 33)))
    cases.append(("W5 serpentine 17x120x120 (245k cells)",
                  make_batch("serpentine", 17, 120, 120, 44)))
    cases.append(("W1 STRESS open 64x120x120 (922k cells, over cap)",
                  make_batch("open", 64, 120, 120, 55)))

    print(f"\n{'case':<48} {'cells':>8} {'bidi':>9} {'plain':>9} {'win':>6}")
    for name, data in cases:
        # count cells from the batch itself
        toks = data.split()
        t = int(toks[0])
        i = 1
        ncells = 0
        for _ in range(t):
            r = int(toks[i]); c = int(toks[i + 1]); i += 2 + r
            ncells += r * c
        t0 = time.perf_counter()
        got = main.solve_all(data)
        bidi_cpu = time.perf_counter() - t0
        t0 = time.perf_counter()
        want = plain_solve_all(data)
        plain_cpu = time.perf_counter() - t0
        assert got == want, f"mismatch on {name}"
        wall = time_subprocess(data, reps=3)
        print(f"{name:<48} {ncells:>8} {bidi_cpu*1000:>8.1f}m "
              f"{plain_cpu*1000:>8.1f}m {plain_cpu/max(bidi_cpu,1e-9):>5.1f}x "
              f"| full-process wall: {wall*1000:.1f} ms")
    print("\ncap: 750 ms wall per test (grader, ~4x slower than a fast laptop)")


if __name__ == "__main__":
    main_bench()
