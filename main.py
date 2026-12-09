"""64-Maze Blitz: fastest Python solver.

Reads a batch of mazes from $MAKEFUN_INPUT_DIR/<id>.in (the only file in
that directory; /input on the grading container) and writes one answer per
maze to $MAKEFUN_OUTPUT_DIR/<id>.out (/output on the container). Falls back
to stdin/stdout when the input directory holds no file (the listing's
sample check), so the same program also answers the sample through a pipe.

Method: bidirectional breadth-first search over a flat grid padded with
walls, expanding the smaller frontier first. See DESIGN.md for the
termination argument and the benchmark numbers.
"""

import os
from collections import deque

WALL = 35  # ord('#')


def _expand(q, own, other, g, w, depth, best):
    # Expand one full BFS layer of q. Neighbours are unrolled (no tuple
    # allocated per node). `own`/`other` are the two distance arrays.
    for _ in range(len(q)):
        u = q.popleft()
        du = depth + 1
        v = u - 1
        if g[v] != WALL and own[v] == -1:
            dv = other[v]
            if dv != -1:
                cand = du + dv
                if best is None or cand < best:
                    best = cand
            else:
                own[v] = du
                q.append(v)
        v = u + 1
        if g[v] != WALL and own[v] == -1:
            dv = other[v]
            if dv != -1:
                cand = du + dv
                if best is None or cand < best:
                    best = cand
            else:
                own[v] = du
                q.append(v)
        v = u - w
        if g[v] != WALL and own[v] == -1:
            dv = other[v]
            if dv != -1:
                cand = du + dv
                if best is None or cand < best:
                    best = cand
            else:
                own[v] = du
                q.append(v)
        v = u + w
        if g[v] != WALL and own[v] == -1:
            dv = other[v]
            if dv != -1:
                cand = du + dv
                if best is None or cand < best:
                    best = cand
            else:
                own[v] = du
                q.append(v)
    return best


def solve_maze(g, w, n, s, e):
    """Shortest 4-dir path S->E over padded flat grid g, or -1.

    g: bytes/bytearray of length n, walls '#', padded so index arithmetic
    never leaves the grid. w: padded row width. s, e: flat indices.
    """
    ds = [-1] * n
    de = [-1] * n
    ds[s] = 0
    de[e] = 0
    qs = deque([s])
    qe = deque([e])
    fs = 0  # depth of the S frontier currently queued
    fe = 0  # depth of the E frontier currently queued
    best = None
    while qs and qe:
        if len(qs) <= len(qe):
            # Expand one full S layer (nodes at depth fs -> fs+1).
            best = _expand(qs, ds, de, g, w, fs, best)
            fs += 1
        else:
            # Expand one full E layer (nodes at depth fe -> fe+1).
            best = _expand(qe, de, ds, g, w, fe, best)
            fe += 1
        # Stop only when no undiscovered path can beat best. Any
        # undiscovered path has length >= fs + fe + 1 (proof in DESIGN.md:
        # its last S-visited node sits at depth >= fs and its first
        # E-visited node at distance >= fe, with at least one edge between
        # them). So once best <= fs + fe + 1, best is optimal.
        if best is not None and best <= fs + fe + 1:
            return best
    return -1 if best is None else best


def solve_all(data: bytes):
    """Solve every maze in a batch; return answers as strings."""
    toks = data.split()
    if not toks:
        return []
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
            row = toks[i]
            i += 1
            if len(row) != c:
                # A short/long row would silently resize the bytearray and
                # shift every later index; fail loudly instead.
                raise ValueError(f"maze row {rr}: len {len(row)} != C {c}")
            g[(rr + 1) * w + 1:(rr + 1) * w + 1 + c] = row
        s = g.find(b"S")
        e = g.find(b"E")
        if s == -1 or e == -1:
            raise ValueError("maze without S or E")
        out.append(str(solve_maze(g, w, n, s, e)))
    return out


def main():
    # Mount locations: the grader passes them as MAKEFUN_INPUT_DIR /
    # MAKEFUN_OUTPUT_DIR (on the server's docker driver those ARE /input
    # and /output; on `grade-local --driver process` they are host temp
    # dirs). Fall back to the container paths when unset. A program that
    # hardcodes /input scores 0 under the process driver: it reads a stale
    # /input and its outputs never reach the scorer (proven 9 Des 2026:
    # grade-local gave 0/3 with files: [] before this fix).
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(os.listdir(input_dir))
    except OSError:
        names = []
    # The grader mounts exactly one <id>.in; prefer a .in file so a stray
    # entry can never hijack the run.
    in_names = [nm for nm in names if nm.endswith(".in")]
    if in_names:
        name = in_names[0]
        with open(os.path.join(input_dir, name), "rb") as f:
            data = f.read()
        answers = solve_all(data)
        os.makedirs(output_dir, exist_ok=True)
        base = name[:-3]
        with open(os.path.join(output_dir, base + ".out"), "w") as f:
            f.write("\n".join(answers))
            f.write("\n")
    else:
        # No input file: sample check over stdin/stdout. Read until EOF
        # (one os.read can short-read on a pipe).
        chunks = []
        while True:
            chunk = os.read(0, 1 << 20)
            if not chunk:
                break
            chunks.append(chunk)
        data = b"".join(chunks)
        answers = solve_all(data)
        os.write(1, ("\n".join(answers) + "\n").encode())


if __name__ == "__main__":
    main()
