# Báo cáo phần 4.4 (1) và 4.5 — Deductive Logic Agent & Experiments

## 1. Mục 4.4 (1): Phân loại trạng thái, Kiểm chứng nước đi và Gợi ý

### 1.1. Cơ sở tri thức và quy tắc ẩn thông tin

Tại bước suy luận thứ $t$, Logic Agent chỉ nhận `PublicKnowledgeState` từ `GameEngine`, bao gồm các phán quyết đã chứng minh và manh mối của các thẻ đã lật. Cơ sở tri thức $KB_t$ được xây dựng hoàn toàn từ thông tin công khai này:

$$
KB_t = \left(\bigwedge_{c \in \text{RevealedClues}_t} \text{CNF}(c)\right) \land \left(\bigwedge_{(i, s) \in \text{Proved}_t} \ell(i, s)\right)
$$

Mỗi nhân vật $i$ tương ứng một biến mệnh đề chính $C_i$ ($C_i = \text{True}$ là `CRIMINAL`, $C_i = \text{False}$ là `INNOCENT`). Module `module_agent` không import `GameEngine` và không tiếp cận đáp án ẩn hay manh mối của các thẻ chưa mở.

### 1.2. Phân loại trạng thái (`EntailmentClassifier`)

Để đảm bảo không đoán mò, một trạng thái chỉ được kết luận khi nó đúng trong mọi mô hình của $KB_t$. Phép kiểm tra hệ quả logic được quy về hai truy vấn bác bỏ SAT:

$$
KB_t \models C_i \iff KB_t \land \neg C_i \text{ là UNSAT}
$$

$$
KB_t \models \neg C_i \iff KB_t \land C_i \text{ là UNSAT}
$$

```text
CLASSIFY-CHARACTER(state, cell_id, precomputed_kb, check_kb_consistency, deadline):
    if deadline đã hết:
        ném SolverTimeoutError
    kb <- precomputed_kb nếu có, ngược lại ENCODER.build_knowledge_base(state)

    if check_kb_consistency:
        res_kb <- SOLVER.solve(kb.clauses, kb.total_vars, deadline)
        if not res_kb.is_sat:
            return INCONSISTENT

    v <- kb.char_to_var[cell_id]

    // Giả sử cell_id là INNOCENT (~v) -> nếu UNSAT thì bắt buộc CRIMINAL
    if not SOLVER.solve(kb.clauses, kb.total_vars, assumptions=[-v], deadline).is_sat:
        return CRIMINAL

    // Giả sử cell_id là CRIMINAL (+v) -> nếu UNSAT thì bắt buộc INNOCENT
    if not SOLVER.solve(kb.clauses, kb.total_vars, assumptions=[+v], deadline).is_sat:
        return INNOCENT

    return UNKNOWN

CLASSIFY-ALL-UNRESOLVED(state, deadline):
    unresolved <- state.get_unsolved_cells()   // theo thứ tự Row-Major
    if unresolved rỗng: return {}
    kb <- ENCODER.build_knowledge_base(state)

    res[unresolved[0]] <- CLASSIFY-CHARACTER(state, unresolved[0], kb, check_kb_consistency=True, deadline)
    if res[unresolved[0]] == INCONSISTENT:
        gán INCONSISTENT cho các ô còn lại mà không gọi thêm SAT
        return res

    for cid in unresolved[1..]:
        res[cid] <- CLASSIFY-CHARACTER(state, cid, kb, check_kb_consistency=False, deadline)
    return res
```

Khi duyệt toàn bộ ô chưa mở, $KB_t$ chỉ mã hóa một lần và chỉ kiểm tra `SAT(KB)` ở ô đầu tiên. Nếu `SAT(KB & ~v)` đã UNSAT thì hàm kết luận `CRIMINAL` ngay mà không cần gọi truy vấn thứ hai.

### 1.3. Kiểm chứng nước đi (`MoveValidator`)

Khi người chơi gửi phán quyết $p \in \{\text{CRIMINAL}, \text{INNOCENT}\}$ cho một ô chưa lật $i$, `MoveValidator` gọi `classify_character(state, i, check_kb_consistency=True)` và trả về kết quả tương ứng:

| Trạng thái suy luận từ $KB_t$ | Phán quyết người chơi | Kết quả (`MoveValidationResult`) | Hành vi của Engine |
|---|---|---|---|
| `INCONSISTENT` | Bất kỳ | `INCONSISTENT` | Giữ nguyên trạng thái |
| `UNKNOWN` | Bất kỳ | `NOT_PROVABLE` | Từ chối, không lật thẻ |
| `CRIMINAL` / `INNOCENT` | Trùng khớp | `ACCEPTED` | Lật thẻ, mở manh mối mới |
| `CRIMINAL` / `INNOCENT` | Ngược lại | `CONTRADICTED` | Từ chối, không lật thẻ |

### 1.4. Dịch vụ gợi ý (`HintService` — Deletion-based MUS)

`get_hint(state)` duyệt các ô chưa lật theo thứ tự Row-Major để lấy ô đầu tiên bị ép trạng thái (`target_cell`, ứng với literal $L^*$). Sau đó hệ thống loại bỏ các manh mối trang trí (`FLAVOR`) và chạy Deletion-based MUS trên danh sách manh mối đang mở $S$: lần lượt thử bỏ từng manh mối $c \in S$ và kiểm tra

$$
\text{UnitClauses}(KB_t) \land \left(\bigwedge_{k \in S \setminus \{c\}} \text{CNF}(k)\right) \land \neg L^* \stackrel{?}{=} \text{UNSAT}.
$$

Nếu vẫn là UNSAT thì $c$ dư thừa và được loại khỏi $S$. Cuối cùng, hệ thống gom các `referenced_cells` từ tập $S$ tối giản theo thứ tự Row-Major để giao diện tô sáng.

```text
GET-HINT(state):
    kb <- ENCODER.build_knowledge_base(state)
    tìm ô đầu tiên (target_cell, status) bị ép theo Row-Major
    if không có ô nào bị ép (hoặc KB mâu thuẫn):
        return HintResponse(has_hint=False)

    L* <- +kb.char_to_var[target_cell] nếu status == CRIMINAL ngược lại -kb.char_to_var[target_cell]
    S <- các clue_id đã mở có clue_type != FLAVOR

    for c in copy(S):
        trial <- kb.unit_clauses + các mệnh đề của (S \ {c})
        if not SOLVER.solve(trial, kb.total_vars, assumptions=[-L*]).is_sat:
            S.remove(c)

    referenced <- hợp các ô tham chiếu của các clue trong S (giữ thứ tự Row-Major)
    return HintResponse(has_hint=True, target_cell, status, S, referenced)
```

Số lần gọi SAT tối đa của một lần gợi ý là $1 + 2|U| + |R_{\text{logic}}|$, với $|U|$ là số ô chưa lật và $|R_{\text{logic}}|$ là số manh mối logic đã mở.

## 2. Mục 4.5: Thực nghiệm (Experiments)

### 2.1. Bộ dữ liệu và cách đo

- **Bộ 10 màn chơi cố định (`docs/experiments/puzzles/`):** gồm 4 màn từ bộ `levels.rar` của nhóm (`3x3_202611227`, `3x4_202611324`, `4x4_202611421`, `5x5_202611518`) và 6 màn bổ sung sinh từ `frontend/scripts/generate_levels.ts` (seed `202611230`, `202611235`). Tổng cộng có 3 màn $3 \times 3$, 2 màn $3 \times 4$, 3 màn $4 \times 4$ và 2 màn $5 \times 5$ (stress case), bao phủ các loại vùng `ROW`, `COL`, `NEIGHBORS`, `COMMON_NEIGHBORS`, `PROFESSION`.
- **3 trường hợp biên:** `edge-ambiguous-3x3` (nhiều nghiệm, dừng ở `STUCK_AMBIGUOUS`), `edge-corrupt-input` (JSON lỗi, ghi nhận `ERROR`), và `edge-timeout-5x5` (chạy màn $5 \times 5$ với giới hạn $10^{-6}\text{ s}$ để kiểm tra ghi nhận `TIMEOUT`). Các ca này đều được giữ lại trong bảng kết quả và file CSV.
- **Quy trình chạy:** Mỗi màn trong bộ cố định chạy 1 lượt warm-up rồi đo lặp 3 lần liên tiếp trên cùng máy (`Python 3.14.0`, `macOS arm64`, `timeout = 60s`). Thời gian báo cáo là trung vị (median); các bộ đếm cấu trúc được kiểm tra khớp tuyệt đối giữa cả 3 lần chạy (`Stable = True`).
- **Nguồn số liệu cuối:** Chạy lại trực tiếp trên toàn bộ hệ thống sau khi các PR #6, #7, #8 và `GameEngine` đã được merge vào `main` (commit `6c170fd8a1b99e9513e759d1761399f6b6551994`, `working_tree_dirty_before_run = false`).

### 2.2. Kết quả trên 10 màn chơi cố định

| Puzzle | Board | State | Unique | Semantic | Vars (P/A) | Clauses | Steps | SAT | Dec | Prop | Back | Median (ms) | Stable |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `3x3-202611227` | 3×3 | `SOLVED` | True | True | 9/0 | 48 | 8 | 33 | 0 | 231 | 0 | 1.24 | True |
| `3x3-541031772` | 3×3 | `SOLVED` | True | True | 9/0 | 86 | 8 | 44 | 4 | 306 | 0 | 1.68 | True |
| `3x3-572081302` | 3×3 | `SOLVED` | True | True | 9/0 | 70 | 8 | 39 | 0 | 244 | 0 | 1.52 | True |
| `3x4-202611324` | 3×4 | `SOLVED` | True | True | 12/0 | 211 | 11 | 70 | 58 | 610 | 0 | 4.93 | True |
| `3x4-615524339` | 3×4 | `SOLVED` | True | True | 12/0 | 171 | 11 | 58 | 0 | 460 | 0 | 3.08 | True |
| `4x4-202611421` | 4×4 | `SOLVED` | True | True | 16/0 | 121 | 15 | 131 | 41 | 1537 | 3 | 7.86 | True |
| `4x4-215542722` | 4×4 | `SOLVED` | True | True | 16/0 | 116 | 15 | 102 | 0 | 1050 | 0 | 5.62 | True |
| `4x4-860727943` | 4×4 | `SOLVED` | True | True | 16/0 | 200 | 15 | 118 | 101 | 1114 | 0 | 6.93 | True |
| `5x5-202611518` | 5×5 | `SOLVED` | True | True | 25/0 | 565 | 24 | 242 | 477 | 3960 | 3 | 101.57 | True |
| `5x5-276594025` | 5×5 | `SOLVED` | True | True | 25/0 | 948 | 24 | 185 | 235 | 3002 | 0 | 59.84 | True |

*`Clauses` là số mệnh đề CNF của cơ sở tri thức cuối khi mọi thẻ đã mở; `SAT`, `Dec`, `Prop`, `Back` là tổng của Uniqueness Audit và Deduction Loop.*

### 2.3. Tách chi phí Uniqueness Audit và Deduction Loop

| Puzzle | Board | Audit SAT | Audit Dec | Audit Prop | Audit Back | Audit (ms) | Ded SAT | Ded Dec | Ded Prop | Ded Back | Ded (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `3x3-202611227` | 3×3 | 2 | 0 | 18 | 0 | 0.19 | 31 | 0 | 213 | 0 | 0.86 |
| `3x3-541031772` | 3×3 | 2 | 0 | 18 | 0 | 0.26 | 42 | 4 | 288 | 0 | 1.23 |
| `3x3-572081302` | 3×3 | 2 | 0 | 18 | 0 | 0.23 | 37 | 0 | 226 | 0 | 1.11 |
| `3x4-202611324` | 3×4 | 2 | 0 | 24 | 0 | 0.57 | 68 | 58 | 586 | 0 | 4.11 |
| `3x4-615524339` | 3×4 | 2 | 0 | 24 | 0 | 0.49 | 56 | 0 | 436 | 0 | 2.34 |
| `4x4-202611421` | 4×4 | 2 | 0 | 32 | 0 | 0.53 | 129 | 41 | 1505 | 3 | 7.02 |
| `4x4-215542722` | 4×4 | 2 | 0 | 32 | 0 | 0.47 | 100 | 0 | 1018 | 0 | 4.84 |
| `4x4-860727943` | 4×4 | 2 | 0 | 32 | 0 | 0.68 | 116 | 101 | 1082 | 0 | 5.91 |
| `5x5-202611518` | 5×5 | 2 | 0 | 50 | 0 | 2.31 | 240 | 477 | 3910 | 3 | 98.64 |
| `5x5-276594025` | 5×5 | 2 | 0 | 50 | 0 | 3.57 | 183 | 235 | 2952 | 0 | 55.56 |

### 2.4. Các trường hợp biên (Ambiguous / Error / Timeout)

| Case | State | Unique | Complete | Steps | SAT | Time (ms) | Chi tiết |
|---|---|---|---|---:|---:|---:|---|
| `edge-ambiguous-3x3` | `STUCK_AMBIGUOUS` | False | True | 0 | 19 | 0.21 | Dừng an toàn khi không có ô nào bị ép |
| `edge-corrupt-input` | `ERROR` | False | False | 0 | 0 | 0.05 | `JSONDecodeError`: file JSON không hợp lệ |
| `edge-timeout-5x5` | `TIMEOUT` | False | False | 0 | 0 | 0.27 | Hết thời gian cho phép ($10^{-6}\text{ s}$) |

### 2.5. Biểu đồ

![CNF Clauses vs SAT Calls](experiments/chart-scaling-clauses-sat.svg)

![Median Runtime Breakdown](experiments/chart-runtime-breakdown.svg)

### 2.6. Nhận xét và hạn chế

**Nhận xét:**
- Cả 10 màn cố định đều giải hoàn chỉnh mà không đoán (`SOLVED`, `Unique = True`, `Semantic = True`), số bước suy luận đúng bằng $W \times H - 1$ (8, 11, 15 và 24 bước). Các bộ đếm cấu trúc hoàn toàn giống nhau qua 3 lần chạy.
- Khi kích thước lưới tăng từ $3 \times 3$ lên $5 \times 5$, số mệnh đề CNF tăng từ $48\text{–}86$ lên $565\text{–}948$, số lời gọi SAT tăng từ $33\text{–}44$ lên $185\text{–}242$, và thời gian trung vị tăng từ khoảng $1.24\text{–}1.68\text{ ms}$ lên $59.84\text{–}101.57\text{ ms}$.
- Uniqueness Audit chỉ tốn đúng 2 lần gọi SAT và 0 decisions/backtracks (dưới 6% tổng thời gian ở $5 \times 5$) vì tập manh mối đầy đủ rất chặt nên Unit Propagation suy trực tiếp ra nghiệm. Ngược lại, Deduction Loop chiếm trên 90% tổng thời gian ở hai stress case do ở các bước đầu $KB_t$ còn ít ràng buộc, dẫn tới nhiều bước phân nhánh (tối đa 477 decisions) và quay lui (3 backtracks ở `4x4-202611421` và `5x5-202611518`).
- So sánh hai màn $5 \times 5$: `5x5-276594025` có nhiều mệnh đề hơn `5x5-202611518` (948 so với 565) nhưng giải nhanh hơn ($59.84\text{ ms}$ so với $101.57\text{ ms}$), ít truy vấn SAT hơn (185 so với 242) và không cần backtrack. Điều này cho thấy khả năng lan truyền đơn vị ở các bước đầu ảnh hưởng đến thời gian giải rõ hơn số lượng mệnh đề đơn thuần.

**Hạn chế:**
- Tập 10 màn đủ minh họa xu hướng từ $3 \times 3$ đến $5 \times 5$, nhưng chưa đủ lớn để khái quát hiệu năng trung bình trên mọi phân bố màn chơi.
- Mã hóa cardinality tổ hợp trực tiếp giữ `num_aux_vars = 0`, tuy nhiên số mệnh đề tăng nhanh theo $\binom{|R|}{k+1}$ khi kích thước vùng lớn (như `5x5-276594025` lên tới 948 clauses).
- Kết quả trên được đo sau khi toàn bộ các module 4.1–4.5 đã hợp nhất trên `main`; chỉ cần chạy lại nếu bộ mã hoặc bộ dữ liệu thay đổi trước khi xuất bản PDF.

### 2.7. Lệnh chạy lại thực nghiệm và kiểm thử

```bash
python3 backend/tests/check_project_rules.py --scope module_agent
python3 backend/tests/check_project_rules.py --scope module_runner
uv run pytest backend/tests/test_agent.py backend/tests/test_runner.py backend/tests/test_agent_experiments.py -v
python3 scripts/run_experiments_4_5.py --repetitions 3
```

Các file kết quả lưu tại `docs/experiments/` (`raw-results.csv`, `benchmark-summary.csv`, `benchmark-results.md`, `deduction-trace-{3x3,4x4,5x5}.json`, `environment.json`, và 2 biểu đồ SVG).
