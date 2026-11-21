# Cung cấp chiến lược chọn biến phân nhánh (Branching) cho bộ giải DPLL.



class VariableSelector:
    # Chọn biến chưa được gán để thực hiện phân nhánh trong cây tìm kiếm DPLL.

    @staticmethod
    def select_unassigned_var(
        clauses: list[list[int]],
        assignment: dict[int, bool],
        num_vars: int,
    ) -> int | None:
        """Chọn một biến thuộc `1..num_vars` chưa nằm trong `assignment` để phân nhánh.

        Parameters
        ----------
        clauses : list[list[int]]
            Danh sách mệnh đề CNF còn lại sau rút gọn.
        assignment : dict[int, bool]
            Phép gán chân trị hiện tại.
        num_vars : int
            Tổng số biến tối đa trong công thức.

        Returns
        -------
        int | None
            Chỉ số biến nguyên dương tiếp theo cần phân nhánh, hoặc `None` nếu mọi biến đã gán.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("VariableSelector.select_unassigned_var")
