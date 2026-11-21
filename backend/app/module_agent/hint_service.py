# Tìm ô suy luận được tiếp theo và rút gọn tập manh mối chứng minh tối thiểu (Deletion MUS).

from common.interfaces import ICNFEncoderModule, IDPLLSolverModule
from common.models import HintResponse, PublicKnowledgeState
from module_agent.entailment_classifier import EntailmentClassifier


class HintService:
    """Sinh gợi ý tất định kèm tập manh mối chứng minh tối thiểu cho bước đi tiếp theo.

    Parameters
    ----------
    encoder : ICNFEncoderModule
        Bộ mã hóa CNF và trích xuất ô tham chiếu cho các manh mối.
    solver : IDPLLSolverModule
        Bộ giải SAT dùng để rút gọn tập manh mối hỗ trợ bằng thuật toán Deletion MUS.
    classifier : EntailmentClassifier
        Bộ phân loại hệ quả logic dùng để tìm ô đầu tiên bị ép trạng thái.

    Attributes
    ----------
    encoder : ICNFEncoderModule
        Module mã hóa CNF đang sử dụng.
    solver : IDPLLSolverModule
        Module giải SAT đang sử dụng.
    classifier : EntailmentClassifier
        Module phân loại hệ quả logic đang sử dụng.
    """

    def __init__(
        self,
        encoder: ICNFEncoderModule,
        solver: IDPLLSolverModule,
        classifier: EntailmentClassifier,
    ) -> None:
        """Khởi tạo dịch vụ gợi ý nước đi.

        Parameters
        ----------
        encoder : ICNFEncoderModule
            Bộ mã hóa CNF và truy xuất ô tham chiếu.
        solver : IDPLLSolverModule
            Bộ giải SAT phục vụ tìm tập con không thỏa mãn tối thiểu (MUS).
        classifier : EntailmentClassifier
            Bộ phân loại trạng thái các ô chưa lật.
        """
        self.encoder = encoder
        self.solver = solver
        self.classifier = classifier

    def get_hint(self, state: PublicKnowledgeState) -> HintResponse:
        """Tìm ô đầu tiên bị ép theo thứ tự Row-Major và rút gọn tập manh mối chứng minh tối thiểu.

        Loại bỏ các manh mối `FLAVOR`, áp dụng Deletion MUS để thu `supporting_clue_ids`
        và tổng hợp danh sách `referenced_cells` tương ứng.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.

        Returns
        -------
        HintResponse
            Kết quả gợi ý gồm ô mục tiêu, trạng thái suy luận, tập manh mối tối thiểu và thống kê DPLL.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("HintService.get_hint")
