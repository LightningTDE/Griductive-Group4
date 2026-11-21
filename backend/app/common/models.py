# Định nghĩa các mô hình dữ liệu trao đổi giữa các tầng engine, CNF, DPLL, agent và runner.

from dataclasses import dataclass, field
from common.enums import (
    ClueType,
    CompareOperator,
    LoopTerminalState,
    MoveValidationResult,
    RegionType,
    VerdictStatus,
)


@dataclass(frozen=True)
class RegionSpec:
    """Đặc tả bất biến mô tả một vùng tập hợp các ô trên lưới.

    Attributes
    ----------
    region_type : RegionType
        Loại vùng cần phân giải.
    row_index : int | None, optional, default: None
        Chỉ số hàng đánh số từ 1 cho loại `ROW`.
    col_letter : str | None, optional, default: None
        Ký tự cột (`"A"`..`"Z"`) cho loại `COL`.
    center_cell : str | None, optional, default: None
        Mã ô tâm cho `NEIGHBORS`, `COMMON_NEIGHBORS`, `BETWEEN` hoặc `DIRECTION`.
    second_cell : str | None, optional, default: None
        Mã ô thứ hai cho `COMMON_NEIGHBORS` hoặc `BETWEEN`.
    explicit_cells : list[str], optional, default: []
        Danh sách mã ô tường minh cho `EXPLICIT` hoặc bổ trợ cho `PROFESSION`.
    profession : str | None, optional, default: None
        Tên nghề nghiệp cần lọc cho loại `PROFESSION`.
    direction : str | None, optional, default: None
        Hướng chiếu (`"above"`, `"below"`, `"left"`, `"right"`) cho loại `DIRECTION`.
    """

    region_type: RegionType
    row_index: int | None = None          # 1..H (1-indexed) cho ROW
    col_letter: str | None = None         # "A".."Z" cho COL
    center_cell: str | None = None        # Mã ô cho NEIGHBORS / COMMON_NEIGHBORS / BETWEEN / DIRECTION
    second_cell: str | None = None        # Mã ô thứ 2 cho COMMON_NEIGHBORS / BETWEEN
    explicit_cells: list[str] = field(default_factory=list)
    profession: str | None = None         # Tên nghề cho PROFESSION
    direction: str | None = None          # "above"|"below"|"left"|"right" cho DIRECTION


@dataclass(frozen=True)
class Clue:
    """Đặc tả bất biến của một manh mối logic gắn với một nhân vật.

    Attributes
    ----------
    clue_id : str
        Mã định danh duy nhất của manh mối.
    owner_cell : str
        Mã ô sở hữu manh mối này.
    clue_type : ClueType
        Loại ràng buộc logic của manh mối.
    region : RegionSpec | None, optional, default: None
        Vùng chính mà manh mối áp dụng.
    secondary_region : RegionSpec | None, optional, default: None
        Vùng phụ dùng cho các manh mối so sánh hai vùng.
    target_cells : list[str], optional, default: []
        Danh sách ô đích trực tiếp cho `FACT`, `SAME`, `DIFFERENT`, `IS_ONE_OF`, `SHARE_COUNT`.
    count_k : int | None, optional, default: None
        Ngưỡng số lượng cho các ràng buộc đếm.
    fact_status : VerdictStatus | None, optional, default: None
        Trạng thái khẳng định cho manh mối loại `FACT`.
    parity_val : int | None, optional, default: None
        Giá trị chẵn (`0`) hoặc lẻ (`1`) cho manh mối loại `PARITY`.
    compare_op : CompareOperator | None, optional, default: None
        Toán tử so sánh cho manh mối loại `COMPARE_REGION`.
    target_trait : VerdictStatus, optional, default: VerdictStatus.CRIMINAL
        Thuộc tính mục tiêu được đếm hoặc ràng buộc (`CRIMINAL` hoặc `INNOCENT`).
    subset_groups : list[list[str]], optional, default: []
        Danh sách các nhóm mã ô dùng cho manh mối loại `EXACTLY_ONE_GROUP`.
    display_text : str, optional, default: ""
        Nội dung văn bản hiển thị của manh mối trên giao diện.
    """

    clue_id: str
    owner_cell: str
    clue_type: ClueType
    region: RegionSpec | None = None
    secondary_region: RegionSpec | None = None
    target_cells: list[str] = field(default_factory=list)
    count_k: int | None = None
    fact_status: VerdictStatus | None = None
    parity_val: int | None = None
    compare_op: CompareOperator | None = None
    target_trait: VerdictStatus = VerdictStatus.CRIMINAL
    subset_groups: list[list[str]] = field(default_factory=list)
    display_text: str = ""


@dataclass(frozen=True)
class CharacterCardPublic:
    """Thông tin công khai của một thẻ nhân vật trên bàn chơi.

    Attributes
    ----------
    cell_id : str
        Mã tọa độ ô trên lưới (ví dụ `"A1"`).
    name : str
        Tên hiển thị của nhân vật.
    profession : str
        Nghề nghiệp công khai của nhân vật.
    is_revealed : bool
        Cờ cho biết ô đã được lật hay chưa.
    known_status : VerdictStatus | None, optional, default: None
        Trạng thái đã biết khi ô đã lật; luôn là `None` nếu chưa lật.
    revealed_clue : Clue | None, optional, default: None
        Manh mối đã lộ diện khi ô đã lật; luôn là `None` nếu chưa lật.
    """

    cell_id: str
    name: str
    profession: str
    is_revealed: bool
    known_status: VerdictStatus | None = None
    revealed_clue: Clue | None = None


@dataclass(frozen=True)
class PublicKnowledgeState:
    """Snapshot bất biến toàn bộ tri thức công khai tại một thời điểm của màn chơi.

    Attributes
    ----------
    puzzle_id : str
        Mã định danh của màn chơi.
    grid_size : int
        Kích thước chuẩn của lưới.
    ordered_cells : list[str]
        Danh sách toàn bộ mã ô theo thứ tự Row-Major.
    cards : dict[str, CharacterCardPublic]
        Ánh xạ từ mã ô tới thẻ nhân vật công khai.
    grid_width : int | None, optional, default: None
        Số cột thực tế của lưới.
    grid_height : int | None, optional, default: None
        Số hàng thực tế của lưới.
    """

    puzzle_id: str
    grid_size: int
    ordered_cells: list[str]
    cards: dict[str, CharacterCardPublic]
    grid_width: int | None = None
    grid_height: int | None = None

    def get_proved_verdicts(self) -> dict[str, VerdictStatus]:
        """Trả về ánh xạ các ô đã lật tới phán quyết xác định của chúng.

        Returns
        -------
        dict[str, VerdictStatus]
            Từ điển gồm các ô đã lật mang trạng thái `CRIMINAL` hoặc `INNOCENT`.
        """
        return {
            cid: self.cards[cid].known_status
            for cid in self.ordered_cells
            if self.cards[cid].is_revealed
            and self.cards[cid].known_status in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT)
        }

    def get_revealed_clues(self) -> list[Clue]:
        """Trả về danh sách các manh mối đã được mở theo thứ tự `ordered_cells`.

        Returns
        -------
        list[Clue]
            Danh sách các đối tượng `Clue` thuộc những ô đã lật.
        """
        return [
            self.cards[cid].revealed_clue
            for cid in self.ordered_cells
            if self.cards[cid].is_revealed and self.cards[cid].revealed_clue is not None
        ]

    def get_unsolved_cells(self) -> list[str]:
        """Trả về danh sách các mã ô chưa được lật theo thứ tự `ordered_cells`.

        Returns
        -------
        list[str]
            Danh sách mã ô có `is_revealed == False`.
        """
        return [cid for cid in self.ordered_cells if not self.cards[cid].is_revealed]


@dataclass
class CNFKnowledgeBase:
    """Cơ sở tri thức dạng chuẩn hội (CNF) cùng bảng ánh xạ biến SAT.

    Attributes
    ----------
    clauses : list[list[int]]
        Toàn bộ danh sách mệnh đề CNF (gồm mệnh đề đơn vị và mệnh đề manh mối).
    char_to_var : dict[str, int]
        Ánh xạ từ mã ô sang chỉ số biến SAT chính (`1..N`).
    var_to_char : dict[int, str]
        Ánh xạ ngược từ chỉ số biến SAT chính sang mã ô.
    num_primary_vars : int
        Số lượng biến chính ứng với các ô trên lưới.
    num_aux_vars : int
        Số lượng biến phụ Tseitin được cấp phát thêm.
    clue_clause_map : dict[str, list[list[int]]], optional, default: {}
        Ánh xạ từ `clue_id` tới danh sách mệnh đề CNF tương ứng của manh mối đó.
    unit_clauses : list[list[int]], optional, default: []
        Danh sách mệnh đề đơn vị biểu diễn các sự kiện đã biết chắc.
    """

    clauses: list[list[int]]
    char_to_var: dict[str, int]
    var_to_char: dict[int, str]
    num_primary_vars: int
    num_aux_vars: int
    clue_clause_map: dict[str, list[list[int]]] = field(default_factory=dict)
    unit_clauses: list[list[int]] = field(default_factory=list)

    @property
    def total_vars(self) -> int:
        """Tổng số biến SAT trong cơ sở tri thức.

        Returns
        -------
        int
            Tổng của `num_primary_vars` và `num_aux_vars`.
        """
        return self.num_primary_vars + self.num_aux_vars

    @property
    def num_clauses(self) -> int:
        """Tổng số mệnh đề CNF hiện có trong cơ sở tri thức.

        Returns
        -------
        int
            Độ dài của danh sách `clauses`.
        """
        return len(self.clauses)


@dataclass
class DPLLStats:
    """Thống kê hiệu năng tích lũy của bộ giải DPLL SAT.

    Attributes
    ----------
    sat_calls : int, optional, default: 0
        Tổng số lần gọi bộ giải SAT.
    decisions : int, optional, default: 0
        Tổng số bước chọn biến phân nhánh.
    propagations : int, optional, default: 0
        Tổng số bước lan truyền mệnh đề đơn vị.
    backtracks : int, optional, default: 0
        Tổng số lần quay lui khi gặp mâu thuẫn.
    runtime_sec : float, optional, default: 0.0
        Tổng thời gian thực thi tính bằng giây.
    """

    sat_calls: int = 0
    decisions: int = 0
    propagations: int = 0
    backtracks: int = 0
    runtime_sec: float = 0.0

    def merge(self, other: "DPLLStats") -> None:
        """Cộng dồn trực tiếp các chỉ số thống kê từ một đối tượng `DPLLStats` khác.

        Parameters
        ----------
        other : DPLLStats
            Đối tượng thống kê cần gộp vào đối tượng hiện tại.

        Returns
        -------
        None
            Cập nhật trực tiếp các thuộc tính thống kê tại chỗ.
        """
        self.sat_calls += other.sat_calls
        self.decisions += other.decisions
        self.propagations += other.propagations
        self.backtracks += other.backtracks
        self.runtime_sec += other.runtime_sec

    def __add__(self, other: "DPLLStats") -> "DPLLStats":
        """Tạo đối tượng `DPLLStats` mới là tổng hai bộ chỉ số thống kê.

        Parameters
        ----------
        other : DPLLStats
            Đối tượng thống kê cần cộng thêm.

        Returns
        -------
        DPLLStats
            Đối tượng mới chứa tổng từng trường chỉ số.
        """
        return DPLLStats(
            sat_calls=self.sat_calls + other.sat_calls,
            decisions=self.decisions + other.decisions,
            propagations=self.propagations + other.propagations,
            backtracks=self.backtracks + other.backtracks,
            runtime_sec=self.runtime_sec + other.runtime_sec,
        )


@dataclass
class DPLLResult:
    """Kết quả trả về từ một lần gọi bộ giải DPLL SAT.

    Attributes
    ----------
    is_sat : bool
        `True` nếu công thức CNF thỏa mãn được, `False` nếu vô nghiệm.
    model : dict[int, bool] | None
        Phép gán chân trị cho các biến `1..num_vars` khi thỏa mãn, hoặc `None` nếu vô nghiệm.
    stats : DPLLStats
        Thống kê chi phí giải của lần gọi này.
    """

    is_sat: bool
    model: dict[int, bool] | None
    stats: DPLLStats


@dataclass
class CharacterClassification:
    """Kết quả phân loại hệ quả logic cho một ô nhân vật.

    Attributes
    ----------
    cell_id : str
        Mã ô được phân loại.
    status : VerdictStatus
        Trạng thái kết luận (`CRIMINAL`, `INNOCENT`, `UNKNOWN` hoặc `INCONSISTENT`).
    sat_queries_log : list[str]
        Nhật ký mô tả các truy vấn SAT đã thực hiện.
    stats : DPLLStats
        Tổng hợp thống kê DPLL cho quá trình phân loại ô này.
    """

    cell_id: str
    status: VerdictStatus
    sat_queries_log: list[str]
    stats: DPLLStats


@dataclass
class ValidationResponse:
    """Kết quả kiểm chứng một nước đi phán quyết từ người chơi.

    Attributes
    ----------
    result : MoveValidationResult
        Phân loại kết quả kiểm chứng nước đi.
    forced_status : VerdictStatus
        Trạng thái logic thực sự suy ra được từ tri thức hiện tại.
    message : str
        Thông điệp giải thích ngắn gọn cho người chơi.
    stats : DPLLStats
        Thống kê DPLL phát sinh trong quá trình kiểm chứng.
    """

    result: MoveValidationResult
    forced_status: VerdictStatus
    message: str
    stats: DPLLStats


@dataclass
class HintResponse:
    """Phản hồi gợi ý nước đi kế tiếp cùng tập manh mối chứng minh tối thiểu.

    Attributes
    ----------
    has_hint : bool
        `True` nếu tìm được ít nhất một ô có thể suy luận chắc chắn.
    target_cell : str | None, optional, default: None
        Mã ô được gợi ý phán quyết.
    inferred_status : VerdictStatus | None, optional, default: None
        Trạng thái suy luận chắc chắn của ô gợi ý.
    supporting_clue_ids : list[str], optional, default: []
        Tập tối thiểu các mã manh mối đủ để chứng minh phán quyết.
    referenced_cells : list[str], optional, default: []
        Các mã ô liên quan cần làm nổi bật trên giao diện.
    stats : DPLLStats, optional, default: DPLLStats()
        Tổng thống kê DPLL cho thao tác tìm và rút gọn gợi ý.
    """

    has_hint: bool
    target_cell: str | None = None
    inferred_status: VerdictStatus | None = None
    supporting_clue_ids: list[str] = field(default_factory=list)
    referenced_cells: list[str] = field(default_factory=list)
    stats: DPLLStats = field(default_factory=DPLLStats)


@dataclass
class DeductionTraceStep:
    """Bản ghi vết cho một bước trong vòng lặp tự động suy luận.

    Attributes
    ----------
    step_number : int
        Số thứ tự bước suy luận (bắt đầu từ 1).
    active_clue_ids : list[str]
        Danh sách mã manh mối đang mở tại thời điểm thực hiện bước.
    target_cell : str
        Mã ô vừa được suy luận và lật ở bước này.
    sat_queries : list[str]
        Nhật ký các truy vấn SAT dùng để chứng minh ô mục tiêu.
    verdict : VerdictStatus
        Phán quyết bắt buộc đã áp dụng cho ô mục tiêu.
    newly_revealed_clue_id : str | None
        Mã manh mối mới được hé lộ sau khi lật ô, hoặc `None` nếu không có.
    step_stats : DPLLStats
        Thống kê DPLL tích lũy riêng trong bước này.
    """

    step_number: int
    active_clue_ids: list[str]
    target_cell: str
    sat_queries: list[str]
    verdict: VerdictStatus
    newly_revealed_clue_id: str | None
    step_stats: DPLLStats


@dataclass
class UniquenessReport:
    """Báo cáo kết quả kiểm toán tính duy nhất nghiệm toàn màn chơi.

    Attributes
    ----------
    is_unique : bool
        `True` nếu màn chơi có đúng một nghiệm hợp lệ duy nhất.
    has_solution : bool
        `True` nếu tìm được ít nhất một nghiệm thỏa mãn toàn bộ manh mối.
    primary_solution : dict[str, VerdictStatus] | None
        Nghiệm hợp lệ đầu tiên tìm được ánh xạ từng mã ô tới trạng thái.
    alternate_solution : dict[str, VerdictStatus] | None
        Nghiệm thứ hai khác nghiệm chính nếu màn chơi có nhiều nghiệm.
    semantic_verified : bool
        `True` nếu nghiệm chính vượt qua kiểm tra ngữ nghĩa độc lập trên mọi manh mối.
    stats : DPLLStats
        Tổng thống kê DPLL của quá trình kiểm toán.
    """

    is_unique: bool
    has_solution: bool
    primary_solution: dict[str, VerdictStatus] | None
    alternate_solution: dict[str, VerdictStatus] | None
    semantic_verified: bool
    stats: DPLLStats


@dataclass
class FullPuzzleAuditData:
    """Dữ liệu toàn cục của màn chơi phục vụ kiểm toán nghiệm duy nhất.

    Attributes
    ----------
    puzzle_id : str
        Mã định danh của màn chơi.
    grid_size : int
        Kích thước chuẩn của lưới.
    ordered_cells : list[str]
        Danh sách mã ô theo thứ tự Row-Major.
    initial_facts : dict[str, VerdictStatus]
        Các ô mở sẵn ban đầu và trạng thái gốc của chúng.
    all_clues : list[Clue]
        Toàn bộ danh sách manh mối của tất cả các ô trong màn chơi.
    grid_width : int | None, optional, default: None
        Số cột thực tế của lưới.
    grid_height : int | None, optional, default: None
        Số hàng thực tế của lưới.
    professions : dict[str, str], optional, default: {}
        Ánh xạ mã ô tới nghề nghiệp của nhân vật.
    """

    puzzle_id: str
    grid_size: int
    ordered_cells: list[str]
    initial_facts: dict[str, VerdictStatus]
    all_clues: list[Clue]
    grid_width: int | None = None
    grid_height: int | None = None
    professions: dict[str, str] = field(default_factory=dict)


@dataclass
class ExperimentRow:
    """Một dòng kết quả tổng hợp khi đánh giá thực nghiệm trên một màn chơi.

    Attributes
    ----------
    puzzle_id : str
        Mã định danh của màn chơi được đánh giá.
    grid_size : int
        Kích thước chuẩn của lưới màn chơi.
    terminal_state : LoopTerminalState
        Trạng thái kết thúc của vòng lặp suy luận.
    is_unique_puzzle : bool
        Cờ cho biết màn chơi có nghiệm duy nhất hay không.
    num_primary_vars : int
        Số lượng biến SAT chính trong cơ sở tri thức cuối.
    num_aux_vars : int
        Số lượng biến phụ Tseitin trong cơ sở tri thức cuối.
    num_clauses_final : int
        Tổng số mệnh đề CNF ở trạng thái kết thúc.
    num_deduction_steps : int
        Tổng số bước suy luận đã thực hiện.
    sat_calls : int
        Tổng số lần gọi bộ giải SAT.
    decisions : int
        Tổng số bước chọn biến phân nhánh.
    propagations : int
        Tổng số bước lan truyền mệnh đề đơn vị.
    backtracks : int
        Tổng số lần quay lui.
    total_runtime_sec : float
        Tổng thời gian chạy tính bằng giây.
    """

    puzzle_id: str
    grid_size: int
    terminal_state: LoopTerminalState
    is_unique_puzzle: bool
    num_primary_vars: int
    num_aux_vars: int
    num_clauses_final: int
    num_deduction_steps: int
    sat_calls: int
    decisions: int
    propagations: int
    backtracks: int
    total_runtime_sec: float
