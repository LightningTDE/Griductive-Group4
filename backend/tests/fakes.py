# Các bản giả lập (Fake/Stub) của interface lõi giúp kiểm thử độc lập từng module không bị chặn chéo.

import time
from typing import Any

from common.enums import ClueType, RegionType, VerdictStatus
from common.exceptions import SolverTimeoutError
from common.interfaces import (
    ICNFEncoderModule,
    IDPLLSolverModule,
    IGameEngine,
    ILogicAgentModule,
)
from common.models import (
    CNFKnowledgeBase,
    CharacterCardPublic,
    CharacterClassification,
    Clue,
    DPLLResult,
    DPLLStats,
    FullPuzzleAuditData,
    HintResponse,
    PublicKnowledgeState,
    UniquenessReport,
    ValidationResponse,
)


class FakeDPLLSolver(IDPLLSolverModule):
    """Bộ giải SAT giả lập đơn giản dùng cho unit test độc lập của `module_agent` và `module_runner`.

    Đánh giá vét cạn trên số biến nhỏ để không phụ thuộc tiến độ cài đặt của `module_dpll`.
    """

    def solve(
        self,
        clauses: list[list[int]],
        num_vars: int,
        assumptions: list[int] | None = None,
        deadline: float | None = None,
    ) -> DPLLResult:
        """Tìm nghiệm thỏa mãn toàn bộ mệnh đề và giả thiết bằng duyệt đầy đủ cho quy mô nhỏ.

        Parameters
        ----------
        clauses : list[list[int]]
            Danh sách mệnh đề CNF cần kiểm tra.
        num_vars : int
            Tổng số biến SAT trong công thức.
        assumptions : list[int] | None, optional, default: None
            Danh sách literal giả thiết cần ép đúng.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa; nếu đã quá hạn sẽ ném `SolverTimeoutError`.

        Returns
        -------
        DPLLResult
            Kết quả thỏa mãn, mô hình đầu tiên tìm thấy (nếu SAT) và thống kê cơ bản.

        Raises
        ------
        SolverTimeoutError
            Nếu `deadline` đã bị vượt quá trước hoặc trong quá trình duyệt.
        """
        t0 = time.perf_counter()
        if deadline is not None and time.perf_counter() > deadline:
            raise SolverTimeoutError("FakeDPLLSolver deadline exceeded")

        working = [list(c) for c in clauses]
        if assumptions:
            for lit in assumptions:
                working.append([lit])

        stats = DPLLStats(sat_calls=1)

        if any(len(c) == 0 for c in working):
            stats.runtime_sec = time.perf_counter() - t0
            return DPLLResult(is_sat=False, model=None, stats=stats)

        for mask in range(1 << num_vars):
            if deadline is not None and time.perf_counter() > deadline:
                raise SolverTimeoutError("FakeDPLLSolver deadline exceeded")
            model = {v: bool((mask >> (v - 1)) & 1) for v in range(1, num_vars + 1)}
            ok = True
            for clause in working:
                if not any((model[abs(lit)] if lit > 0 else not model[abs(lit)]) for lit in clause):
                    ok = False
                    break
            if ok:
                stats.decisions = 1
                stats.runtime_sec = time.perf_counter() - t0
                return DPLLResult(is_sat=True, model=model, stats=stats)

        stats.backtracks = 1
        stats.runtime_sec = time.perf_counter() - t0
        return DPLLResult(is_sat=False, model=None, stats=stats)


class FakeCNFEncoder(ICNFEncoderModule):
    """Bộ mã hóa CNF giả lập hỗ trợ các dạng manh mối cơ bản cho unit test độc lập.

    Hỗ trợ `FACT`, `SAME`, `DIFFERENT`, `EXACTLY` (vùng `EXPLICIT`) và `FLAVOR`
    để `test_agent.py` và `test_runner.py` không bị chặn khi `module_cnf` chưa hoàn tất.
    """

    @staticmethod
    def _encode_clue(clue: Clue, char_to_var: dict[str, int]) -> list[list[int]]:
        """Mã hóa nhanh một manh mối cơ bản thành danh sách mệnh đề CNF.

        Parameters
        ----------
        clue : Clue
            Manh mối cần mã hóa.
        char_to_var : dict[str, int]
            Ánh xạ mã ô sang biến SAT nguyên dương.

        Returns
        -------
        list[list[int]]
            Danh sách mệnh đề CNF tương ứng.
        """
        if clue.clue_type == ClueType.FLAVOR:
            return []
        if clue.clue_type == ClueType.FACT:
            v = char_to_var[clue.target_cells[0]]
            return [[v if clue.fact_status == VerdictStatus.CRIMINAL else -v]]
        if clue.clue_type == ClueType.SAME:
            v1, v2 = char_to_var[clue.target_cells[0]], char_to_var[clue.target_cells[1]]
            return [[-v1, v2], [v1, -v2]]
        if clue.clue_type == ClueType.DIFFERENT:
            v1, v2 = char_to_var[clue.target_cells[0]], char_to_var[clue.target_cells[1]]
            return [[-v1, -v2], [v1, v2]]
        if clue.clue_type == ClueType.EXACTLY and clue.region and clue.region.region_type == RegionType.EXPLICIT:
            cells = clue.region.explicit_cells
            lits = [
                char_to_var[c] if clue.target_trait == VerdictStatus.CRIMINAL else -char_to_var[c]
                for c in cells
            ]
            k = clue.count_k or 0
            # Mã hóa tổng bằng k bằng cách chặn mọi gán không đúng k (quy mô nhỏ).
            clauses: list[list[int]] = []
            m = len(lits)
            for mask in range(1 << m):
                ones = bin(mask).count("1")
                if ones != k:
                    clause = [(-lits[i] if ((mask >> i) & 1) else lits[i]) for i in range(m)]
                    clauses.append(clause)
            return clauses
        raise ValueError(f"Unsupported fake clue type: {clue.clue_type}")

    def build_knowledge_base(self, state: PublicKnowledgeState) -> CNFKnowledgeBase:
        """Xây dựng `CNFKnowledgeBase` từ snapshot công khai bằng bộ mã hóa giả lập.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại.

        Returns
        -------
        CNFKnowledgeBase
            Cơ sở tri thức CNF gồm mệnh đề đơn vị và bảng `clue_clause_map`.
        """
        char_to_var = {cid: i + 1 for i, cid in enumerate(state.ordered_cells)}
        var_to_char = {i + 1: cid for i, cid in enumerate(state.ordered_cells)}
        unit_clauses: list[list[int]] = []
        for cid, status in state.get_proved_verdicts().items():
            v = char_to_var[cid]
            unit_clauses.append([v if status == VerdictStatus.CRIMINAL else -v])

        clue_clause_map: dict[str, list[list[int]]] = {}
        all_clauses: list[list[int]] = [list(c) for c in unit_clauses]
        for clue in state.get_revealed_clues():
            encoded = self._encode_clue(clue, char_to_var)
            clue_clause_map[clue.clue_id] = encoded
            all_clauses.extend(encoded)

        return CNFKnowledgeBase(
            clauses=all_clauses,
            char_to_var=char_to_var,
            var_to_char=var_to_char,
            num_primary_vars=len(state.ordered_cells),
            num_aux_vars=0,
            clue_clause_map=clue_clause_map,
            unit_clauses=unit_clauses,
        )

    def encode_full_puzzle_clues(
        self,
        grid_size: int,
        ordered_cells: list[str],
        all_clues: list[Clue],
        initial_facts: dict[str, VerdictStatus],
        professions: dict[str, str] | None = None,
    ) -> CNFKnowledgeBase:
        """Mã hóa toàn bộ manh mối và sự kiện ban đầu phục vụ kiểm toán giả lập.

        Parameters
        ----------
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        all_clues : list[Clue]
            Toàn bộ manh mối của màn chơi.
        initial_facts : dict[str, VerdictStatus]
            Ánh xạ các ô khởi đầu tới trạng thái gốc.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ nghề nghiệp (không dùng trong bản giả lập tối giản).

        Returns
        -------
        CNFKnowledgeBase
            Cơ sở tri thức CNF đại diện cho toàn màn chơi.
        """
        char_to_var = {cid: i + 1 for i, cid in enumerate(ordered_cells)}
        var_to_char = {i + 1: cid for i, cid in enumerate(ordered_cells)}
        unit_clauses = [
            [char_to_var[cid] if st == VerdictStatus.CRIMINAL else -char_to_var[cid]]
            for cid, st in initial_facts.items()
        ]
        clue_clause_map: dict[str, list[list[int]]] = {}
        clauses = [list(c) for c in unit_clauses]
        for clue in all_clues:
            encoded = self._encode_clue(clue, char_to_var)
            clue_clause_map[clue.clue_id] = encoded
            clauses.extend(encoded)

        return CNFKnowledgeBase(
            clauses=clauses,
            char_to_var=char_to_var,
            var_to_char=var_to_char,
            num_primary_vars=len(ordered_cells),
            num_aux_vars=0,
            clue_clause_map=clue_clause_map,
            unit_clauses=unit_clauses,
        )

    def get_referenced_cells(
        self,
        clue: Clue,
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> list[str]:
        """Trích xuất các ô tham chiếu của manh mối giả lập theo thứ tự `ordered_cells`.

        Parameters
        ----------
        clue : Clue
            Manh mối cần lấy ô tham chiếu.
        grid_size : int
            Kích thước lưới.
        ordered_cells : list[str]
            Danh sách mã ô chuẩn.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ nghề nghiệp.

        Returns
        -------
        list[str]
            Danh sách mã ô được manh mối đề cập.
        """
        refs = set(clue.target_cells)
        if clue.region and clue.region.explicit_cells:
            refs.update(clue.region.explicit_cells)
        return [cid for cid in ordered_cells if cid in refs]

    def evaluate_clue_semantically(
        self,
        clue: Clue,
        complete_assignment: dict[str, VerdictStatus],
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> bool:
        """Đánh giá ngữ nghĩa trực tiếp cho các manh mối giả lập trên phép gán đầy đủ.

        Parameters
        ----------
        clue : Clue
            Manh mối cần kiểm tra.
        complete_assignment : dict[str, VerdictStatus]
            Phép gán đầy đủ trạng thái cho mọi ô.
        grid_size : int
            Kích thước lưới.
        ordered_cells : list[str]
            Danh sách mã ô chuẩn.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ nghề nghiệp.

        Returns
        -------
        bool
            `True` nếu phép gán thỏa mãn manh mối.
        """
        if clue.clue_type == ClueType.FLAVOR:
            return True
        if clue.clue_type == ClueType.FACT:
            return complete_assignment[clue.target_cells[0]] == clue.fact_status
        if clue.clue_type == ClueType.SAME:
            return complete_assignment[clue.target_cells[0]] == complete_assignment[clue.target_cells[1]]
        if clue.clue_type == ClueType.DIFFERENT:
            return complete_assignment[clue.target_cells[0]] != complete_assignment[clue.target_cells[1]]
        if clue.clue_type == ClueType.EXACTLY and clue.region and clue.region.explicit_cells:
            cnt = sum(
                1 for c in clue.region.explicit_cells if complete_assignment[c] == clue.target_trait
            )
            return cnt == (clue.count_k or 0)
        return False


class FakeGameEngine(IGameEngine):
    """Engine giả lập tối giản phục vụ unit test độc lập cho `module_runner`.

    Parameters
    ----------
    puzzle_id : str
        Mã định danh màn chơi.
    ordered_cells : list[str]
        Danh sách mã ô Row-Major.
    solutions : dict[str, VerdictStatus]
        Đáp án ẩn cho từng ô.
    clues : dict[str, Clue | None]
        Manh mối ẩn gắn với từng ô.
    initial_revealed : list[str]
        Danh sách mã ô mở sẵn ban đầu.
    """

    def __init__(
        self,
        puzzle_id: str,
        ordered_cells: list[str],
        solutions: dict[str, VerdictStatus],
        clues: dict[str, Clue | None],
        initial_revealed: list[str],
    ) -> None:
        self._puzzle_id = puzzle_id
        self._ordered_cells = list(ordered_cells)
        self._solutions = dict(solutions)
        self._clues = dict(clues)
        self._initial = set(initial_revealed)
        self._revealed = set(initial_revealed)

    def load_from_dict(self, data: dict[str, Any]) -> None:
        # Không sử dụng trong bản giả lập bộ nhớ.
        pass

    def load_puzzle(self, filepath: str) -> None:
        # Không sử dụng trong bản giả lập bộ nhớ.
        pass

    def restart(self) -> None:
        # Khôi phục danh sách ô đã mở về trạng thái ban đầu.
        self._revealed = set(self._initial)

    def get_public_state(self) -> PublicKnowledgeState:
        """Trả về snapshot công khai ẩn toàn bộ thông tin các ô chưa lật.

        Returns
        -------
        PublicKnowledgeState
            Trạng thái công khai hiện tại.
        """
        cards: dict[str, CharacterCardPublic] = {}
        for cid in self._ordered_cells:
            is_rev = cid in self._revealed
            cards[cid] = CharacterCardPublic(
                cell_id=cid,
                name=f"P_{cid}",
                profession="Cook",
                is_revealed=is_rev,
                known_status=self._solutions[cid] if is_rev else None,
                revealed_clue=self._clues.get(cid) if is_rev else None,
            )
        return PublicKnowledgeState(
            puzzle_id=self._puzzle_id,
            grid_size=len(self._ordered_cells),
            ordered_cells=list(self._ordered_cells),
            cards=cards,
            grid_width=len(self._ordered_cells),
            grid_height=1,
        )

    def is_solved(self) -> bool:
        # Trả về True khi mọi ô đều đã được lật.
        return len(self._revealed) == len(self._ordered_cells)

    def apply_forced_verdict(self, cell_id: str, verdict: VerdictStatus) -> Clue | None:
        # Lật ô chỉ định và trả về manh mối mới mở.
        self._revealed.add(cell_id)
        return self._clues.get(cell_id)

    def export_full_puzzle_for_audit(self) -> FullPuzzleAuditData:
        # Xuất toàn bộ dữ liệu màn chơi giả lập cho bước kiểm toán.
        return FullPuzzleAuditData(
            puzzle_id=self._puzzle_id,
            grid_size=len(self._ordered_cells),
            ordered_cells=list(self._ordered_cells),
            initial_facts={cid: self._solutions[cid] for cid in self._initial},
            all_clues=[c for c in self._clues.values() if c is not None],
            grid_width=len(self._ordered_cells),
            grid_height=1,
        )

    def export_raw_puzzle_dict(self) -> dict[str, Any]:
        # Trả về từ điển mô tả tối giản của màn chơi giả lập.
        return {"puzzle_id": self._puzzle_id}


class FakeLogicAgent(ILogicAgentModule):
    """Logic Agent giả lập có thể lập trình kịch bản phân loại cho unit test `module_runner`.

    Parameters
    ----------
    scripted_statuses : dict[str, VerdictStatus] | None, optional, default: None
        Ánh xạ mã ô tới trạng thái trả về khi phân loại.
    raise_timeout : bool, optional, default: False
        Nếu `True`, ném `SolverTimeoutError` ngay khi gọi `classify_character`.
    unique_flag : bool, optional, default: True
        Giá trị `is_unique` trả về trong `check_uniqueness`.
    """

    def __init__(
        self,
        scripted_statuses: dict[str, VerdictStatus] | None = None,
        raise_timeout: bool = False,
        unique_flag: bool = True,
    ) -> None:
        self._scripted = dict(scripted_statuses or {})
        self._raise_timeout = raise_timeout
        self._unique_flag = unique_flag

    def classify_character(
        self,
        state: PublicKnowledgeState,
        cell_id: str,
        precomputed_kb: CNFKnowledgeBase | None = None,
        check_kb_consistency: bool = True,
        deadline: float | None = None,
    ) -> CharacterClassification:
        # Trả về trạng thái phân loại theo kịch bản hoặc ném lỗi hết hạn nếu cấu hình.
        if self._raise_timeout:
            raise SolverTimeoutError("FakeLogicAgent timeout")
        status = self._scripted.get(cell_id, VerdictStatus.UNKNOWN)
        return CharacterClassification(
            cell_id=cell_id,
            status=status,
            sat_queries_log=[f"fake_query({cell_id}) -> {status.value}"],
            stats=DPLLStats(sat_calls=2, decisions=1, propagations=3, backtracks=0, runtime_sec=0.001),
        )

    def classify_all_unresolved(
        self, state: PublicKnowledgeState, deadline: float | None = None
    ) -> dict[str, CharacterClassification]:
        # Phân loại toàn bộ các ô chưa mở theo kịch bản.
        return {
            cid: self.classify_character(state, cid, deadline=deadline)
            for cid in state.get_unsolved_cells()
        }

    def validate_player_move(
        self, state: PublicKnowledgeState, cell_id: str, proposed_verdict: VerdictStatus
    ) -> ValidationResponse:
        # Không sử dụng trong unit test của runner.
        raise NotImplementedError("FakeLogicAgent.validate_player_move")

    def get_hint(self, state: PublicKnowledgeState) -> HintResponse:
        # Không sử dụng trong unit test của runner.
        return HintResponse(has_hint=False)

    def check_uniqueness(
        self, audit_data: FullPuzzleAuditData, deadline: float | None = None
    ) -> UniquenessReport:
        # Trả về báo cáo duy nhất nghiệm theo cấu hình `unique_flag`.
        return UniquenessReport(
            is_unique=self._unique_flag,
            has_solution=True,
            primary_solution=None,
            alternate_solution=None,
            semantic_verified=True,
            stats=DPLLStats(sat_calls=2, decisions=1, propagations=2, backtracks=0, runtime_sec=0.001),
        )
