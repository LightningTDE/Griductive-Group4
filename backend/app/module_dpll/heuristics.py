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

        Chọn biến có chỉ số nhỏ nhất trong số các biến còn xuất hiện trong `clauses`
        (tất định). Biến không còn xuất hiện trong mệnh đề nào bị bỏ qua vì phân nhánh
        trên chúng chỉ làm nhân đôi công việc mà không đổi kết quả.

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
            Chỉ số biến nguyên dương tiếp theo cần phân nhánh, hoặc `None` nếu không còn biến nào.
        """
        candidates = {
            abs(lit)
            for clause in clauses
            for lit in clause
            if 1 <= abs(lit) <= num_vars and abs(lit) not in assignment
        }
        return min(candidates) if candidates else None