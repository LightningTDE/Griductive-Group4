# Kiểm toán tính có nghiệm, tính duy nhất nghiệm và xác minh ngữ nghĩa toàn màn chơi.


from common.interfaces import ICNFEncoderModule, IDPLLSolverModule
from common.models import FullPuzzleAuditData, UniquenessReport


class UniquenessChecker:
    """Kiểm định toàn màn chơi có đúng một nghiệm hợp lệ và khớp ngữ nghĩa trên mọi manh mối.

    Parameters
    ----------
    encoder : ICNFEncoderModule
        Bộ mã hóa toàn bộ manh mối sang CNF và đánh giá ngữ nghĩa độc lập.
    solver : IDPLLSolverModule
        Bộ giải SAT dùng để tìm nghiệm chính và kiểm tra nghiệm thay thế.

    Attributes
    ----------
    encoder : ICNFEncoderModule
        Module mã hóa CNF đang sử dụng.
    solver : IDPLLSolverModule
        Module giải SAT đang sử dụng.
    """

    def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None:
        """Khởi tạo bộ kiểm toán tính duy nhất nghiệm.

        Parameters
        ----------
        encoder : ICNFEncoderModule
            Bộ mã hóa CNF và bộ đánh giá ngữ nghĩa.
        solver : IDPLLSolverModule
            Bộ giải DPLL SAT.
        """
        self.encoder = encoder
        self.solver = solver

    def check_uniqueness(
        self,
        audit_data: FullPuzzleAuditData,
        deadline: float | None = None,
    ) -> UniquenessReport:
        """Kiểm tra màn chơi có đúng một nghiệm duy nhất và xác minh ngữ nghĩa độc lập.

        Tìm nghiệm chính bằng truy vấn SAT lần 1, thêm mệnh đề chặn chỉ trên các biến chính
        `1..num_primary_vars` để tìm nghiệm thay thế ở lần 2, rồi kiểm định toàn bộ manh mối
        và sự kiện ban đầu bằng `evaluate_clue_semantically`.

        Parameters
        ----------
        audit_data : FullPuzzleAuditData
            Dữ liệu toàn bộ manh mối, sự kiện khởi đầu và nghề nghiệp của màn chơi.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho các lệnh gọi bộ giải SAT.

        Returns
        -------
        UniquenessReport
            Báo cáo gồm `has_solution`, `is_unique`, nghiệm chính, nghiệm thay thế,
            `semantic_verified` và thống kê DPLL.

        Raises
        ------
        SolverTimeoutError
            Nếu quá trình kiểm toán vượt quá `deadline`.
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("UniquenessChecker.check_uniqueness")
