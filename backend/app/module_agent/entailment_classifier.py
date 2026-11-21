# Phân loại trạng thái logic bắt buộc của các ô bằng phương pháp kiểm tra bác bỏ SAT.


from common.interfaces import ICNFEncoderModule, IDPLLSolverModule
from common.models import CNFKnowledgeBase, CharacterClassification, PublicKnowledgeState


class EntailmentClassifier:
    """Phân loại hệ quả tất yếu của ô dựa trên truy vấn bác bỏ hai chiều qua SAT.

    Parameters
    ----------
    encoder : ICNFEncoderModule
        Bộ mã hóa tri thức công khai sang cơ sở tri thức CNF.
    solver : IDPLLSolverModule
        Bộ giải DPLL SAT dùng để kiểm tra tính nhất quán và bác bỏ giả thiết.

    Attributes
    ----------
    encoder : ICNFEncoderModule
        Module mã hóa CNF đang sử dụng.
    solver : IDPLLSolverModule
        Module giải SAT đang sử dụng.
    """

    def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None:
        """Khởi tạo bộ phân loại hệ quả logic.

        Parameters
        ----------
        encoder : ICNFEncoderModule
            Bộ mã hóa trạng thái công khai sang CNF.
        solver : IDPLLSolverModule
            Bộ giải SAT thực hiện các truy vấn kiểm tra bác bỏ.
        """
        self.encoder = encoder
        self.solver = solver

    def classify_character(
        self,
        state: PublicKnowledgeState,
        cell_id: str,
        precomputed_kb: CNFKnowledgeBase | None = None,
        check_kb_consistency: bool = True,
        deadline: float | None = None,
    ) -> CharacterClassification:
        """Xác định trạng thái bắt buộc của một ô thông qua phép bác bỏ trên cơ sở tri thức.

        Kiểm tra nhất quán cơ sở tri thức (nếu bật), sau đó kiểm tra `SAT(KB ∧ ~var)`
        và `SAT(KB ∧ +var)` để kết luận `CRIMINAL`, `INNOCENT`, `UNKNOWN` hoặc `INCONSISTENT`.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.
        cell_id : str
            Mã ô cần phân loại.
        precomputed_kb : CNFKnowledgeBase | None, optional, default: None
            Cơ sở tri thức CNF đã xây dựng sẵn để tránh mã hóa lặp lại.
        check_kb_consistency : bool, optional, default: True
            Có kiểm tra `SAT(KB)` trước khi chạy truy vấn bác bỏ hay không.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho các lệnh gọi bộ giải SAT.

        Returns
        -------
        CharacterClassification
            Kết quả phân loại gồm trạng thái, nhật ký truy vấn SAT và thống kê cộng dồn.

        Raises
        ------
        SolverTimeoutError
            Nếu vượt quá `deadline` trong quá trình giải SAT.
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("EntailmentClassifier.classify_character")

    def classify_all_unresolved(
        self,
        state: PublicKnowledgeState,
        deadline: float | None = None,
    ) -> dict[str, CharacterClassification]:
        """Phân loại toàn bộ các ô chưa lật trên bàn chơi với cùng một cơ sở tri thức CNF.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho toàn bộ lượt phân loại.

        Returns
        -------
        dict[str, CharacterClassification]
            Ánh xạ từng mã ô chưa mở tới kết quả `CharacterClassification` tương ứng.

        Raises
        ------
        SolverTimeoutError
            Nếu vượt quá `deadline`.
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("EntailmentClassifier.classify_all_unresolved")
