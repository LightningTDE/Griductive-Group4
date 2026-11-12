# Griductive Solver (Project 2 - CSC14003: Introduction to AI)

Griductive là một trò chơi suy luận dạng lưới ($N \times N$, thường là $3\times 3, 4\times 4, 5\times 5$), trong đó mỗi nhân vật bí mật là **Criminal** (Tội phạm) hoặc **Innocent** (Vô tội). Người chơi và hệ thống suy luận tự động phải tuân thủ nghiêm ngặt nguyên tắc **KHÔNG ĐƯỢC ĐOÁN MÒ**: chỉ lật thẻ khi trạng thái của nhân vật được chứng minh tất yếu bằng logic hình thức từ các manh mối đã mở ($KB_t \models C_i$ hoặc $KB_t \models \neg C_i$).

---

## 1. Cấu trúc thư mục dự án

```
Griductive_FAI/
├── README.md                      # Tài liệu tổng quan & hướng dẫn
└── Source/
    ├── main.py                    # Điểm khởi chạy chương trình (GUI, CLI, Experiment)
    ├── architecture_overview.md   # Đặc tả kiến trúc kỹ thuật chi tiết
    ├── requirements.txt           # Thư viện phụ trợ (pytest)
    │
    ├── puzzles/                   # Các màn chơi JSON (3x3, 4x4, 5x5)
    │   ├── puzzle_3x3_01.json
    │   ├── puzzle_3x3_02.json
    │   ├── puzzle_4x4_01.json
    │   ├── puzzle_4x4_02.json
    │   └── puzzle_5x5_stress.json
    │
    ├── common/                    # Hợp đồng dữ liệu & Interfaces dùng chung
    │   ├── enums.py               # VerdictStatus, ClueType, RegionType, CompareOperator...
    │   ├── models.py              # RegionSpec, Clue, PublicKnowledgeState, CNFKnowledgeBase...
    │   ├── exceptions.py          # GriductiveException, SolverTimeoutError, InvalidClueError...
    │   └── interfaces.py          # ICNFEncoderModule, IDPLLSolverModule, ILogicAgentModule...
    │
    ├── module_cnf/                # [Module 1] Biểu diễn Logic & Mã hóa CNF
    │   ├── var_manager.py         # Ánh xạ nhân vật <-> biến logic (1..N^2, aux > N^2)
    │   ├── region_resolver.py     # Trích xuất danh sách ô từ RegionSpec theo Row-Major
    │   ├── clause_encoders.py     # Chuyển 6 clue cơ bản + 2 clue mở rộng sang CNF
    │   ├── semantic_evaluator.py  # Đánh giá trực tiếp clue đúng/sai trên nghiệm đầy đủ
    │   └── kb_builder.py          # Facade CNFEncoderModule
    │
    ├── module_dpll/               # [Module 2] Bộ giải DPLL SAT
    │   ├── clause_reducer.py      # Rút gọn mệnh đề & phát hiện mâu thuẫn
    │   ├── propagator.py          # Lan truyền đơn vị (Unit Propagation)
    │   ├── heuristics.py          # Chọn biến tất định theo shortest clauses
    │   └── dpll_solver.py         # Facade DPLLSolverModule
    │
    ├── module_agent/              # [Module 3] Phân loại, Kiểm tra nước đi, Hint, Duy nhất
    │   ├── entailment_classifier.py # Phân loại CRIMINAL, INNOCENT, UNKNOWN bằng SAT
    │   ├── move_validator.py      # Kiểm tra nước đi người chơi (ACCEPTED/NOT_PROVABLE/CONTRADICTED)
    │   ├── hint_service.py        # Gợi ý ô suy luận được & lọc tập clue tối thiểu (Deletion MUS)
    │   ├── uniqueness_checker.py  # Kiểm tra nghiệm duy nhất bằng mệnh đề chặn (Blocking Clause)
    │   └── logic_agent.py         # Facade LogicAgentModule
    │
    ├── module_runner/             # [Module 4] Vòng lặp giải tự động & Thực nghiệm
    │   ├── deduction_loop.py      # Vòng lặp suy luận từng bước / tự động
    │   ├── trace_recorder.py      # Ghi vết suy luận DeductionTraceStep & xuất bảng
    │   └── experiment_runner.py   # Chạy bộ đo lường benchmark Mục 4.5
    │
    ├── engine/                    # [Mục 4.1] Quản lý màn chơi & Giữ đáp án ẩn
    │   └── game_engine.py         # Đảm bảo Information Hiding tuyệt đối
    │
    ├── gui/                       # Giao diện đồ họa người dùng (Tkinter)
    │   └── app_window.py          # Bàn cờ, lật thẻ, hint, auto-solve, log thời gian thực
    │
    └── tests/                     # Toàn bộ Unit Tests kiểm thử hệ thống
        ├── test_cnf.py
        ├── test_dpll.py
        ├── test_agent.py
        └── test_runner_and_engine.py
```

---

## 2. Hướng dẫn Cài đặt & Chạy chương trình

### 2.1. Yêu cầu môi trường
* Python 3.9+ (đã kiểm thử thành công trên Python 3.13).
* `pytest` để chạy kiểm thử tự động.

Cài đặt thư viện:
```bash
pip install -r Source/requirements.txt
```

### 2.2. Khởi chạy Giao diện Đồ họa (GUI)
Để mở bàn cờ trực quan với đầy đủ tính năng chơi thủ công, xem gợi ý (Hint), giải tự động (Auto Solve) và kiểm tra nghiệm duy nhất:
```bash
python Source/main.py
```
*(Mặc định chương trình tải màn chơi `puzzle_3x3_01.json`).*

Bạn có thể truyền trực tiếp file câu đố bất kỳ:
```bash
python Source/main.py --puzzle Source/puzzles/puzzle_4x4_01.json
```

### 2.3. Khởi chạy Chế độ Dòng lệnh (CLI Solver)
Giải tự động một câu đố và in bảng vết suy luận (Deduction Trace):
```bash
python Source/main.py --solve --puzzle Source/puzzles/puzzle_3x3_01.json
```

Xuất vết suy luận ra file JSON:
```bash
python Source/main.py --solve --puzzle Source/puzzles/puzzle_3x3_01.json --export-trace trace.json
```

### 2.4. Chạy Thực nghiệm Benchmark (Mục 4.5)
Chạy toàn bộ bộ câu đố $3\times 3, 4\times 4, 5\times 5$ và xuất bảng thống kê:
```bash
python Source/main.py --experiment
```

Xuất kết quả ra file CSV:
```bash
python Source/main.py --experiment --export-csv benchmark_results.csv
```

### 2.5. Chạy Toàn bộ Unit Tests
Chạy kiểm thử độ chính xác của cả 4 module:
```bash
pytest Source/tests
```

---

## 3. Các tính năng nổi bật
1. **Tuân thủ Information Hiding:** `GameEngine` bảo vệ đáp án ẩn và các thẻ chưa mở. Các module backend chỉ nhận `PublicKnowledgeState`.
2. **DPLL Thuần túy:** Tự cài đặt hoàn toàn thuật toán Davis-Putnam-Logemann-Loveland với lan truyền đơn vị, phát hiện mâu thuẫn, chọn biến tất định theo shortest-clause frequency và quay lui đệ quy.
3. **Mã hóa Đầy đủ 8 Loại Clue:**
   - 6 loại cốt lõi: `FACT`, `SAME`, `DIFFERENT`, `EXACTLY`, `AT_LEAST`, `AT_MOST`.
   - 2 loại mở rộng: `PARITY`, `COMPARE_REGION`.
4. **Vùng mở rộng:** `ROW`, `COL`, `NEIGHBORS`, `EXPLICIT`, `COMMON_NEIGHBORS`, `CORNERS`.
5. **Gợi ý Thông minh (Hint & Deletion MUS):** Tìm ô suy luận được mà không nhìn trộm đáp án ẩn, đồng thời trích xuất tập manh mối tối thiểu (Minimal Unsatisfiable Subset) dẫn đến suy luận đó.
6. **Kiểm tra Nghiệm Duy nhất (Uniqueness Checker):** Sử dụng mệnh đề chặn (blocking clause) để chứng minh toàn bộ câu đố chỉ có đúng 1 nghiệm hợp lệ.
