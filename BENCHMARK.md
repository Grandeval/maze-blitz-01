# BENCHMARK — 64-Maze Blitz

Mesin lokal: VM ini, Python 3.12.3, 4 CPU (shared cell 1,5 CPU).
Grader: Python 3.13, 1 CPU, ~4x lebih lambat dari laptop cepat (RULES).
Cap: **750 ms wall per test** (termasuk start interpreter).
House reference (BFS satu arah, flat+padding): 0,09–0,21 dtk di grader
mereka; null entry 0,04–0,14 dtk. Target: jauh di bawah reference.

Metode ukur: `bench.py` — CPU `solve_all()` in-process + wall full-process
(start interpreter + import + solve, median 3 run). Kolom `bidi` vs `plain`
= CPU in-process; `wall` = full-process.

## Baseline v1 — bidirectional BFS, deque + 2 array jarak + tuple tetangga

| case | sel | bidi CPU | plain CPU | win | full wall |
|---|---|---|---|---|---|
| practice (40 maze, 212k) | 212.393 | 23,2 ms | 44,9 ms | 1,9x | 49,4 ms |
| W2 open 17x120x120 | 244.800 | 34,4 ms | 50,1 ms | 1,5x | 64,3 ms |
| W3 dense-walls0.4 17x120x120 | 244.800 | 9,1 ms | 19,6 ms | 2,2x | 38,3 ms |
| W4 pocket-unreachable 17x120x120 | 244.800 | 1,3 ms | 1,1 ms | 0,8x | 32,2 ms |
| W5 serpentine 17x120x120 | 244.800 | 43,6 ms | 41,0 ms | 0,9x | 65,4 ms |
| W1 STRESS open 64x120x120 (di atas cap) | 921.600 | 117,6 ms | 161,2 ms | 1,4x | 152,1 ms |

Null-ish baseline (start+import+solve 2x2): 26,8 ms wall.
Kebenaran v1: sample OK, kit 3/3 byte-identik, 2.936 maze acak 100% cocok
dengan BFS referensi naif.

Observasi v1:
- Worst case dalam cap: serpentine 65,4 ms wall (0,9x vs plain — bidi tidak
  menang di koridor 1-sel: jumlah simpul dikunjungi sama, overhead per
  simpul lebih besar). Open 64,3 ms. Keduanya ~11x di bawah cap lokal.
- Pocket-unreachable sudah 1,3 ms (plain 1,1 ms — noise; keduanya kecil
  karena sisi kantong habis cepat).
- Per-node cost adalah bottleneck di koridor → optimasi berikutnya:
  antrian list+pointer (ganti deque), unroll tetangga, satu array jarak
  berkode sisi. Satu perubahan per pengukuran, simpan yang menang.

## Eksperimen (ukur: CPU process_time, median 5 rep, 2–3 ulangan)

- **E1 — deque → list+head-pointer: REVERT.** Konsisten ~3–7% LEBIH LAMBAT
  di semua case (practice 22,4→23,2; W1 120,7→122,0 ms). Deque menang.
- **E2 — unroll 4 tetangga (tanpa tuple per simpul): KEEP.** Menang
  konsisten di semua case: practice 22,2→19,9 / 23,2→18,5 (~15%),
  W2 32→27 (~16%), W1 119→99 (~17%), serpentine 33→31,6 (~5–11%).
  Diterapkan ke main.py; test 2.936 maze tetap 100% lolos.
- **E3 — satu array jarak berkode sisi (0=belum, +=S, -=E): REVERT.**
  Hasil campur aduk dalam noise: practice ~seri (19,9 vs 20,3),
  W1 stress menang konsisten (~9%: 98,7→90,2) TAPI W1 di atas cap
  (921k sel, hidden test maks 250k) — sementara serpentine, worst case
  DALAM cap, konsisten ~5% LEBIH LAMBAT (33,2→34,8, 3/3 ulangan).
  Menukar worst case dalam-cap dengan case di luar cap = salah.
  main.py tetap E2.

## Angka final (E2 + perbaikan I/O env-var, diukur ulang 9 Des 2026)

Diukur dengan `bench.py` final: CPU `solve_all()` in-process (median 5
rep, `process_time`) + wall full-process MELALUI `main()` mode file
sebenarnya (data → temp `MAKEFUN_INPUT_DIR`, `python3 main.py`, baca temp
`MAKEFUN_OUTPUT_DIR`; median 5 rep). Python 3.12.3 lokal.

| case | sel | CPU bidi | CPU plain BFS | wall file-mode |
|---|---|---|---|---|
| practice (40 maze, 212k) | 212.393 | 19,6 ms | 43,8 ms | 50,0 ms |
| W2 open 17x120x120 | 244.800 | 27,7 ms | 48,6 ms | 59,0 ms |
| W3 dense-walls0.4 17x120x120 | 244.800 | 7,9 ms | 18,7 ms | 40,3 ms |
| W4 pocket-unreachable 17x120x120 | 244.800 | 1,4 ms | 1,1 ms | 32,6 ms |
| W5 serpentine 17x120x120 | 244.800 | 33,6 ms | 26,5 ms | 63,7 ms |
| W1 STRESS open 64x120x120 (di atas cap) | 921.600 | 100,1 ms | 160,2 ms | 141,7 ms |

Null baseline (start interpreter + import): ~27 ms wall — mendominasi
case kecil. Worst case dalam cap: serpentine ~64 ms wall lokal, ~11,7x
di bawah cap 750 ms. House reference 0,09–0,21 dtk diukur di grader
mereka (mesin berbeda — tidak bisa dibandingkan langsung dengan angka
lokal; yang bisa dibandingkan: di mesin yang sama, bidi 2,2x lebih cepat
dari BFS satu arah pada practice test).

Catatan jujur vs klaim awal: bidi TIDAK menang di semua keluarga vs BFS
satu arah di mesin yang sama — pocket (0,8x) dan serpentine (0,8x pada
run ini; 0,9–1,1x pada run lain, dalam noise) seri/kalah tipis, karena
di koridor 1-sel jumlah simpul yang dikunjungi sama dan overhead dua sisi
lebih besar. Kemenangan bidi ada di open/dense/practice (1,8–2,4x).
Yang penting untuk menang: worst case absolut tetap ~64 ms, dan
`grade-local` di Python 3.13 memberi 100/100 (lihat bawah).

## grade-local (kit CLI, --driver process, Python 3.13.18 lokal)

- Run pertama (9 Des 2026, main.py masih hardcode `/input`): **0/100,
  0/3 case, `files: []`** — process driver menyampaikan mount lewat
  env var, bukan path absolut. Perbaikan: baca `MAKEFUN_INPUT_DIR` /
  `MAKEFUN_OUTPUT_DIR` dengan fallback `/input`/`/output`.
- Run kedua setelah perbaikan: **100/100, 3/3 case** (ex1-brief 34/34,
  ex2-edges 33/33, p1-practice 33/33), L1 regrade reproduced byte for
  byte. Alasan tidak-eligible yang tersisa hanya `no_transcripts` +
  `cost_unpriced` — keduanya urusan parent saat submit (bundle transkrip
  + usage rows), bukan kode.
- Run final setelah perbaikan reviewer: **100/100, 3/3 case** (ex1-brief
  34/34, ex2-edges 33/33, p1-practice 33/33), L1 regrade reproduced byte
  for byte, result_sha256
  `04a97945ed851ffe5c63b28d1e180930818b2c2fc9c93dace573f5dd689b9413`
  (hanya berbeda dari server karena Node lokal v24.22.1 vs v26.13.1 —
  itu Node grader, bukan entri; entri jalan di Python 3.13 seperti di
  server).
