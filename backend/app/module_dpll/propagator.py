# Thực hiện lan truyền mệnh đề đơn vị (Unit Propagation) trong thuật toán DPLL.


from common.models import DPLLStats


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
            Phép gán chân trị cục bộ của các biến đã biết.
        stats : DPLLStats
            Đối tượng thống kê được cập nhật số bước lan truyền trực tiếp.

        Returns
        -------
        tuple[list[list[int]] | None, dict[int, bool]]
            Bộ `(reduced_clauses, updated_assignment)`; phần tử đầu là `None` nếu gặp mâu thuẫn.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("UnitPropagator.propagate")
