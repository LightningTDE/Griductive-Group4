# Định nghĩa các giao diện trừu tượng giữa các module chính trong hệ thống Griductive.

from abc import ABC, abstractmethod
from typing import Any
from common.enums import VerdictStatus
from common.models import (
    CNFKnowledgeBase,
    CharacterClassification,
    Clue,
    DPLLResult,
    FullPuzzleAuditData,
    HintResponse,
    PublicKnowledgeState,
    UniquenessReport,
    ValidationResponse,
)


class ICNFEncoderModule(ABC):
    # Giao diện module mã hóa tri thức sang CNF và đánh giá ngữ nghĩa manh mối.

    @abstractmethod
    def build_knowledge_base(self, state: PublicKnowledgeState) -> CNFKnowledgeBase:
        """Xây dựng cơ sở tri thức CNF chỉ từ trạng thái công khai đã lật.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.

        Returns
        -------
        CNFKnowledgeBase
            Cơ sở tri thức CNF chứa ánh xạ biến và danh sách mệnh đề.
        """
        pass

    @abstractmethod
    def encode_full_puzzle_clues(
        self,
        grid_size: int,
        ordered_cells: list[str],
        all_clues: list[Clue],
        initial_facts: dict[str, VerdictStatus],
        professions: dict[str, str] | None = None,
    ) -> CNFKnowledgeBase:
        """Mã hóa toàn bộ manh mối và sự kiện ban đầu của màn chơi sang CNF.

        Parameters
        ----------
        grid_size : int
            Kích thước chuẩn của lưới màn chơi.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự hàng trước (Row-Major).
        all_clues : list[Clue]
            Toàn bộ manh mối có trong màn chơi.
        initial_facts : dict[str, VerdictStatus]
            Ánh xạ các ô khởi đầu tới trạng thái biết trước.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp phục vụ phân giải vùng theo nghề.

        Returns
        -------
        CNFKnowledgeBase
            Cơ sở tri thức CNF đại diện cho toàn bộ ràng buộc của màn chơi.
        """
        pass

    @abstractmethod
    def get_referenced_cells(
        self,
        clue: Clue,
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> list[str]:
        """Lấy danh sách các ô được một manh mối tham chiếu theo thứ tự bàn chơi.

        Parameters
        ----------
        clue : Clue
            Manh mối cần trích xuất các ô tham chiếu.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp nếu manh mối dùng vùng theo nghề.

        Returns
        -------
        list[str]
            Danh sách mã ô duy nhất được manh mối đề cập, giữ thứ tự `ordered_cells`.
        """
        pass

    @abstractmethod
    def evaluate_clue_semantically(
        self,
        clue: Clue,
        complete_assignment: dict[str, VerdictStatus],
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> bool:
        """Đánh giá trực tiếp tính đúng sai của manh mối trên một phép gán đầy đủ.

        Parameters
        ----------
        clue : Clue
            Manh mối cần kiểm tra ngữ nghĩa.
        complete_assignment : dict[str, VerdictStatus]
            Phép gán đầy đủ trạng thái cho mọi ô trên bàn chơi.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp.

        Returns
        -------
        bool
            `True` nếu phép gán thỏa mãn manh mối, ngược lại `False`.
        """
        pass


class IDPLLSolverModule(ABC):
    # Giao diện bộ giải SAT theo thuật toán DPLL.

    @abstractmethod
    def solve(
        self,
        clauses: list[list[int]],
        num_vars: int,
        assumptions: list[int] | None = None,
        deadline: float | None = None,
    ) -> DPLLResult:
        """Kiểm tra tính thỏa mãn được của công thức CNF kèm giả thiết đơn vị.

        Parameters
        ----------
        clauses : list[list[int]]
            Danh sách mệnh đề CNF biểu diễn bằng các literal nguyên khác 0.
        num_vars : int
            Tổng số biến tối đa trong công thức (bao gồm biến chính và biến phụ).
        assumptions : list[int] | None, optional, default: None
            Danh sách literal giả thiết tạm thời cần ép đúng khi giải.
        deadline : float | None, optional, default: None
            Mốc thời gian `time.perf_counter()` tối đa cho phép trước khi hết hạn.

        Returns
        -------
        DPLLResult
            Kết quả thỏa mãn, mô hình nghiệm (nếu SAT) và thống kê thực thi.
        """
        pass


class ILogicAgentModule(ABC):
    # Giao diện Logic Agent trên trạng thái công khai và kiểm toán màn chơi.

    @abstractmethod
    def classify_character(
        self,
        state: PublicKnowledgeState,
        cell_id: str,
        precomputed_kb: CNFKnowledgeBase | None = None,
        check_kb_consistency: bool = True,
        deadline: float | None = None,
    ) -> CharacterClassification:
        """Phân loại trạng thái bắt buộc của một ô bằng phép kiểm tra hệ quả logic.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.
        cell_id : str
            Mã ô cần phân loại.
        precomputed_kb : CNFKnowledgeBase | None, optional, default: None
            Cơ sở tri thức CNF đã xây dựng sẵn để tái sử dụng.
        check_kb_consistency : bool, optional, default: True
            Có kiểm tra tính nhất quán của cơ sở tri thức trước khi suy luận hay không.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho các truy vấn SAT.

        Returns
        -------
        CharacterClassification
            Trạng thái suy luận được cùng nhật ký truy vấn và thống kê DPLL.
        """
        pass

    @abstractmethod
    def classify_all_unresolved(
        self, state: PublicKnowledgeState, deadline: float | None = None
    ) -> dict[str, CharacterClassification]:
        """Phân loại toàn bộ các ô chưa được lật trên bàn chơi.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho toàn bộ lượt phân loại.

        Returns
        -------
        dict[str, CharacterClassification]
            Ánh xạ từ từng mã ô chưa lật tới kết quả phân loại tương ứng.
        """
        pass

    @abstractmethod
    def validate_player_move(
        self, state: PublicKnowledgeState, cell_id: str, proposed_verdict: VerdictStatus
    ) -> ValidationResponse:
        """Kiểm chứng nước đi phán quyết do người chơi đề xuất cho một ô.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại.
        cell_id : str
            Mã ô người chơi đang phán quyết.
        proposed_verdict : VerdictStatus
            Phán quyết người chơi đề xuất (`CRIMINAL` hoặc `INNOCENT`).

        Returns
        -------
        ValidationResponse
            Kết quả hợp lệ hay không, trạng thái bắt buộc, thông điệp và thống kê.
        """
        pass

    @abstractmethod
    def get_hint(self, state: PublicKnowledgeState) -> HintResponse:
        """Tìm ô tiếp theo suy luận được kèm tập manh mối hỗ trợ tối thiểu.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại.

        Returns
        -------
        HintResponse
            Thông tin gợi ý gồm ô mục tiêu, trạng thái suy ra và các manh mối chứng minh.
        """
        pass

    @abstractmethod
    def check_uniqueness(
        self, audit_data: FullPuzzleAuditData, deadline: float | None = None
    ) -> UniquenessReport:
        """Kiểm toán tính có nghiệm, tính duy nhất nghiệm và độ khớp ngữ nghĩa của màn chơi.

        Parameters
        ----------
        audit_data : FullPuzzleAuditData
            Dữ liệu đầy đủ toàn bộ manh mối và sự kiện khởi đầu của màn chơi.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho quá trình kiểm toán.

        Returns
        -------
        UniquenessReport
            Báo cáo nghiệm chính, nghiệm thay thế (nếu có), xác minh ngữ nghĩa và thống kê.
        """
        pass


class IGameEngine(ABC):
    # Giao diện quản lý vòng đời màn chơi và thực thi quy tắc ẩn thông tin.

    @abstractmethod
    def load_from_dict(self, data: dict[str, Any]) -> None:
        """Nạp cấu hình màn chơi từ từ điển JSON.

        Parameters
        ----------
        data : dict[str, Any]
            Dữ liệu cấu trúc màn chơi gồm kích thước lưới và danh sách ô.

        Returns
        -------
        None
            Cập nhật trạng thái nội bộ và đưa bàn chơi về trạng thái khởi đầu.
        """
        pass

    @abstractmethod
    def load_puzzle(self, filepath: str) -> None:
        """Đọc tệp JSON màn chơi từ đĩa và nạp vào engine.

        Parameters
        ----------
        filepath : str
            Đường dẫn tệp JSON chứa dữ liệu màn chơi.

        Returns
        -------
        None
            Nạp dữ liệu màn chơi vào trạng thái nội bộ.
        """
        pass

    @abstractmethod
    def restart(self) -> None:
        """Đặt lại các ô đã lật về đúng tập ô khởi đầu của màn chơi.

        Returns
        -------
        None
            Khôi phục tiến trình bàn chơi hiện tại.
        """
        pass

    @abstractmethod
    def get_public_state(self) -> PublicKnowledgeState:
        """Trả về snapshot trạng thái công khai mà không lộ thông tin các ô chưa lật.

        Returns
        -------
        PublicKnowledgeState
            Trạng thái công khai chỉ chứa thông tin và manh mối của các ô đã mở.
        """
        pass

    @abstractmethod
    def is_solved(self) -> bool:
        """Kiểm tra xem toàn bộ các ô trên bàn chơi đã được lật hay chưa.

        Returns
        -------
        bool
            `True` nếu mọi ô đã được lật và bàn chơi không rỗng, ngược lại `False`.
        """
        pass

    @abstractmethod
    def apply_forced_verdict(self, cell_id: str, verdict: VerdictStatus) -> Clue | None:
        """Xác nhận phán quyết cho một ô, lật ô đó và trả về manh mối mới mở.

        Parameters
        ----------
        cell_id : str
            Mã ô cần xác nhận phán quyết.
        verdict : VerdictStatus
            Phán quyết đã được chứng minh (`CRIMINAL` hoặc `INNOCENT`).

        Returns
        -------
        Clue | None
            Manh mối gắn với ô vừa lật, hoặc `None` nếu ô không có manh mối.
        """
        pass

    @abstractmethod
    def export_full_puzzle_for_audit(self) -> FullPuzzleAuditData:
        """Xuất toàn bộ dữ liệu manh mối và sự kiện ban đầu để phục vụ kiểm toán.

        Returns
        -------
        FullPuzzleAuditData
            Dữ liệu đầy đủ của màn chơi dành riêng cho bước kiểm toán duy nhất.
        """
        pass

    @abstractmethod
    def export_raw_puzzle_dict(self) -> dict[str, Any]:
        """Xuất bản sao từ điển JSON gốc của màn chơi hiện tại.

        Returns
        -------
        dict[str, Any]
            Bản sao dữ liệu JSON nguyên bản dùng để lưu trữ ra tệp.
        """
        pass
