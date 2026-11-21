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

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("ClauseReducer.apply_literal")
