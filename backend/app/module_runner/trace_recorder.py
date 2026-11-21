# Tiện ích định dạng và xuất nhật ký trace suy luận ra bảng văn bản hoặc tệp JSON.


from common.models import DeductionTraceStep


class TraceRecorder:
    # Định dạng và lưu trữ danh sách các bước trace suy luận `DeductionTraceStep`.

    @staticmethod
    def format_trace_table(traces: list[DeductionTraceStep]) -> str:
        """Định dạng danh sách bước suy luận thành chuỗi bảng văn bản dễ đọc.

        Parameters
        ----------
        traces : list[DeductionTraceStep]
            Danh sách các bước suy luận theo thứ tự thực hiện.

        Returns
        -------
        str
            Chuỗi bảng trình bày số bước, ô mục tiêu, phán quyết, manh mối mở mới và thống kê.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("TraceRecorder.format_trace_table")

    @staticmethod
    def save_trace_json(traces: list[DeductionTraceStep], filepath: str) -> None:
        """Lưu danh sách bước suy luận ra tệp JSON với các enum chuyển đổi sang chuỗi.

        Parameters
        ----------
        traces : list[DeductionTraceStep]
            Danh sách các bước suy luận cần lưu.
        filepath : str
            Đường dẫn tệp JSON đầu ra.

        Returns
        -------
        None
            Ghi trực tiếp nội dung JSON xuống đường dẫn chỉ định.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("TraceRecorder.save_trace_json")
