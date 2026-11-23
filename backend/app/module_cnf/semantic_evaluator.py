# Đánh giá ngữ nghĩa trực tiếp của từng loại manh mối độc lập với bộ mã hóa CNF.


from common.enums import VerdictStatus
from common.models import Clue


class SemanticEvaluator:
    # Kiểm định giá trị đúng sai trực tiếp của `Clue` trên một phép gán đầy đủ.

    @staticmethod
    def evaluate(
        clue: Clue,
        complete_assignment: dict[str, VerdictStatus],
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> bool:
        """Đánh giá trực tiếp tất cả 14 loại `ClueType` theo định nghĩa toán học gốc.

        Được sử dụng làm bộ kiểm chứng độc lập để đối chiếu tính đúng đắn của bộ mã hóa CNF.

        Parameters
        ----------
        clue : Clue
            Manh mối cần kiểm tra.
        complete_assignment : dict[str, VerdictStatus]
            Phép gán đầy đủ trạng thái cho mọi ô trên bàn chơi.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp phục vụ phân giải vùng `PROFESSION`.

        Returns
        -------
        bool
            `True` nếu phép gán thỏa mãn manh mối, ngược lại `False`.

        Raises
        ------
        InvalidClueError
            Nếu loại manh mối hoặc tham số đi kèm không hợp lệ.
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("SemanticEvaluator.evaluate")
