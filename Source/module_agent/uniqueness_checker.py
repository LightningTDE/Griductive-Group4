"""
File: uniqueness_checker.py — Lớp UniquenessChecker

Nhiệm vụ:
- def __init__(self, encoder: ICNFEncoderModule, solver: IDPLLSolverModule) -> None

- def check_uniqueness(self, audit_data: FullPuzzleAuditData, deadline: Optional[float] = None) -> UniquenessReport:
    Mã hóa toàn bộ clue qua kb = encoder.encode_full_puzzle_clues(...) và gọi res1 = solver.solve(kb.clauses, kb.total_vars, deadline=deadline).
    + Nếu !res1.is_sat -> trả về UniquenessReport(is_unique=False, has_solution=False, ...).
    + Nếu SAT với nghiệm model1, tạo mệnh đề chặn chỉ trên N^2 biến chính:
      blocking_clause = [-v if model1[v] else +v for v in range(1, kb.num_primary_vars + 1)].
    + Giải res2 = solver.solve(kb.clauses + [blocking_clause], kb.total_vars, deadline=deadline).
    + Nếu !res2.is_sat (UNSAT) thì nghiệm là duy nhất (is_unique=True).
    Kiểm chứng lại nghiệm primary_solution trên toàn bộ audit_data.all_clues bằng encoder.evaluate_clue_semantically(...) để gán cờ semantic_verified.
"""
