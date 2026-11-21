# Facade hợp nhất bốn dịch vụ suy luận của Logic Agent Griductive.


from common.enums import VerdictStatus
from common.interfaces import ICNFEncoderModule, IDPLLSolverModule, ILogicAgentModule
from common.models import (
    CNFKnowledgeBase,
    CharacterClassification,
    FullPuzzleAuditData,
    HintResponse,
    PublicKnowledgeState,
    UniquenessReport,
    ValidationResponse,
)
from module_agent.entailment_classifier import EntailmentClassifier
from module_agent.hint_service import HintService
from module_agent.move_validator import MoveValidator
from module_agent.uniqueness_checker import UniquenessChecker


class LogicAgentModule(ILogicAgentModule):
    """Hợp nhất phân loại hệ quả, kiểm chứng nước đi, gợi ý tối thiểu và kiểm toán duy nhất.

    Parameters
    ----------
    encoder : ICNFEncoderModule
        Bộ mã hóa tri thức sang CNF và đánh giá ngữ nghĩa.
    solver : IDPLLSolverModule
        Bộ giải DPLL SAT dùng chung cho các dịch vụ suy luận.

    Attributes
    ----------
    encoder : ICNFEncoderModule
        Module mã hóa CNF.
    solver : IDPLLSolverModule
        Module giải SAT.
    classifier : EntailmentClassifier
        Dịch vụ phân loại trạng thái bắt buộc của các ô.
    validator : MoveValidator
        Dịch vụ kiểm chứng nước đi của người chơi.
    hint_service : HintService
        Dịch vụ gợi ý ô tiếp theo và rút gọn manh mối hỗ trợ.
    uniqueness_checker : UniquenessChecker
        Dịch vụ kiểm toán nghiệm duy nhất toàn màn chơi.
    """

    def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None:
        """Khởi tạo Logic Agent cùng bốn dịch vụ con phụ thuộc.

        Parameters
        ----------
        encoder : ICNFEncoderModule
            Bộ mã hóa CNF.
        solver : IDPLLSolverModule
            Bộ giải DPLL SAT.
        """
        self.encoder = encoder
        self.solver = solver
        self.classifier = EntailmentClassifier(encoder, solver)
        self.validator = MoveValidator(self.classifier)
        self.hint_service = HintService(encoder, solver, self.classifier)
        self.uniqueness_checker = UniquenessChecker(encoder, solver)

    def classify_character(
        self,
        state: PublicKnowledgeState,
        cell_id: str,
        precomputed_kb: CNFKnowledgeBase | None = None,
        check_kb_consistency: bool = True,
        deadline: float | None = None,
    ) -> CharacterClassification:
        """Ủy quyền phân loại trạng thái bắt buộc của một ô cho `EntailmentClassifier`.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.
        cell_id : str
            Mã ô cần phân loại.
        precomputed_kb : CNFKnowledgeBase | None, optional, default: None
            Cơ sở tri thức CNF đã xây dựng sẵn.
        check_kb_consistency : bool, optional, default: True
            Có kiểm tra tính nhất quán cơ sở tri thức trước khi phân loại hay không.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho các truy vấn SAT.

        Returns
        -------
        CharacterClassification
            Kết quả phân loại, nhật ký truy vấn và thống kê DPLL.
        """
        return self.classifier.classify_character(
            state,
            cell_id,
            precomputed_kb=precomputed_kb,
            check_kb_consistency=check_kb_consistency,
            deadline=deadline,
        )

    def classify_all_unresolved(
        self,
        state: PublicKnowledgeState,
        deadline: float | None = None,
    ) -> dict[str, CharacterClassification]:
        """Ủy quyền phân loại toàn bộ các ô chưa lật cho `EntailmentClassifier`.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho toàn bộ lượt phân loại.

        Returns
        -------
        dict[str, CharacterClassification]
            Ánh xạ từng mã ô chưa lật tới kết quả phân loại tương ứng.
        """
        return self.classifier.classify_all_unresolved(state, deadline=deadline)

    def validate_player_move(
        self,
        state: PublicKnowledgeState,
        cell_id: str,
        proposed_verdict: VerdictStatus,
    ) -> ValidationResponse:
        """Ủy quyền kiểm chứng nước đi người chơi cho `MoveValidator`.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.
        cell_id : str
            Mã ô mục tiêu.
        proposed_verdict : VerdictStatus
            Phán quyết người chơi đề xuất.

        Returns
        -------
        ValidationResponse
            Kết quả kiểm chứng nước đi cùng thông điệp và thống kê DPLL.
        """
        return self.validator.validate_player_move(state, cell_id, proposed_verdict)

    def get_hint(self, state: PublicKnowledgeState) -> HintResponse:
        """Ủy quyền tìm gợi ý và tập manh mối hỗ trợ tối thiểu cho `HintService`.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.

        Returns
        -------
        HintResponse
            Thông tin gợi ý nước đi kế tiếp và thống kê DPLL.
        """
        return self.hint_service.get_hint(state)

    def check_uniqueness(
        self,
        audit_data: FullPuzzleAuditData,
        deadline: float | None = None,
    ) -> UniquenessReport:
        """Ủy quyền kiểm toán tính duy nhất nghiệm toàn màn chơi cho `UniquenessChecker`.

        Parameters
        ----------
        audit_data : FullPuzzleAuditData
            Dữ liệu toàn cục của màn chơi cần kiểm toán.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho quá trình kiểm toán.

        Returns
        -------
        UniquenessReport
            Báo cáo nghiệm chính, nghiệm thay thế, xác minh ngữ nghĩa và thống kê DPLL.
        """
        return self.uniqueness_checker.check_uniqueness(audit_data, deadline=deadline)
