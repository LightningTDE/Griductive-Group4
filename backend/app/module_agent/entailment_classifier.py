# Phân loại trạng thái logic bắt buộc của các ô bằng phương pháp kiểm tra bác bỏ SAT.

import time

from common.enums import VerdictStatus
from common.exceptions import InvalidClueError, SolverTimeoutError
from common.interfaces import ICNFEncoderModule, IDPLLSolverModule
from common.models import (
    CNFKnowledgeBase,
    CharacterClassification,
    DPLLStats,
    PublicKnowledgeState,
)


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

        Kiểm tra nhất quán cơ sở tri thức (nếu bật), sau đó kiểm tra `SAT(KB ∧ ¬C_i)`
        và `SAT(KB ∧ C_i)` để kết luận `CRIMINAL`, `INNOCENT`, `UNKNOWN` hoặc `INCONSISTENT`.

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
            Mốc thời gian tối đa (`time.perf_counter()`) cho các lệnh gọi bộ giải SAT.

        Returns
        -------
        CharacterClassification
            Kết quả phân loại gồm trạng thái, nhật ký truy vấn SAT và thống kê cộng dồn.

        Raises
        ------
        InvalidClueError
            Nếu `cell_id` không tồn tại trong bàn chơi hoặc ánh xạ biến CNF.
        SolverTimeoutError
            Nếu vượt quá `deadline` trong quá trình giải SAT.
        """
        if deadline is not None and time.perf_counter() > deadline:
            raise SolverTimeoutError(
                f"EntailmentClassifier exceeded deadline before classifying {cell_id}."
            )

        kb = precomputed_kb if precomputed_kb is not None else self.encoder.build_knowledge_base(state)
        if cell_id not in state.cards or cell_id not in kb.char_to_var:
            raise InvalidClueError(f"Unknown cell_id: {cell_id!r}")

        stats = DPLLStats()
        queries_log: list[str] = []

        if check_kb_consistency:
            consistency = self.solver.solve(kb.clauses, kb.total_vars, deadline=deadline)
            stats.merge(consistency.stats)
            queries_log.append(f"SAT(KB)={'SAT' if consistency.is_sat else 'UNSAT'}")
            if not consistency.is_sat:
                return CharacterClassification(
                    cell_id=cell_id,
                    status=VerdictStatus.INCONSISTENT,
                    sat_queries_log=queries_log,
                    stats=stats,
                )

        var_id = kb.char_to_var[cell_id]

        # Truy vấn 1: Giả sử cell_id là INNOCENT (~var_id). Nếu UNSAT -> KB |= C_i (CRIMINAL).
        assume_innocent = self.solver.solve(
            kb.clauses,
            kb.total_vars,
            assumptions=[-var_id],
            deadline=deadline,
        )
        stats.merge(assume_innocent.stats)
        queries_log.append(
            f"SAT(KB & ~{cell_id})={'SAT' if assume_innocent.is_sat else 'UNSAT'}"
        )
        if not assume_innocent.is_sat:
            return CharacterClassification(
                cell_id=cell_id,
                status=VerdictStatus.CRIMINAL,
                sat_queries_log=queries_log,
                stats=stats,
            )

        # Truy vấn 2: Giả sử cell_id là CRIMINAL (+var_id). Nếu UNSAT -> KB |= ~C_i (INNOCENT).
        assume_criminal = self.solver.solve(
            kb.clauses,
            kb.total_vars,
            assumptions=[var_id],
            deadline=deadline,
        )
        stats.merge(assume_criminal.stats)
        queries_log.append(
            f"SAT(KB & +{cell_id})={'SAT' if assume_criminal.is_sat else 'UNSAT'}"
        )
        status = VerdictStatus.INNOCENT if not assume_criminal.is_sat else VerdictStatus.UNKNOWN
        return CharacterClassification(
            cell_id=cell_id,
            status=status,
            sat_queries_log=queries_log,
            stats=stats,
        )

    def classify_all_unresolved(
        self,
        state: PublicKnowledgeState,
        deadline: float | None = None,
    ) -> dict[str, CharacterClassification]:
        """Phân loại toàn bộ các ô chưa lật trên bàn chơi với cùng một cơ sở tri thức CNF.

        Kiểm tra tính nhất quán `SAT(KB)` đúng một lần ở ô đầu tiên theo thứ tự Row-Major.
        Nếu `KB` mâu thuẫn, toàn bộ các ô còn lại đều được gắn `INCONSISTENT` mà không
        tốn thêm truy vấn SAT.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại.
        deadline : float | None, optional, default: None
            Mốc thời gian tối đa cho toàn bộ lượt phân loại.

        Returns
        -------
        dict[str, CharacterClassification]
            Ánh xạ từng mã ô chưa mở theo thứ tự Row-Major tới `CharacterClassification`.

        Raises
        ------
        SolverTimeoutError
            Nếu vượt quá `deadline`.
        """
        unresolved = state.get_unsolved_cells()
        if not unresolved:
            return {}

        if deadline is not None and time.perf_counter() > deadline:
            raise SolverTimeoutError("EntailmentClassifier exceeded deadline before encoding.")

        kb = self.encoder.build_knowledge_base(state)
        results: dict[str, CharacterClassification] = {}

        first_cell = unresolved[0]
        first_res = self.classify_character(
            state,
            first_cell,
            precomputed_kb=kb,
            check_kb_consistency=True,
            deadline=deadline,
        )
        results[first_cell] = first_res

        if first_res.status == VerdictStatus.INCONSISTENT:
            for cid in unresolved[1:]:
                results[cid] = CharacterClassification(
                    cell_id=cid,
                    status=VerdictStatus.INCONSISTENT,
                    sat_queries_log=["SAT(KB)=UNSAT (reused)"],
                    stats=DPLLStats(),
                )
            return results

        for cid in unresolved[1:]:
            results[cid] = self.classify_character(
                state,
                cid,
                precomputed_kb=kb,
                check_kb_consistency=False,
                deadline=deadline,
            )

        return results
