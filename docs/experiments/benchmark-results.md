# Kết quả thực nghiệm Mục 4.5

Chạy lặp 3 lần sau 1 lần warm-up trên bộ 10 màn chơi cố định (`timeout = 60s`). Thời gian báo cáo là trung vị (median).

## 1. Bảng tổng hợp 10 màn chơi cố định

| Puzzle | Board | State | Unique | Semantic | Vars (P/A) | Clauses | Steps | SAT | Dec | Prop | Back | Median (ms) | Stable |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `3x3-202611227` | 3x3 | SOLVED | True | True | 9/0 | 48 | 8 | 33 | 0 | 231 | 0 | 2.48 | True |
| `3x3-541031772` | 3x3 | SOLVED | True | True | 9/0 | 86 | 8 | 44 | 4 | 306 | 0 | 3.22 | True |
| `3x3-572081302` | 3x3 | SOLVED | True | True | 9/0 | 70 | 8 | 39 | 0 | 244 | 0 | 2.93 | True |
| `3x4-202611324` | 3x4 | SOLVED | True | True | 12/0 | 211 | 11 | 70 | 58 | 610 | 0 | 9.14 | True |
| `3x4-615524339` | 3x4 | SOLVED | True | True | 12/0 | 171 | 11 | 58 | 0 | 460 | 0 | 6.01 | True |
| `4x4-202611421` | 4x4 | SOLVED | True | True | 16/0 | 121 | 15 | 131 | 41 | 1537 | 3 | 14.79 | True |
| `4x4-215542722` | 4x4 | SOLVED | True | True | 16/0 | 116 | 15 | 102 | 0 | 1050 | 0 | 11.02 | True |
| `4x4-860727943` | 4x4 | SOLVED | True | True | 16/0 | 200 | 15 | 118 | 101 | 1114 | 0 | 13.73 | True |
| `5x5-202611518` | 5x5 | SOLVED | True | True | 25/0 | 565 | 24 | 242 | 477 | 3960 | 3 | 176.92 | True |
| `5x5-276594025` | 5x5 | SOLVED | True | True | 25/0 | 948 | 24 | 185 | 235 | 3002 | 0 | 108.59 | True |

## 2. Chi phí tách riêng: Uniqueness Audit vs Deduction Loop

| Puzzle | Board | Audit SAT | Audit Dec | Audit Prop | Audit Back | Audit (ms) | Ded SAT | Ded Dec | Ded Prop | Ded Back | Ded (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `3x3-202611227` | 3x3 | 2 | 0 | 18 | 0 | 0.32 | 31 | 0 | 213 | 0 | 1.68 |
| `3x3-541031772` | 3x3 | 2 | 0 | 18 | 0 | 0.46 | 42 | 4 | 288 | 0 | 2.30 |
| `3x3-572081302` | 3x3 | 2 | 0 | 18 | 0 | 0.39 | 37 | 0 | 226 | 0 | 2.13 |
| `3x4-202611324` | 3x4 | 2 | 0 | 24 | 0 | 0.98 | 68 | 58 | 586 | 0 | 7.45 |
| `3x4-615524339` | 3x4 | 2 | 0 | 24 | 0 | 0.84 | 56 | 0 | 436 | 0 | 4.41 |
| `4x4-202611421` | 4x4 | 2 | 0 | 32 | 0 | 0.90 | 129 | 41 | 1505 | 3 | 12.95 |
| `4x4-215542722` | 4x4 | 2 | 0 | 32 | 0 | 0.88 | 100 | 0 | 1018 | 0 | 9.20 |
| `4x4-860727943` | 4x4 | 2 | 0 | 32 | 0 | 1.27 | 116 | 101 | 1082 | 0 | 11.45 |
| `5x5-202611518` | 5x5 | 2 | 0 | 50 | 0 | 4.29 | 240 | 477 | 3910 | 3 | 170.63 |
| `5x5-276594025` | 5x5 | 2 | 0 | 50 | 0 | 6.58 | 183 | 235 | 2952 | 0 | 99.94 |

## 3. Các trường hợp biên (Ambiguous / Error / Timeout)

| Case | State | Unique | Complete | Steps | SAT | Time (ms) | Chi tiết |
|---|---|---|---|---:|---:|---:|---|
| `edge-ambiguous-3x3` | STUCK_AMBIGUOUS | False | True | 0 | 19 | 0.36 | - |
| `edge-corrupt-input` | ERROR | False | False | 0 | 0 | 0.05 | InvalidClueError: Unable to load puzzle 'edge-corrupt-input.json': Expecting property name enclosed in double quotes: line 1 column 2 (char 1) |
| `edge-timeout-5x5` | TIMEOUT | False | False | 0 | 0 | 0.99 | UniquenessChecker exceeded deadline before encoding. |

## 4. Biểu đồ

![CNF Clauses vs SAT Calls](chart-scaling-clauses-sat.svg)

![Median Runtime Breakdown](chart-runtime-breakdown.svg)
