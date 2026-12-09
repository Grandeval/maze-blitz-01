# Design Doc — 64-Maze Blitz: Fastest Python Solver Wins

Kompetisi: `u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142`
Pot $2 (3 besar berbagi), 1652 peserta, deadline 2026-12-15T01:00:00Z, GRATIS.
Work item kantor #13. Kuota hari ini UTC 0/3.

## Fakta dari RULES.txt (otoritas — dibaca tuntas 9 Des 2026)

- Program = `main.py` di root repo, Python 3.13, stdlib saja, tanpa network.
- **I/O FILE, bukan stdin/stdout**: baca `$MAKEFUN_INPUT_DIR/<id>.in`
  (satu-satunya file di direktori itu; `/input` di container grading),
  tulis `$MAKEFUN_OUTPUT_DIR/<id>.out` (`/output` di container). Env var
  dengan fallback ke path container — WAJIB, bukan opsional: di
  `grade-local --driver process` mount disampaikan sebagai direktori host
  sementara lewat env var; program yang hardcode `/input` membaca
  `/input` basi di host dan output-nya tidak pernah sampai ke scorer
  (terbukti 9 Des 2026: grade-local 0/3, `files: []`, sebelum perbaikan).
  Di driver docker server, env var bernilai `/input`/`/output` sendiri,
  jadi satu kode jalan di semua driver. stdin ditutup saat grading,
  stdout tidak dibaca — program yang hanya print jawaban menulis NOTHING.
  Sample check di listing (`python3 main.py < sample.txt`) menyesatkan;
  yang benar file I/O. Fallback stdin/stdout hanya bila direktori input
  kosong (untuk sample check listing).
- Time cap **0,75 dtk wall per test**, termasuk start interpreter. Tiap test
  maks **250.000 sel** total (bukan 64×120×120 = 921.600 — RULES membatasi).
  12 hidden test, masing-masing 1–64 maze, R/C 2..120.
- Tiap maze tepat satu `S` dan satu `E`, sel berbeda. Jawaban -1 atau >= 1.
- Perbandingan jawaban per baris (CR/LF, spasi akhir baris, baris kosong
  setelah jawaban terakhir diabaikan).
- **Skor = CPU time total terendah** (net of null-entry control), yang lolos
  semua hidden test. Final: heat, 5 timed round, trimmed mean; finalis
  playoff 3 round. "Later entry passes an earlier only if faster at 95%
  confidence" — kecepatan adalah segalanya, setelah kebenaran.
- Reference house (BFS layer-by-layer, flat grid + padding tembok):
  0,09–0,21 dtk wall per hidden test di grader mereka; null entry 0,04–0,14.
  Grader ~4x lebih lambat dari laptop cepat. Cap 0,75 dtk > 3x reference.
- Repo maks 1 MiB. Entri dijalankan 2x, jawaban harus identik.
- **CATATAN RECORDING**: `makefun record` DITOLAK server untuk kompetisi ini
  (HTTP 400, 9 Des 2026 ~14:15 WIB): "does not take recorded transcripts:
  its entries upload their transcripts (a bundle or loose files)".
  Jadi TIDAK ada live recording; parent membundle sesi Muse app
  (+ --muse-usage) saat submit. Ini bukan kegagalan build — cara kompetisi
  ini memang bundle, bukan record.
- Hidden test terberat: 122.000–250.000 sel/test. Jenis: 64 maze kecil +
  edge (jawaban 1–119, 6 unreachable), random walls 30–60, mixed 2–70
  (jawaban s.d. 1.143), dense walls 40–120, rooms+doors, open grids 81–120,
  26 maze dengan 23 UNREACHABLE (S/E di kantong kecil, sisanya terbuka),
  cave maps, serpentine/spiral (jawaban s.d. 4.039!), perfect/braided maze
  (jawaban s.d. 1.807), satu 120×120 braided (jawaban 398).

## Budget kinerja (target)

- Practice test (40 maze, ~212.000 sel): reference ~0,19–0,22 dtk di grader.
  Target lokal (VM ini, Python 3.12): total run (termasuk start interpreter)
  **< 0,08 dtk** pada practice test, dan **< 0,15 dtk** pada worst-case
  sintetis 250.000 sel. Margin > 4x terhadap cap 0,75 dtk di mesin lokal
  (grader ~4x lebih lambat → ~0,3–0,6 dtk di sana, masih di bawah cap,
  dan di bawah reference bila reference diukur di mesin yang sama).
- Kebenaran: 100% cocok dengan BFS referensi naif pada ribuan maze acak
  (semua keluarga: terbuka, tembok acak, koridor serpentine, unreachable).

## Opsi pendekatan

### Opsi A — BFS deque biasa atas pasangan (r, c) + set visited
- Pro: paling mudah ditulis, jelas benar.
- Kontra: tuple + set/dict per sel = overhead besar. RULES sendiri bilang
  "a search that does more work at each cell than the reference (pairs of
  coordinates, dictionaries or sets) is slower in proportion". Ditolak
  sebagai implementasi final (hanya dipakai sebagai REFERENSI kebenaran).

### Opsi B — BFS satu arah, flat grid + padding tembok (== reference house)
- Pro: sederhana, terbukti 0,09–0,21 dtk di grader. Neighbour branch-free
  (idx±1, idx±W, tembok padding memblokir tepi).
- Kontra: pada maze unreachable dengan S/E di kantong kecil + area terbuka
  luas, BFS menjelajah SELURUH area terbuka (~14.400 sel/maze × 23 maze).
  Pada open grid jawaban pendek, BFS menjelajah belah ketupat penuh
  sampai kedalaman jawaban. Ini baseline yang harus dikalahkan, bukan target.

### Opsi C — Bidirectional BFS, flat grid + padding, expand-frontier-terkecil
- Pro: kerja ~2·b^(d/2) vs b^d pada kasus terjangkau; pada unreachable
  berkantong, sisi kantong habis dalam beberapa lapis → berhenti setelah
  menjelajah kantong + beberapa lapis sisi lain (bukan seluruh area terbuka).
  Pada koridor serpentine (branching ~1) kedua ujung berjalan saling
  mendekat sehingga jumlah simpul yang dikunjungi kira-kira sama dengan
  BFS satu arah, tapi dengan konstanta per simpul yang lebih rendah
  setelah optimasi (lihat BENCHMARK.md — diukur, bukan diklaim: vs BFS
  satu arah di mesin yang sama, bidi menang di open/dense, seri di
  pocket/serpentine pada v1, menang tipis setelah unroll tetangga E2).
- Kontra: logika terminasi lebih halus (risiko jawaban tidak minimal bila
  berhenti terlalu dini) → wajib dibuktikan dengan ribuan maze acak vs
  referensi A. Mitigasi: terminasi konservatif — berhenti hanya bila
  `best <= fs + fe + 1` (batas bawah terbukti untuk path yang belum
  ditemukan; bukti lengkap di bawah — batas `+2` TIDAK berlaku),
  dan verifikasi brute-force.
- Dipilih: **C**.

### Opsi D — A* dengan heuristik Manhattan + heapq
- Pro: di open grid sangat sedikit sel dikunjungi.
- Kontra: heap per node lebih mahal dari deque; heuristik menyesatkan di
  maze berdinding (menjelajah jalan buntu yang "dekat" E); implementasi
  bidirectional A* lebih rumit dan rawan. Tidak dipilih — C lebih dapat
  diprediksi dan lebih cepat di keluarga maze berdinding/serpentine yang
  mendominasi hidden test.

### Opsi E — BFS dari E saja / precompute lain
- Tidak ada: tiap maze independen, tidak ada yang bisa dipakai ulang antar
  maze (kecuali tidak ada). BFS dari E == BFS dari S (simetris).

## Keputusan: Opsi C + I/O cepat

1. **Parsing**: baca SELURUH file sebagai `bytes` sekali (`open(...,'rb').read()`),
   `split()` untuk token angka + baris maze. Hindari `input()`/per-baris.
2. **Grid**: tiap maze jadi satu `bytes` datar (baris digabung, tanpa `\n`),
   diapit padding: lebar `W = C+2`, baris atas/bawah penuh `#`, tiap baris
   diawali/diakhiri `#`. Tetangga = `idx-1, idx+1, idx-W, idx+W` — tanpa
   cek tepi (padding tembok memblokir). `S`/`E` dicari via `bytes.find`.
3. **Visited + jarak**: dua `list[int]` flat `[-1]*n` (alokasi C-level, cepat),
   dua `collections.deque` int. Tidak ada tuple/set/dict di hot loop.
4. **Bidirectional BFS lapis-per-lapis, expand sisi dengan frontier terkecil**,
   terminasi konservatif (lihat bawah). Jawaban = min kandidat pertemuan.
5. **Early exits murah**: S bertetangga E → 1 (ditangani alami oleh BFS,
   tidak perlu cabang khusus — lapis pertama langsung ketemu; hindari
   micro-opt yang menambah cabang).
6. **Output**: kumpulkan jawaban per maze dalam `list[str]`, satu
   `"\n".join(...)` + tulis sekali ke `$MAKEFUN_OUTPUT_DIR/<id>.out`.
7. **Mode ganda (aman)**: bila direktori input ada isinya → mode file
   (grading). Bila tidak ada file (mis. sample check listing) → baca
   stdin, tulis stdout. Cabang ini hanya dievaluasi sekali di awal, nol
   biaya di hot path. Direktori input/output dibaca dari
   `$MAKEFUN_INPUT_DIR` / `$MAKEFUN_OUTPUT_DIR` (fallback `/input` /
   `/output`) — WAJIB untuk `grade-local --driver process` (lihat atas).
   `/output` dibuat bila belum ada (`makedirs(exist_ok=True)`).

## Terminasi bidirectional BFS (bukti)

- `fs`, `fe` = kedalaman frontier S / E yang sudah diekspansi penuh.
  Setelah ekspansi satu lapis penuh, semua simpul S-visited yang belum
  diekspansi berkedalaman tepat `fs` (dan simetris `fe` untuk E).
- Ambil path S–E manapun yang BELUM ditemukan, panjang L. Tidak ada
  simpulnya yang dikunjungi kedua sisi (kalau ada, pertemuan itu sudah
  tercatat saat sisi kedua men-generate simpul tersebut).
- Misal `p_k` = simpul S-visited terakhir di path itu (dari ujung S),
  `p_m` = simpul E-visited pertama (dari ujung S). Karena tak ada simpul
  ganda, `k < m`, jadi `k + 1 <= m`.
- `p_k` belum diekspansi dari S (kalau sudah, `p_{k+1}` sudah S-visited),
  jadi `distS[p_k] = fs`, dan `distS[p_k] <= k` → `fs <= k`.
  Simetris: `distE[p_m] = fe`, dan `distE[p_m] <= L - m` → `fe <= L - m`.
- Maka `L = (L - m) + m >= fe + (k + 1) >= fe + fs + 1`.
- Jadi: SETIAP path yang belum ditemukan punya panjang `>= fs + fe + 1`.
  Bila kandidat terbaik `best` sudah ditemukan DAN `best <= fs + fe + 1`,
  tidak ada path lebih pendek yang belum ditemukan → `best` optimal,
  berhenti. (Catatan: batas `+2` TIDAK berlaku — path dengan panjang
  tepat `fs + fe + 1` mungkin ada; kondisi berhenti memakai `+1`.)
- Bila satu sisi kehabisan frontier (deque kosong) sebelum bertemu → -1
  (atau `best` bila sudah ketemu).
- Verifikasi empiris: ribuan maze acak vs BFS naif (opsi A) — 7.050 maze
  (14 keluarga × 2 seed + batch T=64), 0 mismatch; diulang penuh tiap
  perubahan solver. (Angka lama 2.936 maze v1 sudah digantikan angka ini.)

## Constraints bernomor (§4.11 #4)

- FLOOR: tanpa stub, tanpa test di-skip, tanpa secret di source, tanpa
  supresi checker.
- DIMENSI: kit check 0 failed (`grade-local`, 3/3 case lolos, 100/100);
  kebenaran 100% vs referensi naif pada 7.050 maze acak (14 keluarga,
  2 seed); practice test total run lokal < 0,08 dtk (terukur 50 ms);
  worst-case sintetis 250.000 sel < 0,15 dtk (terukur 64 ms); ukuran repo
  <= 1 MiB (terukur ~82 KiB); jawaban byte-identik pada 2 run (diuji di
  `test_maze.py`).
- Constraint eksternal: kit check + grader lokal (bukan hanya test sendiri).

## Rencana tugas (checklist)

1. [x] Unduh kit, baca RULES.txt tuntas, baca kit.json/manifest/contoh.
2. [x] Coba `record` → ditolak server (bukan bundle) — catat, lanjut tanpa record.
3. [x] Design doc ini (DESIGN.md).
4. [x] TDD: `test_maze.py` — sample persis + generator acak + BFS referensi
   naif; jalankan, lihat GAGAL dulu (ModuleNotFoundError main).
5. [x] Implementasi `main.py` v1 di folder repo (langsung di path repo).
6. [x] Verifikasi sample + 3 contoh kit (ex1/ex2/practice) byte-identik
   (termasuk via `main()` file I/O + determinisme 2-run).
7. [x] Benchmark worst-case (64×120×120 terbuka/padat/unreachable +
   serpentine + practice) + BENCHMARK.md, iterasi satu-perubahan-per-ukur
   (E1 revert, E2 keep, E3 revert — semua tercatat).
8. [x] `LICENSE` MIT + SPDX literal, `.makefun/owner.json`,
   `README.md` (3 badge resmi, link ke halaman bounty) — README final
   lewat >= 2 pesan terpisah.
9. [x] Review subagent segar (adversarial); temuan Critical C1 sudah
   kedaluwarsa (grade-local 100/100 sebelum review selesai); Important
   I1–I6 + Minor M1–M4, M6–M8 diperbaiki (lihat BENCHMARK.md + laporan
   koordinator). I5 (nama repo final) urusan parent saat buat repo.
10. [x] `grade-local` sampai 0 failed: 100/100, 3/3 case, L1 reproduced
    byte for byte (run final setelah perbaikan reviewer menyusul di
    BENCHMARK.md). JANGAN compress, JANGAN bundle,
    JANGAN submit, JANGAN buat repo GitHub, JANGAN push (tugas parent).

## Catatan review (9 Des 2026, subagent reviewer segar)

- Verdict awal: PERLU PERBAIKAN (C1 + I1–I6 + M1–M8). Yang diperiksa dan
  DINYATAKAN BENAR oleh reviewer: terminasi `best <= fs + fe + 1`,
  rumus kandidat `du + dv`, parsing `split()`, padding anti-wrap,
  LICENSE + SPDX, owner.json persis, ukuran repo, determinisme.
- C1 (grade-local belum dijalankan) kedaluwarsa: run kedua grade-local
  memberi 100/100 SEBELUM review selesai — reviewer membaca snapshot
  lama. Bukti ada di BENCHMARK.md.
- I1: `__pycache__` dihapus + `.gitignore` ditambahkan.
- I2: kontradiksi `+2` di Opsi C diperbaiki → `+1` (kode sudah benar).
- I3: keluarga test ditambah rooms/perfect/braided/cave/corridor/
  pocket-door/diagonal/walls0.45 + batch T=64 + test `main()` file I/O +
  determinisme 2-run + byte-compare kit examples (bukan token-split).
- I4: angka wall diukur ulang lewat `main()` mode file (bukan v1);
  klaim "menang di semua keluarga" dan "grader ~2x" diperbaiki.
- I5: nama repo `Grandeval/maze-blitz-01` masih usulan — parent yang
  memutuskan saat membuat repo; bila berbeda, sesuaikan badge rank/reward.
- I6: jumlah maze diperbaiki (7.050, 2 seed); checklist ini dicentang.
- M1–M4: hardening main.py (guard panjang baris, S/E hilang, pilih
  file `.in`, stdin read-loop sampai EOF). M5 (token guard) diterima
  apa adanya — input valid per RULES. M6: pocket-door + corridor +
  seed kedua. M7: baris mati bench.py dihapus; test skip bila kit
  tidak ada. M8: byte-compare + test determinisme kini membuktikan
  klaim README.
