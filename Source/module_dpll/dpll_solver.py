"""
File: dpll_solver.py — Lớp DPLLSolverModule(IDPLLSolverModule)

Nhiệm vụ:
- def __init__(self) -> None

- def solve(self, clauses: List[List[int]], num_vars: int, assumptions: Optional[List[int]] = None, deadline: Optional[float] = None) -> DPLLResult:
    Khởi tạo stats = DPLLStats(sat_calls=1), nối các literal trong assumptions thành các mệnh đề đơn vị [[lit]] vào bản sao của clauses.
    Gọi hàm đệ quy _dpll_search(working_clauses, assignment, num_vars, stats, deadline):
    + Đầu mỗi bước đệ quy: nếu deadline is not None and time.perf_counter() > deadline, ném SolverTimeoutError.
    + Chạy UnitPropagator.propagate. Nếu conflict (None), trả về UNSAT.
    + Nếu working_clauses rỗng, điền mặc định False cho các biến chưa gán trong 1..num_vars và trả về SAT kèm model.
    + Chọn biến var = VariableSelector.select_unassigned_var(...), tăng stats.decisions += 1, thử nhánh var = True (+var).
    + Nếu UNSAT, tăng stats.backtracks += 1 và thử nhánh var = False (-var).
"""
