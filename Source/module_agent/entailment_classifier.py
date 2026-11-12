"""
File: entailment_classifier.py — Lớp EntailmentClassifier

Nhiệm vụ:
- def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None

- def classify_character(self, state: PublicKnowledgeState, cell_id: str, precomputed_kb: Optional[CNFKnowledgeBase] = None, check_kb_consistency: bool = True, deadline: Optional[float] = None) -> CharacterClassification:
    Sử dụng precomputed_kb (hoặc gọi encoder.build_knowledge_base(state) nếu None).
    Nếu check_kb_consistency=True: gọi solver.solve(kb.clauses, kb.total_vars, deadline=deadline). Nếu !is_sat, trả về VerdictStatus.INCONSISTENT.
    Lấy biến v_i = kb.char_to_var[cell_id]:
    + Truy vấn 1: gọi solver.solve(kb.clauses, kb.total_vars, assumptions=[-v_i], deadline=deadline). Nếu !is_sat (UNSAT) -> trả về VerdictStatus.CRIMINAL.
    + Truy vấn 2: gọi solver.solve(kb.clauses, kb.total_vars, assumptions=[+v_i], deadline=deadline). Nếu !is_sat (UNSAT) -> trả về VerdictStatus.INNOCENT.
    + Nếu cả 2 đều SAT -> trả về VerdictStatus.UNKNOWN.
    Cộng dồn mọi thống kê vào CharacterClassification.stats.

- def classify_all_unresolved(self, state: PublicKnowledgeState, deadline: Optional[float] = None) -> Dict[str, CharacterClassification]:
    Xây dựng kb 1 lần. Kiểm tra tính nhất quán ở ô đầu tiên (check_kb_consistency=True) và truyền check_kb_consistency=False cho các ô tiếp theo theo thứ tự Row-Major.
"""
