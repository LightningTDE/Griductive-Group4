# Bộ giải SAT theo thuật toán DPLL thuần túy kèm đo đạc thống kê và kiểm tra thời hạn.

import time

from common.exceptions import SolverTimeoutError
from common.interfaces import IDPLLSolverModule
from common.models import DPLLResult, DPLLStats
from module_dpll.clause_reducer import ClauseReducer
from module_dpll.heuristics import VariableSelector
from module_dpll.propagator import UnitPropagator


class DPLLSolverModule(IDPLLSolverModule):
    """Bộ giải DPLL SAT thuần túy dùng lan truyền đơn vị, phân nhánh và quay lui.

    Ghi nhận đầy đủ các chỉ số `DPLLStats` và kiểm tra quá thời hạn theo `deadline`.
    """

    def __init__(self) -> None:
        # Bộ giải không giữ trạng thái giữa các lần gọi `solve`.
        pass

    def solve(
        self,
        clauses: list[list[int]],
        num_vars: int,
        assumptions: list[int] | None = None,
        deadline: float | None = None,
    ) -> DPLLResult:
        """Giải bài toán thỏa mãn CNF kèm danh sách giả thiết đơn vị và kiểm tra thời hạn.

        Parameters
        ----------
        clauses : list[list[int]]
            Danh sách mệnh đề CNF đầu vào (không bị sửa đổi).
        num_vars : int
            Tổng số biến trong công thức (`1..num_vars`).
        assumptions : list[int] | None, optional, default: None
            Danh sách literal giả thiết tạm thời được nạp thành mệnh đề đơn vị `[lit]`.
        deadline : float | None, optional, default: None
            Mốc thời gian `time.perf_counter()` tối đa cho phép trước khi dừng.

        Returns
        -------
        DPLLResult
            Kết quả gồm `is_sat`, mô hình nghiệm đủ `1..num_vars` (nếu SAT) và `DPLLStats`.

        Raises
        ------
        SolverTimeoutError
            Nếu thời gian thực thi vượt quá `deadline`.
        """
        stats = DPLLStats(sat_calls=1)
        start = time.perf_counter()
        try:
            working = self._normalize(clauses)
            working.extend([lit] for lit in (assumptions or []))
            model = self._dpll_search(working, {}, num_vars, stats, deadline)
        finally:
            stats.runtime_sec = time.perf_counter() - start
        return DPLLResult(is_sat=model is not None, model=model, stats=stats)

    @staticmethod
    def _normalize(clauses: list[list[int]]) -> list[list[int]]:
        # Sao chép mệnh đề, bỏ literal lặp và bỏ mệnh đề hằng đúng (chứa cả x và -x).
        result: list[list[int]] = []
        for clause in clauses:
            uniq = list(dict.fromkeys(clause))
            if any(-lit in uniq for lit in uniq):
                continue
            result.append(uniq)
        return result

    def _dpll_search(
        self,
        clauses: list[list[int]],
        assignment: dict[int, bool],
        num_vars: int,
        stats: DPLLStats,
        deadline: float | None,
    ) -> dict[int, bool] | None:
        # Đệ quy DPLL: trả về model đầy đủ nếu SAT, ngược lại trả về None.
        if deadline is not None and time.perf_counter() > deadline:
            raise SolverTimeoutError("DPLL vượt quá thời hạn deadline.")

        reduced, assignment = UnitPropagator.propagate(clauses, assignment, stats)
        if reduced is None:
            return None  # Conflict.
        if not reduced:
            # Mọi mệnh đề đã thỏa: biến chưa gán là biến tự do -> mặc định False.
            return {v: assignment.get(v, False) for v in range(1, num_vars + 1)}

        var = VariableSelector.select_unassigned_var(reduced, assignment, num_vars)
        if var is None:
            # Còn mệnh đề nhưng không có biến hợp lệ để phân nhánh (biến vượt num_vars).
            return None

        stats.decisions += 1
        for lit in (var, -var):  # Thử True trước rồi tới False.
            branch = ClauseReducer.apply_literal(reduced, lit)
            if branch is not None:
                model = self._dpll_search(
                    branch, {**assignment, var: lit > 0}, num_vars, stats, deadline
                )
                if model is not None:
                    return model
            if lit == var:
                stats.backtracks += 1  # Nhánh True thất bại -> quay lui sang False.
        return None