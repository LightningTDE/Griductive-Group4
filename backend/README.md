# Griductive — Backend Starter Template

Thư mục `backend/` chứa **khung khởi đầu Backend Python (FastAPI + Modular Interfaces)** đã được tái cấu trúc (refactor) để các thành viên trong nhóm tự implement các module lõi theo đúng đặc tả dự án, mà vẫn tương thích trực tiếp với Frontend TypeScript hiện có qua REST API.

> **Lưu ý:** Theo yêu cầu bàn giao template cho nhóm, thư mục `backend/` **không bao gồm** bộ giải thuật mẫu hoàn chỉnh và **không kèm thư mục `tests/`**. Lớp hợp đồng dữ liệu (`app/common/`) và tầng REST API / CLI (`app/api.py`, `app/main.py`) đã được dựng sẵn để các bạn tập trung implement phần logic suy luận.

---

## 1. Cấu trúc thư mục `backend/`

```text
backend/
└── app/
    ├── __init__.py
    ├── api.py                           # [ĐÃ CÓ SẴN] FastAPI REST API đầy đủ 9 endpoint giao tiếp Frontend
    ├── main.py                          # [ĐÃ CÓ SẴN] Entrypoint chạy uvicorn & CLI --experiment
    ├── common/                          # [ĐÃ CÓ SẴN] Hợp đồng kiểu dữ liệu & Abstract Base Classes
    │   ├── enums.py                     # VerdictStatus, MoveValidationResult, ClueType, CompareOperator, RegionType, LoopTerminalState
    │   ├── exceptions.py                # GriductiveError, InvalidClueError, SolverTimeoutError
    │   ├── interfaces.py                # IGameEngine, ICNFEncoderModule, IDPLLSolverModule, ILogicAgentModule
    │   └── models.py                    # RegionSpec, Clue, PublicKnowledgeState, CNFKnowledgeBase, DPLLStats, ...
    ├── engine/                          # [CẦN IMPLEMENT] Quản lý trạng thái bàn & Information Hiding
    │   └── game_engine.py               # GameEngine(IGameEngine)
    ├── module_cnf/                      # [CẦN IMPLEMENT] Phân giải vùng & mã hóa CNF
    │   ├── var_manager.py               # VariableManager (biến chính 1..N + biến phụ Tseitin)
    │   ├── region_resolver.py           # RegionResolver (10 RegionType, hỗ trợ lưới 3x3, 3x4, 4x4, 5x5)
    │   ├── clause_encoders.py           # ClauseEncoders (14 ClueType -> List[List[int]])
    │   ├── semantic_evaluator.py        # SemanticEvaluator (kiểm tra ngữ nghĩa độc lập trên phép gán đầy đủ)
    │   └── kb_builder.py                # CNFEncoderModule(ICNFEncoderModule)
    ├── module_dpll/                     # [CẦN IMPLEMENT] Bộ giải DPLL SAT thuần túy
    │   ├── clause_reducer.py            # ClauseReducer.apply_literal
    │   ├── propagator.py                # UnitPropagator.propagate
    │   ├── heuristics.py                # VariableSelector.select_unassigned_var
    │   └── dpll_solver.py               # DPLLSolverModule(IDPLLSolverModule)
    ├── module_agent/                    # [CẦN IMPLEMENT] LogicAgent sử dụng DPLL
    │   ├── entailment_classifier.py     # EntailmentClassifier (2-query refutation: KB ∧ ~x và KB ∧ x)
    │   ├── move_validator.py            # MoveValidator (ACCEPTED / NOT_PROVABLE / CONTRADICTED / INCONSISTENT)
    │   ├── hint_service.py              # HintService (Deletion MUS tìm tập clue tối thiểu)
    │   ├── uniqueness_checker.py        # UniquenessChecker (blocking clause trên biến chính + semantic check)
    │   └── logic_agent.py               # [ĐÃ NỐI SẴN FACADE] LogicAgentModule(ILogicAgentModule)
    └── module_runner/                   # [CẦN IMPLEMENT] Vòng lặp suy luận & thực nghiệm offline
        ├── deduction_loop.py            # DeductionRunner (step_once, run_all)
        ├── trace_recorder.py            # TraceRecorder (bảng trace & export JSON)
        └── experiment_runner.py         # ExperimentRunner (đánh giá thư mục resources/levels/)
```

Khi một hàm skeleton chưa được implement, `app/api.py` sẽ tự động bắt `NotImplementedError` và trả về HTTP `501` kèm tên phương thức còn thiếu (`{"detail": "Chưa implement: ..."}`).

---

## 2. Quy định kiến trúc bắt buộc

1. **Information Hiding nghiêm ngặt:**
   - Frontend gửi toàn bộ bàn chơi (kể cả `solution` và `clue` ẩn của từng ô) lên `POST /api/game/register` để `GameEngine` lưu giữ làm nguồn chân lý (source of truth).
   - Mọi module suy luận (`CNFEncoderModule`, `DPLLSolverModule`, `LogicAgentModule`, `DeductionRunner`) **CHỈ** được đọc `PublicKnowledgeState` từ `engine.get_public_state()`.
   - Với mọi ô chưa lật (`is_revealed == False`), `known_status` và `revealed_clue` bắt buộc phải là `None`.
2. **DPLL SAT thuần túy:**
   - Không dùng thư viện SAT bên ngoài (`python-sat`, `z3`, `pycosat`...).
   - Tự cài đặt Unit Propagation, Branching (heuristic tất định hoặc theo tần suất), Backtracking, hỗ trợ `assumptions` và `deadline` (ném `SolverTimeoutError` nếu quá hạn).
   - Luôn thống kê đủ `DPLLStats(sat_calls, decisions, propagations, backtracks, runtime_sec)`.
3. **Chứng minh hệ quả logic (2-Query Refutation):**
   - Để phân loại một ô chưa lật $X_i$:
     - Nếu $KB$ không thỏa $\Rightarrow$ `INCONSISTENT`.
     - Nếu $KB \land \neg X_i$ là `UNSAT` $\Rightarrow$ ô bắt buộc là `CRIMINAL`.
     - Nếu $KB \land X_i$ là `UNSAT` $\Rightarrow$ ô bắt buộc là `INNOCENT`.
     - Nếu cả hai đều `SAT` $\Rightarrow$ `UNKNOWN` (chưa đủ dữ kiện chứng minh $\rightarrow$ từ chối đoán mò).
4. **Lưới chữ nhật (`3x4`) và lưới vuông (`3x3`, `4x4`, `5x5`):**
   - Hệ tọa độ ô đặt theo cột chữ cái (`A`, `B`, `C`, ...) và hàng đánh số từ `1` (`1`-indexed), ví dụ bàn `3x4` có 3 cột `A..C` và 4 hàng `1..4` (`ordered_cells` dài 12 phần tử theo thứ tự Row-Major: `A1, B1, C1, A2, ..., C4`).
   - `RegionResolver` phải suy `(max_col, max_row)` từ `ordered_cells`, không giả định bàn luôn vuông.

---

## 3. Giao tiếp Frontend ↔ Backend (Chi tiết Input / Xử lý / Output)

Frontend TypeScript (`frontend/src/lib/backendAdapter.ts`) gọi Backend qua biến môi trường `NEXT_PUBLIC_API_BASE_URL` (mặc định `http://127.0.0.1:8000`).

### 3.1. Bảng tổng hợp 9 API Endpoints

| Method | Endpoint | Thời điểm Frontend gọi | Module Backend xử lý chính |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Launcher (`start.ps1`/`start.sh`) kiểm tra server sẵn sàng | `GriductiveApiService` |
| `POST` | `/api/game/register` | Khi mở game, đổi level (`3x3`/`3x4`/`4x4`/`5x5`), hoặc bấm **New Grid** | `GameEngine.load_from_dict`, `CNFEncoderModule.build_knowledge_base`, `get_referenced_cells` |
| `POST` | `/api/game/verdict` | Khi người chơi bấm vào thẻ úp và chọn **Criminal** hoặc **Innocent** | `MoveValidator.validate_player_move`, `GameEngine.apply_forced_verdict` |
| `POST` | `/api/game/hint` | Khi bấm nút **Hint** hoặc bước preview trước mỗi nhịp **Auto Step** / **Auto Solve** | `HintService.get_hint` (Deletion MUS) |
| `POST` | `/api/game/auto-step` | Khi bấm nút **Giải 1 bước / Auto Step** hoặc từng nhịp trong **Auto Solve** | `DeductionRunner.step_once` |
| `POST` | `/api/game/auto-solve` | API giải toàn bộ từ đầu tới cuối trong 1 lần gọi (phục vụ kiểm thử/batch) | `DeductionRunner.run_all` |
| `POST` | `/api/game/restart` | Khi bấm **Restart Puzzle** trong Settings | `GameEngine.restart` |
| `GET` | `/api/game/audit` | Khi bấm nút **Audit Unique / Kiểm toán** trên thanh Telemetry | `GameEngine.export_full_puzzle_for_audit`, `UniquenessChecker.check_uniqueness` |
| `POST` | `/api/game/save` | Khi bấm nút **Save / Lưu màn** | `GameEngine.export_raw_puzzle_dict` (ghi file `<level>_<seed>.json` vào `resources/levels/`) |

---

### 3.2. Chi tiết dữ liệu Frontend gửi lên & kỳ vọng Backend trả về

#### A. `POST /api/game/register` — Đăng ký màn chơi sinh từ Seed

Frontend tự sinh ngẫu nhiên màn chơi theo `seed`, giữ nguyên toàn bộ cơ chế generator trên client, rồi đẩy cấu trúc bàn cờ sang Backend qua payload:

```json
{
  "puzzle_id": "3x3-202611227",
  "level": "3x3",
  "seed": 202611227,
  "title": "Griductive 3x3 #202611227",
  "grid_size": 3,
  "grid_width": 3,
  "grid_height": 3,
  "cells": [
    {
      "cell_id": "A1",
      "name": "Cody",
      "profession": "Cook",
      "is_initial": false,
      "solution": "INNOCENT",
      "clue": {
        "clue_id": "clue_A1",
        "owner_cell": "A1",
        "clue_type": "EXACTLY",
        "region": { "region_type": "PROFESSION", "profession": "Cook" },
        "count_k": 3,
        "target_trait": "INNOCENT",
        "display_text": "Exactly 3 innocents in Cooks"
      }
    }
  ]
}
```

- **Backend cần làm gì:**
  1. `GameEngine.load_from_dict(data)` lưu bàn chơi, giữ `solution` và `clue` ẩn, chỉ mở các ô có `is_initial == true`.
  2. `CNFEncoderModule.build_knowledge_base(state)` mã hóa các fact & clue khởi đầu thành `CNFKnowledgeBase`.
  3. Với mỗi thẻ đang mở (`is_revealed == true`), gọi `CNFEncoderModule.get_referenced_cells(...)` để điền danh sách ô liên quan.
- **Backend trả về (`GameSnapshotDto`):**
  ```json
  {
    "state": {
      "puzzle_id": "3x3-202611227",
      "grid_size": 3,
      "grid_width": 3,
      "grid_height": 3,
      "ordered_cells": ["A1", "B1", "..."],
      "cards": {
        "A1": {
          "cell_id": "A1",
          "name": "Cody",
          "profession": "Cook",
          "is_revealed": false,
          "known_status": null,
          "revealed_clue": null
        }
      }
    },
    "kb_summary": { "num_primary_vars": 9, "num_aux_vars": 0, "num_clauses": 12 },
    "is_solved": false
  }
  ```
- **Frontend sử dụng output thế nào:** Đồng bộ các ô mở ban đầu (`revealed`), cập nhật bộ đếm **Vars P/A** và **Clauses** trong bảng *Python DPLL Solver*.

---

#### B. `POST /api/game/verdict` — Kiểm chứng phán quyết người chơi

- **Frontend gửi:** `{"cell_id": "B2", "verdict": "CRIMINAL"}` (hoặc `"INNOCENT"`).
- **Backend cần làm gì:**
  1. Lấy `state = GameEngine.get_public_state()` (TUYỆT ĐỐI không đọc đáp án ẩn trong `GameEngine`).
  2. Gọi `LogicAgentModule.validate_player_move(state, cell_id, proposed)`.
  3. Chỉ khi `result == "ACCEPTED"`, `api.py` mới gọi `GameEngine.apply_forced_verdict(cell_id, proposed)` để lật thẻ `cell_id` và tiết lộ `revealed_clue` của ô đó.
  4. Build lại snapshot công khai kèm `DPLLStats` của riêng truy vấn kiểm chứng.
- **Backend trả về (`VerdictResponseDto`):**
  ```json
  {
    "result": "ACCEPTED",
    "forced_status": "CRIMINAL",
    "message": "Verdict CRIMINAL for B2 is logically forced.",
    "stats": { "sat_calls": 2, "decisions": 0, "propagations": 18, "backtracks": 0, "runtime_sec": 0.00021 },
    "state": { "...": "..." },
    "kb_summary": { "...": "..." },
    "is_solved": false
  }
  ```
- **Frontend sử dụng output thế nào:**
  - `ACCEPTED`: Lật thẻ có animation + dấu tick xanh, cập nhật `revealed` và kiểm tra thắng game nếu `is_solved == true`.
  - `NOT_PROVABLE`: Rung thẻ, tăng `mistakes`, hiện hộp thoại báo **Chưa đủ dữ kiện chứng minh** (*Not enough evidence / Conclusion not possible*).
  - `CONTRADICTED`: Rung thẻ, tăng `mistakes`, hiện hộp thoại báo **Sai với manh mối hiện tại** (*Ruled out / That's not it*).
  - Cộng dồn `stats` vào bộ đếm `SAT Calls / Dec / Prop / Back / Runtime`.

---

#### C. `POST /api/game/hint` — Gợi ý tối thiểu (và Preview cho Auto Step/Solve)

- **Frontend gửi:** Request body rỗng (`POST`).
- **Backend cần làm gì:**
  1. Lấy `PublicKnowledgeState` hiện tại.
  2. `HintService.get_hint(state)` duyệt các ô chưa lật theo Row-Major để tìm ô đầu tiên suy luận được chắc chắn (`CRIMINAL` hoặc `INNOCENT`).
  3. Dùng **Deletion MUS** (bỏ qua clue `FLAVOR`) để tìm tập nhỏ nhất `supporting_clue_ids` đủ sức ép ô mục tiêu (`KB_subset ∧ ~forced_lit` là `UNSAT`).
  4. Tính `referenced_cells` bằng `CNFEncoderModule.get_referenced_cells`.
- **Backend trả về (`HintResponseDto`):**
  ```json
  {
    "has_hint": true,
    "target_cell": "C2",
    "inferred_status": "INNOCENT",
    "supporting_clue_ids": ["clue_A1", "clue_B1"],
    "referenced_cells": ["A1", "A2", "B2"],
    "stats": { "sat_calls": 7, "decisions": 0, "propagations": 64, "backtracks": 0, "runtime_sec": 0.0008 }
  }
  ```
- **Frontend sử dụng output thế nào:**
  - Quan trọng: Frontend tách mã ô từ `supporting_clue_ids` bằng `cid.replace(/^clue_/, "")` nên mọi `clue_id` phải giữ nguyên chuẩn `"clue_<CELL>"` (ví dụ `"clue_A1"`).
  - Phase 1 (nút **Hint** lần 1, hoặc nhịp 1 của **Auto Step/Solve**): Highlight các thẻ trong `supporting_clue_ids` bằng viền vàng (amber) và làm mờ các thẻ khác.
  - Phase 2 (nút **Hint** lần 2, hoặc nhịp 2 của **Auto Step/Solve**): Bật thêm viền tím nét đứt quanh `target_cell`.

---

#### D. `POST /api/game/auto-step` và `POST /api/game/auto-solve` — Suy luận tự động

- **Frontend gửi:** Request body rỗng (`POST`).
- **Hành vi trên Frontend:**
  - Nút **Auto Step** và **Auto Solve** gọi theo chu trình từng bước: `POST /api/game/hint` (hiển thị highlight 2 nhịp giống Hint) $\rightarrow$ `POST /api/game/auto-step` (chạy `DeductionRunner.step_once()` ở backend rồi lật thẻ kèm dấu tick xanh trên UI).
  - Backend vẫn cung cấp thêm `POST /api/game/auto-solve` gọi `DeductionRunner.run_all(timeout_sec=30.0)` để giải trọn vẹn trong một API call khi cần.
- **Backend trả về (`AutoStepResponseDto`):**
  ```json
  {
    "step": {
      "step_number": 1,
      "active_clue_ids": ["clue_C1"],
      "target_cell": "C2",
      "sat_queries": ["CHECK_KB", "KB & ~C(C2)", "KB & C(C2)"],
      "verdict": "INNOCENT",
      "newly_revealed_clue_id": "clue_C2",
      "step_stats": { "sat_calls": 5, "decisions": 0, "propagations": 42, "backtracks": 0, "runtime_sec": 0.0005 }
    },
    "terminal_state": null,
    "state": { "...": "..." },
    "kb_summary": { "...": "..." },
    "is_solved": false
  }
  ```
- Khi kết thúc bàn, `terminal_state` là `"SOLVED"` (hoặc `"STUCK_AMBIGUOUS"` / `"INCONSISTENT_KB"` / `"TIMEOUT"`).
- Frontend đẩy `step` vào danh sách **Vết suy luận (Trace)** bên trái, lật thẻ `step.target_cell` với animation dấu tick xanh, và bật `WinModal` khi `is_solved == true`.

---

#### E. `GET /api/game/audit` — Kiểm toán nghiệm duy nhất

- **Backend cần làm gì:**
  1. `GameEngine.export_full_puzzle_for_audit()` xuất toàn bộ `all_clues` + `initial_facts` + `professions`.
  2. `UniquenessChecker.check_uniqueness(audit_data)` kiểm tra:
     - Tồn tại nghiệm 1 (`has_solution = True`).
     - Thêm **1 blocking clause chỉ gồm các biến chính `1..num_primary_vars`** (không chặn biến phụ Tseitin để tránh nghiệm giả do khác giá trị biến phụ!) rồi giải lần 2 để chắc chắn `is_unique = (not res2.is_sat)`.
     - Chạy `SemanticEvaluator` độc lập kiểm chứng 100% clue và initial fact đều đúng trên nghiệm tìm được (`semantic_verified = True`).
- **Backend trả về (`AuditResponseDto`):**
  ```json
  {
    "puzzle_id": "3x3-202611227",
    "is_unique": true,
    "has_solution": true,
    "semantic_verified": true,
    "stats": { "...": "..." }
  }
  ```

---

#### F. `POST /api/game/restart` và `POST /api/game/save`

- `/api/game/restart`: Gọi `GameEngine.restart()`, tạo lại `DeductionRunner`, trả `GameSnapshotDto` như lúc mới register.
- `/api/game/save`: Đọc dữ liệu thô từ `GameEngine.export_raw_puzzle_dict()`, lưu file `<level>_<seed>.json` (ví dụ `3x3_202611227.json`) vào `resources/levels/`, và trả:
  ```json
  {
    "saved": true,
    "filename": "3x3_202611227.json",
    "path": "resources/levels/3x3_202611227.json",
    "puzzle_id": "3x3-202611227"
  }
  ```

---

## 4. Đặc tả schema 10 `RegionType` và 14 `ClueType` Frontend gửi lên

### 4.1. 10 loại vùng (`RegionSpec`)

| `region_type` | Trường JSON đi kèm | Ý nghĩa phân giải thành danh sách `cell_id` (Row-Major) |
| :--- | :--- | :--- |
| `ROW` | `row_index` (`1..H`) | Tất cả ô nằm trên hàng `row_index` |
| `COL` | `col_letter` (`"A".."Z"`) | Tất cả ô nằm trên cột `col_letter` |
| `NEIGHBORS` | `center_cell` | Tối đa 8 ô kề quanh `center_cell` (ngang, dọc, chéo; không gồm chính `center_cell`) |
| `COMMON_NEIGHBORS` | `center_cell`, `second_cell` | Giao các hàng xóm 8 hướng của 2 ô |
| `BETWEEN` | `center_cell`, `second_cell` | Các ô nằm chính giữa 2 ô cùng hàng hoặc cùng cột (không gồm 2 đầu mút) |
| `CORNERS` | *(không cần)* | Tối đa 4 ô góc: `A1`, `<LastCol>1`, `A<H>`, `<LastCol><H>` |
| `EDGES` | *(không cần)* | Toàn bộ các ô nằm trên đường viền ngoài cùng của lưới |
| `DIRECTION` | `center_cell`, `direction` (`above`/`below`/`left`/`right`) | Tia các ô thẳng hàng/cột theo hướng `direction` xuất phát từ `center_cell` |
| `PROFESSION` | `profession` | Tất cả ô có nghề nghiệp trùng với `profession` (dựa vào `professions` map của bàn) |
| `EXPLICIT` | `explicit_cells` (`List[str]`) | Danh sách ô chỉ định trực tiếp (ví dụ Frontend gom sẵn các ô bên hướng nghề cho clue `all_dir_to_profession_has_trait`) |

### 4.2. 14 loại manh mối (`ClueType`)

Lưu ý quan trọng: Mọi clue đều mang trường `target_trait` (`"CRIMINAL"` hoặc `"INNOCENT"`, mặc định `"CRIMINAL"`). Phải chuyển sang literal tương ứng trước khi đưa vào `ClauseEncoders` (`+var` nếu `CRIMINAL`, `-var` nếu `INNOCENT`).

| `clue_type` | Trường JSON sử dụng | Ngữ nghĩa ràng buộc cần mã hóa & đánh giá |
| :--- | :--- | :--- |
| `FLAVOR` | `display_text` | Câu thoại trang trí (vô thưởng vô phạt), tạo `0` mệnh đề (`[]`) và luôn trả `True` khi evaluate |
| `FACT` | `target_cells` (`[c]`), `fact_status` | Ô `c` chắc chắn mang trạng thái `fact_status` (`[[lit]]`) |
| `SAME` | `target_cells` (`[c1, c2]`) | Hai ô `c1`, `c2` cùng phe (`v1 <-> v2`) |
| `DIFFERENT` | `target_cells` (`[c1, c2]`) | Hai ô `c1`, `c2` khác phe (`v1 XOR v2`) |
| `EXACTLY` | `region`, `count_k`, `target_trait` | Trong `region`, có đúng `count_k` ô mang `target_trait` |
| `AT_LEAST` | `region`, `count_k`, `target_trait` | Trong `region`, có ít nhất `count_k` ô mang `target_trait` |
| `AT_MOST` | `region`, `count_k`, `target_trait` | Trong `region`, có tối đa `count_k` ô mang `target_trait` |
| `PARITY` | `region`, `parity_val` (`0` chẵn / `1` lẻ), `target_trait` | Số lượng ô mang `target_trait` trong `region` chia 2 dư `parity_val` |
| `COMPARE_REGION` | `region`, `secondary_region`, `compare_op`, `target_trait` | Số ô mang `target_trait` ở `region` thỏa phép so sánh (`==`, `!=`, `>`, `>=`, `<`, `<=`) so với `secondary_region` |
| `BOTH_NEIGHBORS` | `region`, `target_trait` | Trong `region` có đúng 2 ô mang `target_trait` và 2 ô này kề nhau 8 hướng |
| `CONNECTED` | `region`, `target_trait` | Toàn bộ các ô mang `target_trait` trong `region` liên thông trực giao (4 hướng lên/xuống/trái/phải) |
| `IS_ONE_OF` | `target_cells` (`[c]`), `region`, `count_k`, `target_trait` | Ô `c` thuộc `region`, ô `c` mang `target_trait`, và tổng số ô mang `target_trait` trong `region` đúng bằng `count_k` |
| `SHARE_COUNT` | `region`, `secondary_region`, `count_k`, `target_trait` | Phần giao giữa `region` và `secondary_region` chứa đúng `count_k` ô mang `target_trait` |
| `EXACTLY_ONE_GROUP` | `subset_groups` (`List[List[str]]`), `count_k`, `target_trait` | Trong danh sách các nhóm `subset_groups`, có **duy nhất 1 nhóm** chứa đúng `count_k` ô mang `target_trait` (dùng biến phụ Tseitin qua `VariableManager.allocate_aux_var()`) |

*(Lưu ý: Clue trên Frontend `all_dir_to_profession_has_trait` được `backendAdapter.ts` chuyển thành `EXACTLY` với `region: { region_type: "EXPLICIT", explicit_cells: targets }` và `count_k = len(targets)`.)*

---

## 5. Thứ tự implement & cách chạy thử

### Thứ tự gợi ý cho từng thành viên

1. **Tầng Engine & DPLL thuần (`engine/game_engine.py`, `module_dpll/*`)**:
   - Cài đặt `GameEngine` nạp payload từ Frontend và file JSON, bảo toàn Information Hiding.
   - Cài đặt `ClauseReducer`, `UnitPropagator`, `VariableSelector`, `DPLLSolverModule`.
2. **Tầng Mã hóa & Ngữ nghĩa (`module_cnf/*`)**:
   - Cài đặt `VariableManager` và `RegionResolver` (kiểm kỹ lưới `3x4`, `BETWEEN`, `DIRECTION`, `PROFESSION`).
   - Cài đặt `ClauseEncoders`, `SemanticEvaluator` và `CNFEncoderModule`.
   - Trong `module_cnf`, đặt các hàm hỗ trợ private trong lớp sử dụng chúng. Thêm `self` vào các phương thức gọi hàm private và gọi bằng `self._tên_hàm(...)`. Ví dụ, `CNFEncoderModule` trong `kb_builder.py` gọi `self._build(...)` và `self._encode_clue(...)`.
   - Đối chiếu `DPLLSolverModule.solve(...)` với `SemanticEvaluator().evaluate(...)` trên mọi phép gán của bàn `3x3`.
3. **Tầng LogicAgent & Runner (`module_agent/*`, `module_runner/*`)**:
   - Cài đặt `EntailmentClassifier`, `MoveValidator`, `HintService` (Deletion MUS), `UniquenessChecker`.
   - Cài đặt `DeductionRunner`, `TraceRecorder`, `ExperimentRunner`.

### Chạy thử Frontend & tích hợp Backend

1. **Khởi chạy chỉ Frontend (khi chưa implement xong Backend Python)**:
   ```powershell
   .\start.bat
   ```
   (Hoặc `.\start.ps1` trên PowerShell / `./start.sh` trên Linux/macOS.)
   Script này **chỉ khởi chạy Next.js (`frontend/`)** và tự cài dependency vào `frontend/node_modules` nếu chưa có (không tự khởi chạy Python/uv).
2. **Khi bắt đầu kết nối Backend Python tự implement:**
   - Cài dependency cho Backend với `uv`:
     ```powershell
     uv sync --directory backend
     ```
   - Chạy Backend FastAPI riêng trên cổng `8000`:
     ```powershell
     uv run --directory backend python app/main.py --host 127.0.0.1 --port 8000
     ```
   - Hoặc đồng bộ code đã hoàn thiện từ `backend/app/` vào `refactor/backend/app/` rồi chạy launcher đầy đủ `.\start.bat` ở thư mục gốc `refactor/` để bật cả Python lẫn TypeScript.
3. **Đánh giá hàng loạt các màn chơi đã lưu trong `resources/levels/`:**
   ```powershell
   uv run python backend/app/main.py --experiment
   ```
