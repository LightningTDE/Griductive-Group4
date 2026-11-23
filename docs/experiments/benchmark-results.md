# Kết quả thực nghiệm Mục 4.5

Chạy lặp 3 lần sau 1 lần warm-up trên bộ 10 màn chơi cố định (`timeout = 60s`). Thời gian báo cáo là trung vị (median).

## 1. Bảng tổng hợp 10 màn chơi cố định

| Puzzle | Board | State | Unique | Semantic | Vars (P/A) | Clauses | Steps | SAT | Dec | Prop | Back | Median (ms) | Stable |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `3x3-202611227` | 3x3 | SOLVED | True | True | 9/0 | 48 | 8 | 33 | 0 | 231 | 0 | 1.24 | True |
| `3x3-541031772` | 3x3 | SOLVED | True | True | 9/0 | 86 | 8 | 44 | 4 | 306 | 0 | 1.68 | True |
| `3x3-572081302` | 3x3 | SOLVED | True | True | 9/0 | 70 | 8 | 39 | 0 | 244 | 0 | 1.52 | True |
| `3x4-202611324` | 3x4 | SOLVED | True | True | 12/0 | 211 | 11 | 70 | 58 | 610 | 0 | 4.93 | True |
| `3x4-615524339` | 3x4 | SOLVED | True | True | 12/0 | 171 | 11 | 58 | 0 | 460 | 0 | 3.08 | True |
| `4x4-202611421` | 4x4 | SOLVED | True | True | 16/0 | 121 | 15 | 131 | 41 | 1537 | 3 | 7.86 | True |
| `4x4-215542722` | 4x4 | SOLVED | True | True | 16/0 | 116 | 15 | 102 | 0 | 1050 | 0 | 5.62 | True |
| `4x4-860727943` | 4x4 | SOLVED | True | True | 16/0 | 200 | 15 | 118 | 101 | 1114 | 0 | 6.93 | True |
| `5x5-202611518` | 5x5 | SOLVED | True | True | 25/0 | 565 | 24 | 242 | 477 | 3960 | 3 | 101.57 | True |
| `5x5-276594025` | 5x5 | SOLVED | True | True | 25/0 | 948 | 24 | 185 | 235 | 3002 | 0 | 59.84 | True |

## 2. Chi phí tách riêng: Uniqueness Audit vs Deduction Loop

| Puzzle | Board | Audit SAT | Audit Dec | Audit Prop | Audit Back | Audit (ms) | Ded SAT | Ded Dec | Ded Prop | Ded Back | Ded (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `3x3-202611227` | 3x3 | 2 | 0 | 18 | 0 | 0.19 | 31 | 0 | 213 | 0 | 0.86 |
| `3x3-541031772` | 3x3 | 2 | 0 | 18 | 0 | 0.26 | 42 | 4 | 288 | 0 | 1.23 |
| `3x3-572081302` | 3x3 | 2 | 0 | 18 | 0 | 0.23 | 37 | 0 | 226 | 0 | 1.11 |
| `3x4-202611324` | 3x4 | 2 | 0 | 24 | 0 | 0.57 | 68 | 58 | 586 | 0 | 4.11 |
| `3x4-615524339` | 3x4 | 2 | 0 | 24 | 0 | 0.49 | 56 | 0 | 436 | 0 | 2.34 |
| `4x4-202611421` | 4x4 | 2 | 0 | 32 | 0 | 0.53 | 129 | 41 | 1505 | 3 | 7.02 |
| `4x4-215542722` | 4x4 | 2 | 0 | 32 | 0 | 0.47 | 100 | 0 | 1018 | 0 | 4.84 |
| `4x4-860727943` | 4x4 | 2 | 0 | 32 | 0 | 0.68 | 116 | 101 | 1082 | 0 | 5.91 |
| `5x5-202611518` | 5x5 | 2 | 0 | 50 | 0 | 2.31 | 240 | 477 | 3910 | 3 | 98.64 |
| `5x5-276594025` | 5x5 | 2 | 0 | 50 | 0 | 3.57 | 183 | 235 | 2952 | 0 | 55.56 |

## 3. Các trường hợp biên (Ambiguous / Error / Timeout)

| Case | State | Unique | Complete | Steps | SAT | Time (ms) | Chi tiết |
|---|---|---|---|---:|---:|---:|---|
| `edge-ambiguous-3x3` | STUCK_AMBIGUOUS | False | True | 0 | 19 | 0.21 | - |
| `edge-corrupt-input` | ERROR | False | False | 0 | 0 | 0.05 | JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1) |
| `edge-timeout-5x5` | TIMEOUT | False | False | 0 | 0 | 0.27 | UniquenessChecker exceeded deadline before encoding. |

## 4. Biểu đồ

![CNF Clauses vs SAT Calls](chart-scaling-clauses-sat.svg)

![Median Runtime Breakdown](chart-runtime-breakdown.svg)
