# 64-Maze Blitz — Fastest Python Solver

[![64-Maze Blitz](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Grandeval/maze-blitz-01/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Grandeval/maze-blitz-01/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the [64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) bounty on make.fun — a Python program that reads a batch of up to 64 mazes and prints the fewest 4-direction steps from `S` to `E` (or `-1`) for each, as fast as possible.

## How it works

**Bidirectional BFS over a flat grid padded with walls, expanding the
smaller frontier first** — with a provably optimal early stop (`best <=
fs + fe + 1`, proof in `DESIGN.md`). On open grids it visits roughly
`2·b^(d/2)` cells instead of `b^d`; on mazes where `S` or `E` is boxed in
a small pocket it stops after exploring the pocket plus a few layers of
the other side instead of the whole open area.

Engineering details:

- One `bytes.split()` pass parses the whole batch; each maze becomes a
  single flat `bytearray` with a `#` border, so neighbours are plain
  index arithmetic (`i-1`, `i+1`, `i-W`, `i+W`) with no edge checks.
- Two `deque`s + two flat `list[int]` distance arrays; neighbours
  unrolled (no tuple allocated per cell).
- Reads `$MAKEFUN_INPUT_DIR/<id>.in`, writes `$MAKEFUN_OUTPUT_DIR/<id>.out`
  (file I/O, as the rules require — `/input` and `/output` on the grading
  container; the env vars resolve to those paths there, and to the
  driver's host directories under `grade-local --driver process`).
  Falls back to stdin/stdout when the input directory is empty, so the
  listing's sample check works too.

## Speed (local VM, Python 3.12 — full process, interpreter start included)

| case | cells | wall time |
|---|---|---|
| practice test (40 mazes, kit) | 212,393 | ~50 ms |
| open 17×120×120 | 244,800 | ~59 ms |
| dense walls 17×120×120 | 244,800 | ~40 ms |
| pocket-unreachable 17×120×120 | 244,800 | ~33 ms |
| serpentine 17×120×120 | 244,800 | ~64 ms |
| stress: open 64×120×120 (above the 250k cap) | 921,600 | ~142 ms |

Cap is 750 ms per test; the house reference BFS needs 0.09–0.21 s on
the graders (a different machine — not directly comparable to local
numbers). Worst in-cap case here is ~64 ms locally — more than 11× under
the cap. On the same machine, bidirectional BFS is ~2.2× faster than
one-way BFS on the practice test; on 1-cell corridors and walled pockets
it is about even with one-way BFS (same cells visited, two-sided
overhead). Full numbers and the optimisation log: `BENCHMARK.md`.

## Correctness

- Sample from the brief: `8`, `-1` — exact.
- All 3 public kit examples byte-identical to the reference outputs.
- `grade-local` (kit CLI, `--driver process`, Python 3.13): **100/100
  points, 3/3 cases passed** (ex1-brief 34/34, ex2-edges 33/33,
  p1-practice 33/33), L1 regrade reproduced byte for byte.
  (First run scored 0/3 — the entry hardcoded `/input`, which the
  process driver does not mount; fixed by reading `MAKEFUN_INPUT_DIR` /
  `MAKEFUN_OUTPUT_DIR` with fallback. See `DESIGN.md`.)
- 7,050 random mazes in 14 families (open, random walls 0.2–0.45,
  serpentine corridors, walled pockets with/without a door, rooms+doors,
  perfect/braided mazes, cave maps, 2×120/120×2 corridors,
  diagonal-only) over 2 seeds, plus a mixed T=64 batch — 100% match
  with a naive reference BFS.
- Two runs of the practice test produce byte-identical output.

## Files

- `main.py` — the solver (Python 3.13 stdlib only, no network).
- `DESIGN.md` — design doc: approaches considered, trade-offs, the
  termination proof, numbered quality constraints.
- `BENCHMARK.md` — measured numbers for every optimisation attempt,
  including the ones reverted and why.
- `test_maze.py` — sample test, kit-example check, random-maze
  differential test vs the naive reference BFS.
- `bench.py`, `compare.py` — benchmark harness and variant comparison.
- `LICENSE` — MIT.

## Run it

```sh
python3 main.py < sample.txt   # sample check via stdin/stdout
```

For grading, the runner mounts one test file at `/input/<id>.in` and reads
`/output/<id>.out`.
