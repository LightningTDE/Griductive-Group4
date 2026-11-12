# TÀI LIỆU THIẾT KẾ KIẾN TRÚC & QUY ƯỚC BACKEND (GRIDUCTIVE SOLVER)

## 1. Cấu trúc Thư mục Dự án

```
Griductive_Group4/
├── README.md                      # Hướng dẫn chung
├── architecture_overview.md       # Tổng quan thiết kế backend (File này)
└── Source/
    ├── main.py                    # Điểm khởi chạy (Ráp nối GUI, Engine, 4 Module Backend)
    ├── requirements.txt           # Thư viện cài đặt
    ├── puzzles/                   # Chứa các file JSON màn chơi (3x3, 4x4, 5x5)
    │   ├── puzzle_3x3_01.json
    │   ├── puzzle_3x3_02.json
    │   ├── puzzle_4x4_01.json
    │   ├── puzzle_4x4_02.json
    │   └── puzzle_5x5_stress.json
    │
    ├── common/                    # Định nghĩa kiểu dữ liệu & Interfaces
    │   ├── __init__.py
    │   ├── exceptions.py          # Ngoại lệ
    │   ├── enums.py               # Toàn bộ Enum cố định
    │   ├── models.py              # Toàn bộ Dataclass giao tiếp giữa các module
    │   └── interfaces.py          # Abstract Base Classes
    │
    ├── module_cnf/                # [MODULE 1 - Mục 4.2] Biểu diễn Logic & Mã hóa CNF
    │   ├── __init__.py
    │   ├── var_manager.py         # Ánh xạ ô <-> biến chính (1..N^2) và cấp phát biến phụ (>N^2)
    │   ├── region_resolver.py     # Kiểm tra hợp lệ và lấy danh sách ô từ RegionSpec
    │   ├── clause_encoders.py     # Chuyển đổi 6 clue cơ bản + 2 clue mở rộng sang CNF
    │   ├── semantic_evaluator.py  # Đánh giá trực tiếp clue trên phép gán đầy đủ (không qua CNF)
    │   └── kb_builder.py          # Lớp Facade CNFEncoderModule thực thi ICNFEncoderModule
    │
    ├── module_dpll/               # [MODULE 2 - Mục 4.3] Bộ giải DPLL SAT
    │   ├── __init__.py
    │   ├── clause_reducer.py      # Rút gọn mệnh đề khi gán giá trị cho 1 literal
    │   ├── propagator.py          # Lan truyền đơn vị (Unit Propagation) & phát hiện mâu thuẫn
    │   ├── heuristics.py          # Chọn biến tất định (Deterministic Variable Selection)
    │   └── dpll_solver.py         # Lớp Facade DPLLSolverModule thực thi IDPLLSolverModule
    │
    ├── module_agent/              # [MODULE 3 - Mục 4.4] Phân loại, Kiểm tra nước đi, Hint, Duy nhất
    │   ├── __init__.py
    │   ├── entailment_classifier.py # Phân loại trạng thái bằng truy vấn SAT (KB ^ ~Ci và KB ^ Ci)
    │   ├── move_validator.py      # Kiểm tra nước đi người chơi (ACCEPTED/NOT_PROVABLE/CONTRADICTED)
    │   ├── hint_service.py        # Tìm ô suy luận được & lọc tập clue tối thiểu (Deletion MUS)
    │   ├── uniqueness_checker.py  # Kiểm tra nghiệm duy nhất bằng mệnh đề chặn (Offline Audit)
    │   └── logic_agent.py         # Lớp Facade LogicAgentModule thực thi ILogicAgentModule
    │
    ├── module_runner/             # [MODULE 4 - Mục 4.4 & 4.5] Vòng lặp giải tự động & Thực nghiệm
    │   ├── __init__.py
    │   ├── deduction_loop.py      # Chạy vòng lặp suy luận từng bước (DeductionRunner)
    │   ├── trace_recorder.py      # Xuất bản ghi suy luận (Deduction Trace)
    │   └── experiment_runner.py   # Chạy thực nghiệm hàng loạt xuất ExperimentRow (Mục 4.5)
    │
    ├── engine/                    # [MỤC 4.1] Quản lý màn chơi & Giữ đáp án ẩn
    │   ├── __init__.py
    │   └── game_engine.py         # Lớp GameEngine thực thi IGameEngine
    │
    └── gui/                       # [MỤC 4.1] Giao diện đồ họa người dùng
        ├── __init__.py
        └── app_window.py
```

---

## 2. Quy ước Chung & Hợp đồng Dữ liệu (`Source/common/`)

### 2.1. Các Quy tắc Kỹ thuật Bắt buộc

1. **Biểu diễn Biến và CNF:**
   * Biến chính $C_i$ của $N^2$ nhân vật được đánh số nguyên dương từ $1$ đến $N^2$ theo thứ tự duyệt ô chuẩn. Biến phụ trợ (nếu có) đánh số từ $N^2 + 1$ trở đi.
   * Literal dương `+v` biểu diễn $C_v = \text{True}$ (`CRIMINAL`). Literal âm `-v` biểu diễn $\neg C_v$, tức $C_v = \text{False}$ (`INNOCENT`).
   * Công thức CNF có kiểu `List[List[int]]`. Quy ước: `clauses = []` là hằng Đúng ($\top$ - SAT); `clauses = [[]]` (chứa mệnh đề rỗng `[]`) là hằng Sai ($\bot$ - UNSAT).

2. **Hệ tọa độ và Thứ tự duyệt Row-Major:**
   * Hàng (`row_index`) đánh số từ $1$ đến $N$ (1-indexed). Cột (`col_letter`) đánh chữ in hoa từ "A" ("A", "B", "C", ...).
   * Thứ tự duyệt ô chuẩn (`ordered_cells`) trên toàn hệ thống là **Row-Major**: duyệt hết Hàng 1 từ trái sang phải rồi đến Hàng 2 (ví dụ $3 \times 3$: `["A1", "B1", "C1", "A2", "B2", "C2", "A3", "B3", "C3"]`).
   * Khi có nhiều ô cùng suy luận được, bắt buộc chọn ô xuất hiện sớm nhất theo thứ tự Row-Major.

3. **Quy tắc Cô lập Thông tin (Information Hiding):**
   * Trong luồng chơi (`validate_player_move`, `get_hint`, `classify_character`, `classify_all_unresolved`, `DeductionRunner`), Backend chỉ nhận `PublicKnowledgeState` (chỉ chứa trạng thái và manh mối của các thẻ đã lật).
   * **Ngoại lệ Kiểm toán (`check_uniqueness`):** Hàm kiểm tra tính duy nhất của bộ manh mối nhận `FullPuzzleAuditData` (chứa toàn bộ clue của bàn cờ). Hàm này chỉ được gọi offline bởi `ExperimentRunner` hoặc công cụ kiểm tra đề bài, tuyệt đối không gọi trong luồng chơi hoặc Hint.

4. **Quy ước sử dụng `__init__`:**
   * **Lớp giữ trạng thái hoặc Facade/Service (Có `def __init__`):** `VariableManager`, `CNFEncoderModule`, `DPLLSolverModule`, `EntailmentClassifier`, `MoveValidator`, `HintService`, `UniquenessChecker`, `LogicAgentModule`, `DeductionRunner`, `ExperimentRunner`, `GameEngine`.
   * **Lớp tiện ích tĩnh (Dùng `@staticmethod`, KHÔNG có `__init__`):** `RegionResolver`, `ClauseEncoders`, `SemanticEvaluator`, `ClauseReducer`, `UnitPropagator`, `VariableSelector`, `TraceRecorder`.

5. **Quy tắc Đếm Thống kê DPLLStats (Thống nhất cho Mục 4.3 & 4.5):**
   * `sat_calls`: Tăng $+1$ mỗi lần gọi `DPLLSolverModule.solve(...)`.
   * `propagations`: Tăng $+1$ mỗi khi `UnitPropagator` gán giá trị cho 1 biến chưa gán từ mệnh đề đơn vị `[L]` (bao gồm cả mệnh đề đơn vị sinh ra từ assumptions).
   * `decisions`: Tăng $+1$ tại mỗi nút phân nhánh đệ quy khi `VariableSelector` chọn 1 biến chưa gán để thử nhánh đầu tiên (`True`).
   * `backtracks`: Tăng $+1$ khi nhánh thử đầu tiên (`True`) trả về UNSAT và thuật toán phải quay lui sang thử nhánh `False`.

---

### 2.2. Quy ước Trường Dữ liệu của Clue & Xử lý Biên

| ClueType | Trường bắt buộc trên Clue | Các trường khác | Quy tắc tham chiếu vùng & ô |
| :--- | :--- | :--- | :--- |
| **FACT** | `target_cells` (1 ô), `fact_status` (`CRIMINAL`/`INNOCENT`) | `region=None`, `count_k=None` | Áp dụng trực tiếp lên `target_cells[0]`. |
| **SAME** | `target_cells` (2 ô, vd `["A1", "C3"]`) | `region=None`, `count_k=None` | Hai ô trong `target_cells` cùng trạng thái ($C_i \leftrightarrow C_j$). |
| **DIFFERENT** | `target_cells` (2 ô, vd `["A1", "C3"]`) | `region=None`, `count_k=None` | Hai ô trong `target_cells` khác trạng thái ($C_i \oplus C_j$). |
| **EXACTLY** | `region: RegionSpec`, `count_k: int` ($0 \le k \le \|R\|$) | `target_cells=[]` | Đếm số `CRIMINAL` trong vùng $R$. Nếu $R$ là `ROW`, `COL`, `EXPLICIT`, `CORNERS` chứa `owner_cell` thì `owner_cell` vẫn nằm trong vùng đếm. Chỉ khi $R$ là `NEIGHBORS` của `owner_cell` thì `owner_cell` mới bị loại trừ. |
| **AT_LEAST** | `region: RegionSpec`, `count_k: int` ($0 \le k \le \|R\|$) | `target_cells=[]` | Số `CRIMINAL` trong vùng $R \ge k$. |
| **AT_MOST** | `region: RegionSpec`, `count_k: int` ($0 \le k \le \|R\|$) | `target_cells=[]` | Số `CRIMINAL` trong vùng $R \le k$. |
| **PARITY** | `region: RegionSpec`, `parity_val: int` (0=Chẵn, 1=Lẻ) | `target_cells=[]`, `count_k=None` | Số `CRIMINAL` trong vùng $R$ chia $2$ dư `parity_val`. |
| **COMPARE_REGION** | `region` ($R_1$), `secondary_region` ($R_2$), `compare_op` | `target_cells=[]`, `count_k=None` | So sánh số `CRIMINAL` giữa $R_1$ và $R_2$ theo `compare_op` (`==`, `!=`, `>`, `>=`, `<`, `<=`). |

**Quy tắc xử lý trường hợp biên trong ClauseEncoders (với danh sách lits độ dài $m = |\text{lits}|$):**
* Khi validate Clue ở `kb_builder.py`: nếu $k < 0$ hoặc $k > |R|$ thì ném `InvalidClueError`.
* Trong hàm `encode_at_most(lits, k)` ($\sum \text{lits} \le k$):
  * $k < 0 \rightarrow$ trả về `[[]]` (UNSAT).
  * $k \ge m \rightarrow$ trả về `[]` (Tautology).
  * $k == 0$ (với $m > 0$) $\rightarrow$ trả về `[[-x] for x in lits]`.
  * $0 < k < m \rightarrow$ sinh $\binom{m}{k+1}$ mệnh đề `[-x for x in comb]` với $\text{comb} \in \text{combinations(lits, } k+1\text{)}$.
* Trong hàm `encode_at_least(lits, k)` ($\sum \text{lits} \ge k$):
  * $k \le 0 \rightarrow$ trả về `[]` (Tautology).
  * $k > m \rightarrow$ trả về `[[]]` (UNSAT).
  * $k == m$ (với $m > 0$) $\rightarrow$ trả về `[[x] for x in lits]`.
  * $0 < k < m \rightarrow$ sinh $\binom{m}{m-k+1}$ mệnh đề `[x for x in comb]` với $\text{comb} \in \text{combinations(lits, } m-k+1\text{)}$.

*(Lưu ý: Toàn bộ mã nguồn hợp đồng dữ liệu của `common/` được cài đặt đầy đủ trực tiếp tại `Source/common/` theo đúng giao ước).*

---

## 3. Đặc tả Chức năng Từng Module và Từng Hàm

### 3.1. Module 1: `Source/module_cnf/` (Mục 4.2 - Biểu diễn Logic & Mã hóa CNF)

1. **`var_manager.py` — Lớp `VariableManager`:**
   * `def __init__(self, ordered_cells: List[str]) -> None`: Ánh xạ tất định `ordered_cells[i]` $\leftrightarrow$ biến nguyên `i + 1`. Khởi tạo bộ đếm biến phụ `_next_aux = len(ordered_cells) + 1`.
   * `def get_var(self, cell_id: str) -> int`: Trả về biến nguyên dương của `cell_id` (nếu không tồn tại ném `InvalidClueError`).
   * `def get_literal(self, cell_id: str, is_criminal: bool) -> int`: Trả về `+v` nếu `is_criminal=True`, `-v` nếu `False`.
   * `def allocate_aux_var(self) -> int`: Cấp phát và trả về 1 biến phụ trợ mới, tăng `_next_aux` thêm 1.

2. **`region_resolver.py` — Lớp `RegionResolver` (Stateless `@staticmethod`):**
   * `@staticmethod def resolve(region: RegionSpec, grid_size: int, ordered_cells: List[str]) -> List[str]`:
     * Kiểm tra tọa độ hợp lệ (`1 <= row_index <= grid_size`, `col_letter` hợp lệ, các mã ô nằm trong `ordered_cells`; nếu sai ném `InvalidClueError`).
     * Trả về danh sách mã ô theo đúng thứ tự Row-Major cho 6 loại vùng: `ROW`, `COL`, `NEIGHBORS` (tối đa 8 ô xung quanh `center_cell`, không tính `center_cell`), `EXPLICIT`, `COMMON_NEIGHBORS` (giao của 2 tập láng giềng của `center_cell` và `second_cell`), `CORNERS` (4 ô góc bàn cờ).

3. **`clause_encoders.py` — Lớp `ClauseEncoders` (Stateless `@staticmethod`):**
   * `@staticmethod def encode_fact(var: int, is_criminal: bool) -> List[List[int]]`: Trả về `[[var]]` hoặc `[[-var]]`.
   * `@staticmethod def encode_same(var1: int, var2: int) -> List[List[int]]`: Trả về `[[-var1, var2], [var1, -var2]]`.
   * `@staticmethod def encode_different(var1: int, var2: int) -> List[List[int]]`: Trả về `[[-var1, -var2], [var1, var2]]`.
   * `@staticmethod def encode_at_most(lits: List[int], k: int) -> List[List[int]]`: Áp dụng đúng quy tắc biên ở Mục 2.2.
   * `@staticmethod def encode_at_least(lits: List[int], k: int) -> List[List[int]]`: Áp dụng đúng quy tắc biên ở Mục 2.2.
   * `@staticmethod def encode_exactly(lits: List[int], k: int) -> List[List[int]]`: Nối kết quả của `encode_at_least(lits, k)` và `encode_at_most(lits, k)`.
   * `@staticmethod def encode_parity(region_vars: List[int], parity_val: int) -> List[List[int]]`: Với mọi $c \in \{0, \dots, |R|\}$ mà $(c \pmod 2) \neq \text{parity\_val}$, sinh mệnh đề chặn cho từng tổ hợp con kích thước $c$ của `region_vars` (literal âm cho phần tử thuộc tổ hợp, literal dương cho phần tử ngoài tổ hợp).
   * `@staticmethod def encode_compare_region(vars_r1: List[int], vars_r2: List[int], compare_op: CompareOperator) -> List[List[int]]`:
     * Loại bỏ phần giao `common = set(vars_r1) & set(vars_r2)` khỏi hai danh sách để được `r1_only` và `r2_only`.
     * Tạo `combined_lits = [+v for v in r1_only] + [-u for u in r2_only]` và đặt `offset = len(r2_only)`.
     * Quy về các hàm đếm trên `combined_lits`:
       * `EQ` $\rightarrow$ `encode_exactly(combined_lits, offset)`
       * `GT` $\rightarrow$ `encode_at_least(combined_lits, offset + 1)`
       * `GE` $\rightarrow$ `encode_at_least(combined_lits, offset)`
       * `LT` $\rightarrow$ `encode_at_most(combined_lits, offset - 1)`
       * `LE` $\rightarrow$ `encode_at_most(combined_lits, offset)`
       * `NE` $\rightarrow$ chặn mọi tổ hợp kích thước `offset` của `combined_lits`.

4. **`semantic_evaluator.py` — Lớp `SemanticEvaluator` (Stateless `@staticmethod`):**
   * `@staticmethod def evaluate(clue: Clue, complete_assignment: Dict[str, VerdictStatus], grid_size: int, ordered_cells: List[str]) -> bool`: Kiểm tra trực tiếp giá trị đúng/sai của clue trên `complete_assignment` bằng phép đếm số lượng `VerdictStatus.CRIMINAL` (không gọi `ClauseEncoders`).

5. **`kb_builder.py` — Lớp `CNFEncoderModule(ICNFEncoderModule)`:**
   * `def __init__(self) -> None`
   * `def build_knowledge_base(self, state: PublicKnowledgeState) -> CNFKnowledgeBase`:
     * Mã hóa `state.get_proved_verdicts()` thành danh sách mệnh đề đơn vị `unit_clauses`.
     * Mã hóa từng clue trong `state.get_revealed_clues()`, lưu vào `clue_clause_map[clue.clue_id]`.
     * Trả về `CNFKnowledgeBase` chứa tổng hợp `clauses = unit_clauses + clue_clauses`.
   * `def encode_full_puzzle_clues(self, grid_size: int, ordered_cells: List[str], all_clues: List[Clue], initial_facts: Dict[str, VerdictStatus]) -> CNFKnowledgeBase`: Mã hóa toàn bộ `all_clues` cùng `initial_facts` để phục vụ `check_uniqueness`.
   * `def get_referenced_cells(self, clue: Clue, grid_size: int, ordered_cells: List[str]) -> List[str]`: Trả về danh sách các ô liên quan tới clue (gồm `target_cells`, các ô trong `region` và `secondary_region`) để GUI tô sáng (highlight).
   * `def evaluate_clue_semantically(self, clue: Clue, complete_assignment: Dict[str, VerdictStatus], grid_size: int, ordered_cells: List[str]) -> bool`: Gọi `SemanticEvaluator.evaluate(...)`.

---

### 3.2. Module 2: `Source/module_dpll/` (Mục 4.3 - Bộ giải DPLL SAT)

1. **`clause_reducer.py` — Lớp `ClauseReducer` (Stateless `@staticmethod`):**
   * `@staticmethod def apply_literal(clauses: List[List[int]], lit: int) -> Optional[List[List[int]]]`: Xóa các mệnh đề chứa `lit`, loại bỏ `-lit` khỏi các mệnh đề còn lại. Nếu xuất hiện mệnh đề rỗng `[]` thì trả về `None` (Conflict).

2. **`propagator.py` — Lớp `UnitPropagator` (Stateless `@staticmethod`):**
   * `@staticmethod def propagate(clauses: List[List[int]], assignment: Dict[int, bool], stats: DPLLStats) -> Tuple[Optional[List[List[int]]], Dict[int, bool]]`:
     * Lặp tìm mệnh đề có độ dài bằng 1 (`[unit_lit]`). Nếu biến `abs(unit_lit)` chưa có trong `assignment`, gán giá trị tương ứng và tăng `stats.propagations += 1`.
     * Gọi `ClauseReducer.apply_literal`. Nếu trả về `None`, dừng ngay và trả về `(None, assignment)`.

3. **`heuristics.py` — Lớp `VariableSelector` (Stateless `@staticmethod`):**
   * `@staticmethod def select_unassigned_var(clauses: List[List[int]], assignment: Dict[int, bool], num_vars: int) -> Optional[int]`: Chọn biến chưa có trong `assignment` theo thứ tự chỉ số nhỏ nhất từ 1 đến `num_vars` (đảm bảo tính tất định).

4. **`dpll_solver.py` — Lớp `DPLLSolverModule(IDPLLSolverModule)`:**
   * `def __init__(self) -> None`
   * `def solve(self, clauses: List[List[int]], num_vars: int, assumptions: Optional[List[int]] = None, deadline: Optional[float] = None) -> DPLLResult`:
     * Khởi tạo `stats = DPLLStats(sat_calls=1)`, nối các literal trong `assumptions` thành các mệnh đề đơn vị `[[lit]]` vào bản sao của `clauses`.
     * Gọi hàm đệ quy `_dpll_search(working_clauses, assignment, num_vars, stats, deadline)`:
       * Đầu mỗi bước đệ quy: nếu `deadline is not None and time.perf_counter() > deadline`, ném `SolverTimeoutError`.
       * Chạy `UnitPropagator.propagate`. Nếu conflict (`None`), trả về UNSAT. Nếu `working_clauses` rỗng, điền mặc định `False` cho các biến chưa gán trong `1..num_vars` và trả về SAT kèm `model`.
       * Chọn biến `var = VariableSelector.select_unassigned_var(...)`, tăng `stats.decisions += 1`, thử nhánh `var = True` (`+var`). Nếu UNSAT, tăng `stats.backtracks += 1` và thử nhánh `var = False` (`-var`).

---

### 3.3. Module 3: `Source/module_agent/` (Mục 4.4 - Tác tử Suy luận Logic)

1. **`entailment_classifier.py` — Lớp `EntailmentClassifier`:**
   * `def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None`
   * `def classify_character(self, state: PublicKnowledgeState, cell_id: str, precomputed_kb: Optional[CNFKnowledgeBase] = None, check_kb_consistency: bool = True, deadline: Optional[float] = None) -> CharacterClassification`:
     * Sử dụng `precomputed_kb` (hoặc gọi `encoder.build_knowledge_base(state)` nếu `None`).
     * Nếu `check_kb_consistency=True`: gọi `solver.solve(kb.clauses, kb.total_vars, deadline=deadline)`. Nếu `!is_sat`, trả về `VerdictStatus.INCONSISTENT`.
     * Lấy biến $v_i = \text{kb.char\_to\_var}[cell\_id]$:
       * **Truy vấn 1:** gọi `solver.solve(kb.clauses, kb.total_vars, assumptions=[-v_i], deadline=deadline)`. Nếu `!is_sat` (UNSAT) $\rightarrow$ trả về `VerdictStatus.CRIMINAL`.
       * **Truy vấn 2:** gọi `solver.solve(kb.clauses, kb.total_vars, assumptions=[+v_i], deadline=deadline)`. Nếu `!is_sat` (UNSAT) $\rightarrow$ trả về `VerdictStatus.INNOCENT`.
       * Nếu cả 2 đều SAT $\rightarrow$ trả về `VerdictStatus.UNKNOWN`.
     * Cộng dồn mọi thống kê vào `CharacterClassification.stats`.
   * `def classify_all_unresolved(self, state: PublicKnowledgeState, deadline: Optional[float] = None) -> Dict[str, CharacterClassification]`:
     * Xây dựng `kb` 1 lần. Kiểm tra tính nhất quán ở ô đầu tiên (`check_kb_consistency=True`) và truyền `check_kb_consistency=False` cho các ô tiếp theo theo thứ tự Row-Major.

2. **`move_validator.py` — Lớp `MoveValidator`:**
   * `def __init__(self, classifier: EntailmentClassifier) -> None`
   * `def validate_player_move(self, state: PublicKnowledgeState, cell_id: str, proposed_verdict: VerdictStatus) -> ValidationResponse`:
     * Gọi `cls_res = classifier.classify_character(state, cell_id, check_kb_consistency=True)`.
     * Nếu `cls_res.status == VerdictStatus.INCONSISTENT` $\rightarrow$ trả về `MoveValidationResult.INCONSISTENT`.
     * Nếu `cls_res.status == VerdictStatus.UNKNOWN` $\rightarrow$ trả về `MoveValidationResult.NOT_PROVABLE`.
     * Nếu `cls_res.status != proposed_verdict` $\rightarrow$ trả về `MoveValidationResult.CONTRADICTED`.
     * Nếu `cls_res.status == proposed_verdict` $\rightarrow$ trả về `MoveValidationResult.ACCEPTED`.

3. **`hint_service.py` — Lớp `HintService`:**
   * `def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule, classifier: EntailmentClassifier) -> None`
   * `def get_hint(self, state: PublicKnowledgeState) -> HintResponse`:
     * Dựng `kb = encoder.build_knowledge_base(state)`. Duyệt `state.get_unsolved_cells()` theo thứ tự Row-Major, tìm ô đầu tiên `target_cell` có trạng thái ép buộc `CRIMINAL` hoặc `INNOCENT` (giả sử ứng với literal `forced_lit`). Nếu không có ô nào, trả về `HintResponse(has_hint=False)`.
     * Tìm tập clue tối thiểu bằng thuật toán xóa dần (Deletion-based MUS):
       * Khởi tạo `kept_clue_ids = [c.clue_id for c in state.get_revealed_clues()]`.
       * Duyệt từng `cid` trong bản sao của `kept_clue_ids`: tạo tập mệnh đề thử nghiệm gồm `kb.unit_clauses` + các mệnh đề trong `kb.clue_clause_map[k]` với mọi `k in kept_clue_ids if k != cid`.
       * Giải với `assumptions=[-forced_lit]`. Nếu kết quả vẫn là UNSAT (không cần `cid` vẫn chứng minh được) $\rightarrow$ xóa `cid` khỏi `kept_clue_ids`. Nếu kết quả chuyển sang SAT $\rightarrow$ giữ `cid` lại.
     * Tập hợp các ô tham chiếu của `kept_clue_ids` qua `encoder.get_referenced_cells(...)` và trả về `HintResponse`.

4. **`uniqueness_checker.py` — Lớp `UniquenessChecker`:**
   * `def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None`
   * `def check_uniqueness(self, audit_data: FullPuzzleAuditData, deadline: Optional[float] = None) -> UniquenessReport`:
     * Mã hóa toàn bộ clue qua `kb = encoder.encode_full_puzzle_clues(...)` và gọi `res1 = solver.solve(kb.clauses, kb.total_vars, deadline=deadline)`.
     * Nếu `!res1.is_sat` $\rightarrow$ trả về `UniquenessReport(is_unique=False, has_solution=False, ...)`.
     * Nếu SAT với nghiệm `model1`, tạo mệnh đề chặn chỉ trên $N^2$ biến chính: `blocking_clause = [-v if model1[v] else +v for v in range(1, kb.num_primary_vars + 1)]`.
     * Giải `res2 = solver.solve(kb.clauses + [blocking_clause], kb.total_vars, deadline=deadline)`. Nếu `!res2.is_sat` (UNSAT) thì nghiệm là duy nhất (`is_unique=True`).
     * Kiểm chứng lại nghiệm `primary_solution` trên toàn bộ `audit_data.all_clues` bằng `encoder.evaluate_clue_semantically(...)` để gán cờ `semantic_verified`.

5. **`logic_agent.py` — Lớp `LogicAgentModule(ILogicAgentModule)`:**
   * `def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None`: Khởi tạo `EntailmentClassifier`, `MoveValidator`, `HintService`, `UniquenessChecker` và ủy quyền trực tiếp 5 phương thức của `ILogicAgentModule` xuống 4 lớp này.

---

### 3.4. Module 4: `Source/module_runner/` (Mục 4.4 & 4.5 - Vòng lặp & Thực nghiệm)

1. **`deduction_loop.py` — Lớp `DeductionRunner`:**
   * `def __init__(self, engine: IGameEngine, encoder: ICNFEncoderModule, agent: ILogicAgentModule) -> None`
   * `def step_once(self, deadline: Optional[float] = None) -> Tuple[Optional[DeductionTraceStep], Optional[LoopTerminalState]]:`
     * Nếu `engine.is_solved()` $\rightarrow$ trả về `(None, LoopTerminalState.SOLVED)`.
     * Lấy `state = engine.get_public_state()`, dựng `kb = encoder.build_knowledge_base(state)`.
     * Duyệt `state.get_unsolved_cells()` theo Row-Major: gọi `agent.classify_character(state, cid, precomputed_kb=kb, check_kb_consistency=(idx == 0), deadline=deadline)` và cộng dồn `step_stats`.
     * Nếu gặp `INCONSISTENT` $\rightarrow$ trả về `(None, LoopTerminalState.INCONSISTENT_KB)`.
     * Khi gặp ô đầu tiên có trạng thái `CRIMINAL` hoặc `INNOCENT`: gọi `new_clue = engine.apply_forced_verdict(cid, status)`, đóng gói `DeductionTraceStep` và trả về `(trace_step, None)`.
     * Nếu duyệt hết vẫn chỉ toàn `UNKNOWN` $\rightarrow$ trả về `(None, LoopTerminalState.STUCK_AMBIGUOUS)`.
   * `def run_all(self, timeout_sec: Optional[float] = None) -> Tuple[LoopTerminalState, List[DeductionTraceStep], DPLLStats]:`
     * Lặp gọi `step_once(deadline)` cho tới khi chạm `LoopTerminalState` (bắt `SolverTimeoutError` để trả về `LoopTerminalState.TIMEOUT`).

2. **`trace_recorder.py` — Lớp `TraceRecorder` (Stateless `@staticmethod`):**
   * `@staticmethod def format_trace_table(traces: List[DeductionTraceStep]) -> str`: Định dạng danh sách bước suy luận thành bảng text/Markdown để hiển thị log hoặc xuất báo cáo.
   * `@staticmethod def save_trace_json(traces: List[DeductionTraceStep], filepath: str) -> None`: Lưu toàn bộ vết suy luận ra file JSON.

3. **`experiment_runner.py` — Lớp `ExperimentRunner`:**
   * `def __init__(self, engine_factory: Callable[[str], IGameEngine], encoder: ICNFEncoderModule, solver: IDPLLSolverModule, agent: ILogicAgentModule) -> None`
   * `def evaluate_puzzle_suite(self, puzzle_files: List[str], timeout_sec: float = 60.0) -> List[ExperimentRow]:`
     * Với mỗi file trong `puzzle_files`: khởi tạo `engine = engine_factory(filepath)`, kiểm tra tính duy nhất qua `agent.check_uniqueness(engine.export_full_puzzle_for_audit())`, chạy `DeductionRunner.run_all(timeout_sec)` và thu thập đủ các thông số vào `ExperimentRow`.


