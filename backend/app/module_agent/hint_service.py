# Tìm ô suy luận được tiếp theo và rút gọn tập manh mối chứng minh tối thiểu (Deletion MUS).

from common.enums import ClueType, VerdictStatus
from common.interfaces import ICNFEncoderModule, IDPLLSolverModule
from common.models import DPLLStats, HintResponse, PublicKnowledgeState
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

        Loại bỏ các manh mối `FLAVOR`, áp dụng thuật toán Deletion-based MUS để thu
        `supporting_clue_ids` và tổng hợp danh sách `referenced_cells` theo đúng thứ tự Row-Major.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.

        Returns
        -------
        HintResponse
            Kết quả gợi ý gồm ô mục tiêu, trạng thái suy luận, tập manh mối tối thiểu và thống kê DPLL.
        """
        unsolved = state.get_unsolved_cells()
        if not unsolved:
            return HintResponse(has_hint=False, stats=DPLLStats())

        kb = self.encoder.build_knowledge_base(state)
        total_stats = DPLLStats()

        target_cell: str | None = None
        inferred_status: VerdictStatus | None = None

        for idx, cid in enumerate(unsolved):
            cls_res = self.classifier.classify_character(
                state,
                cid,
                precomputed_kb=kb,
                check_kb_consistency=(idx == 0),
            )
            total_stats.merge(cls_res.stats)

            if cls_res.status == VerdictStatus.INCONSISTENT:
                return HintResponse(has_hint=False, stats=total_stats)

            if cls_res.status in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT):
                target_cell = cid
                inferred_status = cls_res.status
                break

        if target_cell is None or inferred_status is None:
            return HintResponse(has_hint=False, stats=total_stats)

        var_id = kb.char_to_var[target_cell]
        forced_lit = var_id if inferred_status == VerdictStatus.CRIMINAL else -var_id

        # Lọc bỏ FLAVOR clues (không mang ràng buộc logic) trước khi chạy Deletion-based MUS.
        revealed_by_id = {
            clue.clue_id: clue
            for clue in state.get_revealed_clues()
            if clue.clue_type != ClueType.FLAVOR
        }
        kept_clue_ids = list(revealed_by_id.keys())

        for candidate_id in list(kept_clue_ids):
            trial_ids = [cid for cid in kept_clue_ids if cid != candidate_id]
            trial_clauses = [list(clause) for clause in kb.unit_clauses]
            for cid in trial_ids:
                trial_clauses.extend(kb.clue_clause_map.get(cid, []))

            trial_res = self.solver.solve(
                trial_clauses,
                kb.total_vars,
                assumptions=[-forced_lit],
            )
            total_stats.merge(trial_res.stats)
            if not trial_res.is_sat:
                kept_clue_ids.remove(candidate_id)

        professions = {cid: state.cards[cid].profession for cid in state.ordered_cells}
        referenced_set: set[str] = set()
        for cid in kept_clue_ids:
            referenced_set.update(
                self.encoder.get_referenced_cells(
                    revealed_by_id[cid],
                    state.grid_size,
                    state.ordered_cells,
                    professions,
                )
            )
        referenced_cells = [cid for cid in state.ordered_cells if cid in referenced_set]

        return HintResponse(
            has_hint=True,
            target_cell=target_cell,
            inferred_status=inferred_status,
            supporting_clue_ids=kept_clue_ids,
            referenced_cells=referenced_cells,
            stats=total_stats,
        )
