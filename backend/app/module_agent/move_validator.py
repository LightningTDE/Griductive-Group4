# Kiểm chứng tính hợp lệ logic cho nước đi phán quyết của người chơi.

from common.enums import VerdictStatus
from common.models import PublicKnowledgeState, ValidationResponse
from module_agent.entailment_classifier import EntailmentClassifier


class MoveValidator:
    """Đối chiếu phán quyết người chơi đề xuất với hệ quả logic rút ra từ tri thức công khai.

    Parameters
    ----------
    classifier : EntailmentClassifier
        Bộ phân loại hệ quả logic dùng để xác định trạng thái bắt buộc của ô.

    Attributes
    ----------
    classifier : EntailmentClassifier
        Bộ phân loại hệ quả logic đang sử dụng.
    """

    def __init__(self, classifier: EntailmentClassifier) -> None:
        """Khởi tạo bộ kiểm chứng nước đi người chơi.

        Parameters
        ----------
        classifier : EntailmentClassifier
            Thực thể phân loại hệ quả logic cho từng ô.
        """
        self.classifier = classifier

    def validate_player_move(
        self,
        state: PublicKnowledgeState,
        cell_id: str,
        proposed_verdict: VerdictStatus,
    ) -> ValidationResponse:
        """Kiểm chứng phán quyết đề xuất cho `cell_id` và ánh xạ sang `MoveValidationResult`.

        Ánh xạ `INCONSISTENT` -> `INCONSISTENT`, `UNKNOWN` -> `NOT_PROVABLE`,
        khác trạng thái bắt buộc -> `CONTRADICTED`, khớp trạng thái bắt buộc -> `ACCEPTED`.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.
        cell_id : str
            Mã ô người chơi muốn phán quyết.
        proposed_verdict : VerdictStatus
            Phán quyết người chơi đề xuất (`CRIMINAL` hoặc `INNOCENT`).

        Returns
        -------
        ValidationResponse
            Kết quả kiểm chứng, trạng thái bắt buộc, thông điệp giải thích và thống kê DPLL.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("MoveValidator.validate_player_move")
