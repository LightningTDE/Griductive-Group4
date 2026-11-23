# Gói bộ giải DPLL SAT thuần túy hỗ trợ lan truyền đơn vị và quay lui.
# Rút gọn công thức CNF khi áp dụng phép gán một literal bằng True.


class ClauseReducer:
    # Thực hiện phép rút gọn công thức CNF theo một literal đã gán đúng.

    @staticmethod
    def apply_literal(clauses: list[list[int]], lit: int) -> list[list[int]] | None:
        """Rút gọn tập mệnh đề CNF với giả định `lit` có giá trị True.

        Loại bỏ các mệnh đề đã thỏa (chứa `lit`) và xóa `-lit` khỏi các mệnh đề còn lại;
        nếu phát sinh mệnh đề rỗng `[]` thì trả về `None` báo mâu thuẫn.

        Parameters
        ----------
        clauses : list[list[int]]
            Danh sách các mệnh đề CNF hiện tại.
        lit : int
            Literal được gán giá trị True.

        Returns
        -------
        list[list[int]] | None
            Danh sách mệnh đề đã rút gọn, hoặc `None` nếu xuất hiện mâu thuẫn.
        """
        reduced: list[list[int]] = []
        for clause in clauses:
            if not clause:
                # Mệnh đề rỗng có sẵn từ đầu cũng là mâu thuẫn.
                return None
            if lit in clause:
                continue  # Mệnh đề đã được thỏa mãn.
            if -lit in clause:
                shrunk = [x for x in clause if x != -lit]
                if not shrunk:
                    return None  # Mọi literal đều False -> mâu thuẫn.
                reduced.append(shrunk)
            else:
                reduced.append(clause)
        return reduced