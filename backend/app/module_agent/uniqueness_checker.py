# Kiểm toán tính có nghiệm, tính duy nhất nghiệm và xác minh ngữ nghĩa toàn màn chơi.

import time

from common.enums import VerdictStatus
from common.exceptions import SolverTimeoutError
from common.interfaces import ICNFEncoderModule, IDPLLSolverModule
from common.models import DPLLStats, FullPuzzleAuditData, UniquenessReport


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

    @staticmethod
    def _merge_stats(first: DPLLStats, second: DPLLStats) -> DPLLStats:
        """Cộng dồn thống kê DPLL từ hai lần gọi bộ giải SAT."""
        return DPLLStats(
            sat_calls=first.sat_calls + second.sat_calls,
            propagations=first.propagations + second.propagations,
            decisions=first.decisions + second.decisions,
            backtracks=first.backtracks + second.backtracks,
            runtime_sec=first.runtime_sec + second.runtime_sec
        )

    @staticmethod
    def _model_to_assignment(
        model: dict[int, bool],
        ordered_cells: list[str],
        char_to_var: dict[str, int],
    ) -> dict[str, VerdictStatus]:
        """Ánh xạ nghiệm SAT trên các biến chính sang bản đồ trạng thái từng ô."""
        return {
            cell_id: (
                VerdictStatus.CRIMINAL
                if model.get(char_to_var[cell_id], False)
                else VerdictStatus.INNOCENT
            )
            for cell_id in ordered_cells
        }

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
        """
        if deadline is not None and time.perf_counter() > deadline:
            raise SolverTimeoutError("UniquenessChecker exceeded deadline before encoding.")

        kb = self.encoder.encode_full_puzzle_clues(
            audit_data.grid_size,
            audit_data.ordered_cells,
            audit_data.all_clues,
            audit_data.initial_facts,
            professions=audit_data.professions,
        )

        # Truy vấn SAT lần 1: tìm nghiệm chính
        first_result = self.solver.solve(
            kb.clauses,
            kb.total_vars,
            deadline=deadline,
        )
        if not first_result.is_sat or first_result.model is None:
            return UniquenessReport(
                has_solution=False,
                is_unique=False,
                primary_solution=None,
                alternate_solution=None,
                semantic_verified=False,
                stats=first_result.stats,
            )

        primary_model = first_result.model
        primary_solution = self._model_to_assignment(
            primary_model,
            audit_data.ordered_cells,
            kb.char_to_var,
        )

        # Mệnh đề chặn chỉ trên các biến chính 1..num_primary_vars (loại trừ biến phụ)
        blocking_clause = [
            -var_id if primary_model.get(var_id, False) else var_id
            for var_id in range(1, kb.num_primary_vars + 1)
        ]

        # Truy vấn SAT lần 2: ép tìm nghiệm thay thế khác nghiệm chính ở ít nhất 1 biến chính
        second_result = self.solver.solve(
            kb.clauses + [blocking_clause],
            kb.total_vars,
            deadline=deadline,
        )
        total_stats = self._merge_stats(first_result.stats, second_result.stats)

        is_unique = not second_result.is_sat
        alternative_solution: dict[str, VerdictStatus] | None = None
        if second_result.is_sat and second_result.model is not None:
            alternative_solution = self._model_to_assignment(
                second_result.model,
                audit_data.ordered_cells,
                kb.char_to_var,
            )

        # Xác minh ngữ nghĩa độc lập (không qua CNF) trên toàn bộ manh mối và sự kiện ban đầu
        clues_verified = all(
            self.encoder.evaluate_clue_semantically(
                clue,
                primary_solution,
                audit_data.grid_size,
                audit_data.ordered_cells,
                professions=audit_data.professions,
            )
            for clue in audit_data.all_clues
        )
        facts_verified = all(
            primary_solution.get(cell_id) == expected_verdict
            for cell_id, expected_verdict in audit_data.initial_facts.items()
        )
        semantic_verified = clues_verified and facts_verified

        return UniquenessReport(
            has_solution=True,
            is_unique=is_unique,
            primary_solution=primary_solution,
            alternate_solution=alternative_solution,
            semantic_verified=semantic_verified,
            stats=total_stats,
        )