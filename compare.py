"""Compare two solver variants with CPU time (process_time), 5 reps each.
Usage: python3 compare.py <variant_module_path> [<variant_module_path> ...]
Each variant module must expose solve_all(data: bytes).
"""
import importlib.util
import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_maze import gen_maze, batch_bytes  # noqa: E402

KIT = os.path.normpath(os.path.join(
    HERE, "..", "maze-blitz-kit-20261209",
    "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit"))


def load_variant(path):
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return name, mod


def make_batch(kind, count, R, C, seed):
    rng = random.Random(seed)
    mazes = []
    while len(mazes) < count:
        rows = gen_maze(rng, R, C, kind)
        if rows is not None:
            mazes.append(rows)
    return batch_bytes(rng, mazes)


def main_cmp():
    paths = sys.argv[1:]
    variants = [load_variant(p) for p in paths]
    cases = []
    with open(os.path.join(KIT, "examples", "input", "p1-practice.in"),
              "rb") as f:
        cases.append(("practice", f.read()))
    cases.append(("W2 open", make_batch("open", 17, 120, 120, 11)))
    cases.append(("W3 dense", make_batch("walls0.4", 17, 120, 120, 22)))
    cases.append(("W4 pocket", make_batch("pocket", 17, 120, 120, 33)))
    cases.append(("W5 serpentine", make_batch("serpentine", 17, 120, 120, 44)))
    cases.append(("W1 stress", make_batch("open", 64, 120, 120, 55)))

    header = f"{'case':<14}" + "".join(f"{n:>14}" for n, _ in variants)
    print(header)
    for cname, data in cases:
        row = f"{cname:<14}"
        ref = None
        for vname, vmod in variants:
            got = vmod.solve_all(data)
            if ref is None:
                ref = got
            assert got == ref, f"{vname} mismatch on {cname}"
            ts = []
            for _ in range(5):
                t0 = time.process_time()
                vmod.solve_all(data)
                ts.append((time.process_time() - t0) * 1000)
            row += f"{statistics.median(ts):>13.1f}m"
        print(row)
    print("(median CPU ms over 5 reps, process_time)")


if __name__ == "__main__":
    main_cmp()
