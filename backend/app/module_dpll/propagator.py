# Thực hiện lan truyền mệnh đề đơn vị (Unit Propagation) trong thuật toán DPLL.


from common.models import DPLLStats
from module_dpll.clause_reducer import ClauseReducer


class UnitPropagator:
    # Lan truyền mệnh đề đơn vị lặp lại tới điểm bất động hoặc khi phát hiện mâu thuẫn.

    @staticmethod
    def propagate(
        clauses: list[list[int]],
        assignment: dict[int, bool],
        stats: DPLLStats,
    ) -> tuple[list[list[int]] | None, dict[int, bool]]:
        """Lặp rút gọn các mệnh đề độ dài 1, cập nhật phép gán và đếm `stats.propagations`.

        Parameters
        ----------
        clauses : list[list[int]]
            Danh sách mệnh đề CNF hiện tại.
        assignment : dict[int, bool]
            Phép gán chân trị cục bộ của các biến đã biết (không bị sửa trực tiếp).
        stats : DPLLStats
            Đối tượng thống kê được cập nhật số bước lan truyền trực tiếp.

        Returns
        -------
        tuple[list[list[int]] | None, dict[int, bool]]
            Bộ `(reduced_clauses, updated_assignment)`; phần tử đầu là `None` nếu gặp mâu thuẫn.
        """
        assign = dict(assignment)  # Bản sao để không làm bẩn phép gán của nút cha.
        current = clauses
        while True:
            # Mệnh đề rỗng có sẵn -> mâu thuẫn ngay.
            if any(len(c) == 0 for c in current):
                return None, assign

            unit_lit = next((c[0] for c in current if len(c) == 1), None)
            if unit_lit is None:
                return current, assign  # Điểm bất động: không còn mệnh đề đơn vị.

            var, value = abs(unit_lit), unit_lit > 0
            if var in assign:
                if assign[var] != value:
                    return None, assign  # Đã gán ngược với mệnh đề đơn vị.
            else:
                assign[var] = value
                stats.propagations += 1

            reduced = ClauseReducer.apply_literal(current, unit_lit)
            if reduced is None:
                return None, assign
            current = reduced