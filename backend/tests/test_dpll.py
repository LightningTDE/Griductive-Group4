# Bộ kiểm thử độc lập cho Module 2 - DPLL SAT (Mục 4.3): rút gọn mệnh đề, lan truyền đơn vị, chọn biến và tìm kiếm quay lui.

import time
import pytest

from common.exceptions import SolverTimeoutError
from common.models import DPLLStats
from module_dpll.clause_reducer import ClauseReducer
from module_dpll.dpll_solver import DPLLSolverModule
from module_dpll.heuristics import VariableSelector
from module_dpll.propagator import UnitPropagator


def test_clause_reducer_simplifies_and_detects_conflict() -> None:
    # Kiểm tra xóa mệnh đề đã thỏa, rút gọn literal đối và phát hiện mệnh đề rỗng.
    clauses = [[1, 2], [-1, 3], [-2, -3]]
    reduced = ClauseReducer.apply_literal(clauses, 1)
    assert reduced == [[3], [-2, -3]]

    # Mệnh đề [-1] bị rút gọn thành [] khi gán literal +1 -> trả về None (conflict).
    assert ClauseReducer.apply_literal([[-1], [2]], 1) is None


def test_unit_propagator_chains_and_counts_propagations() -> None:
    # Kiểm tra lan truyền đơn vị liên hoàn và cộng đúng bộ đếm stats.propagations.
    stats = DPLLStats()
    clauses = [[1], [-1, 2], [-2, 3]]
    rem, assign = UnitPropagator.propagate(clauses, {}, stats)
    assert rem == []
    assert assign == {1: True, 2: True, 3: True}
    assert stats.propagations == 3

    conflict_stats = DPLLStats()
    rem_bad, _ = UnitPropagator.propagate([[1], [-1]], {}, conflict_stats)
    assert rem_bad is None


def test_variable_selector_deterministic_order() -> None:
    # Kiểm tra chọn biến chưa gán theo thứ tự xác định.
    var = VariableSelector.select_unassigned_var([[2, 3]], {1: True}, 3)
    assert var in (2, 3)
    assert VariableSelector.select_unassigned_var([], {1: True, 2: False}, 2) is None


def test_dpll_solver_tautology_unsat_sat_and_assumptions() -> None:
    # Kiểm tra các ca chuẩn SAT/UNSAT, giả thiết đơn vị và không làm biến đổi danh sách mệnh đề gốc.
    solver = DPLLSolverModule()

    # Tautology (clauses = []) -> SAT.
    r_empty = solver.solve([], 2)
    assert r_empty.is_sat is True
    assert r_empty.model is not None
    assert set(r_empty.model.keys()) == {1, 2}
    assert r_empty.stats.sat_calls == 1

    # Mệnh đề rỗng [[]] -> UNSAT.
    r_unsat = solver.solve([[]], 2)
    assert r_unsat.is_sat is False
    assert r_unsat.model is None

    # Công thức (1 v 2) ^ (-1 v 2) ^ (-2 v 3) buộc 2=True, 3=True.
    formula = [[1, 2], [-1, 2], [-2, 3]]
    snapshot = [list(c) for c in formula]

    r_sat = solver.solve(formula, 3)
    assert r_sat.is_sat is True
    assert r_sat.model is not None
    assert r_sat.model[2] is True
    assert r_sat.model[3] is True
    assert formula == snapshot

    # Giả thiết -3 phải dẫn đến UNSAT.
    r_refuted = solver.solve(formula, 3, assumptions=[-3])
    assert r_refuted.is_sat is False
    assert r_refuted.stats.sat_calls == 1


def test_dpll_solver_backtracking_and_deadline_timeout() -> None:
    # Kiểm tra quay lui trên công thức vô nghiệm PHP(3,2) và ngoại lệ quá hạn deadline.
    solver = DPLLSolverModule()
    # 3 biến đôi một không đồng thời cùng giá trị (không có 2 giá trị cho 3 phần tử khác nhau từng đôi).
    unsat_3 = [
        [1, 2], [-1, -2],
        [2, 3], [-2, -3],
        [1, 3], [-1, -3],
    ]
    res = solver.solve(unsat_3, 3)
    assert res.is_sat is False
    assert res.stats.decisions >= 1
    assert res.stats.backtracks >= 1

    with pytest.raises(SolverTimeoutError):
        solver.solve(unsat_3, 3, deadline=time.perf_counter() - 1.0)
