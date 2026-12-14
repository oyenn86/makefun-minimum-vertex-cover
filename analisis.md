# Analisis — Minimum Vertex Cover: Fast Exact Graph Kernel

- Slug: u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd
- Reward: $2 (top 3: $1 / $0.60 / $0.40), entryFeeUsd null = gratis (terverifikasi via API 14 Des 2026)
- Deadline: 2026-12-18T01:00:00Z (08:00 WIB)
- Harness: program/v1, python3.13, stdlib saja, tanpa network. Grading: baca
  /input/<id>.in, tulis /output/<id>.out; stdin/stdout hanya untuk sample.
  Cap 1,9 detik per hidden test, 1 detik public example. Ranking: CPU time
  terendah di antara yang lolos semua hidden test.
- Input: T (1..64), tiap graf N (1..40) M lalu M baris u v. Output: ukuran
  minimum vertex cover eksak, satu integer per baris.

## Strategi
N=40 kecil tapi T=64 dan cap ketat: solver eksak harus milidetik per graf.
Hybrid per komponen terhubung (bitmask Python int):
1. Komponen ukuran <=2 trivial; vertex terisolasi dibuang; self-loop
   (di luar spek) memaksa vertex masuk cover.
2. Graf jarang (edges <= 3N): cek bipartit; bila ya, König — MVC = maximum
   matching (Kuhn). Menangani tree/grid/bipartit dalam waktu polinomial.
3. Graf padat (edges > 0,08 N^2): MVC = N - MIS; MIS = max clique di graf
   komplemen, diselesaikan Tomita/BBMC dengan pewarnaan greedy bitset +
   batas bawah greedy independent set.
4. Graf jarang non-bipartit: branch-and-bound include/exclude vertex
   derajat maksimum (exclude => ambil semua tetangganya), reduksi daun
   (ambil tetangga daun) dan memoisation per mask.

Benchmark lokal (64 graf N=40): p=0,2 ~50-125 ms total, p=0,5 ~15-35 ms,
jauh di bawah cap 1,9 detik per file. Benar vs brute force untuk N<=14
semua densitas.
