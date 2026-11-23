# Kiểm chứng tính hợp lệ logic cho nước đi phán quyết của người chơi.

from common.enums import MoveValidationResult, VerdictStatus
from common.exceptions import InvalidClueError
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
        ValueError
            Nếu `proposed_verdict` không phải `CRIMINAL` hoặc `INNOCENT`.
        InvalidClueError
            Nếu `cell_id` không tồn tại hoặc ô đã được lật từ trước.
        """
        if proposed_verdict not in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT):
            raise ValueError("proposed_verdict must be VerdictStatus.CRIMINAL or VerdictStatus.INNOCENT")
        if cell_id not in state.cards:
            raise InvalidClueError(f"Unknown cell_id: {cell_id!r}")
        if state.cards[cell_id].is_revealed:
            raise InvalidClueError(f"Cell {cell_id!r} is already revealed")

        cls_res = self.classifier.classify_character(
            state,
            cell_id,
            check_kb_consistency=True,
        )
        forced = cls_res.status

        if forced == VerdictStatus.INCONSISTENT:
            result = MoveValidationResult.INCONSISTENT
            message = "The public knowledge base is inconsistent."
        elif forced == VerdictStatus.UNKNOWN:
            result = MoveValidationResult.NOT_PROVABLE
            message = f"Neither verdict for {cell_id} is logically forced by the revealed clues."
        elif forced == proposed_verdict:
            result = MoveValidationResult.ACCEPTED
            message = f"Verdict {proposed_verdict.value} for {cell_id} is logically entailed."
        else:
            result = MoveValidationResult.CONTRADICTED
            message = f"Proposed verdict contradicts public clues; {cell_id} is forced to be {forced.value}."

        return ValidationResponse(
            result=result,
            forced_status=forced,
            message=message,
            stats=cls_res.stats,
        )
