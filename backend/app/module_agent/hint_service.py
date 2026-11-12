"""
File: hint_service.py — Lớp HintService

Nhiệm vụ:
- def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule, classifier: EntailmentClassifier) -> None

- def get_hint(self, state: PublicKnowledgeState) -> HintResponse:
    Dựng kb = encoder.build_knowledge_base(state).
    Duyệt state.get_unsolved_cells() theo thứ tự Row-Major, tìm ô đầu tiên target_cell có trạng thái ép buộc CRIMINAL hoặc INNOCENT (giả sử ứng với literal forced_lit).
    Nếu không có ô nào, trả về HintResponse(has_hint=False).

    Tìm tập clue tối thiểu bằng thuật toán xóa dần (Deletion-based MUS):
    + Khởi tạo kept_clue_ids = [c.clue_id for c in state.get_revealed_clues()].
    + Duyệt từng cid trong bản sao của kept_clue_ids: tạo tập mệnh đề thử nghiệm gồm kb.unit_clauses + các mệnh đề trong kb.clue_clause_map[k] với mọi k in kept_clue_ids if k != cid.
    + Giải với assumptions=[-forced_lit].
    + Nếu kết quả vẫn là UNSAT (không cần cid vẫn chứng minh được) -> xóa cid khỏi kept_clue_ids.
    + Nếu kết quả chuyển sang SAT -> giữ cid lại.
    Tập hợp các ô tham chiếu của kept_clue_ids qua encoder.get_referenced_cells(...) và trả về HintResponse.
"""
