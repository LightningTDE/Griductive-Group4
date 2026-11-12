"""
File: propagator.py — Lớp UnitPropagator (Stateless @staticmethod)

Nhiệm vụ:
- @staticmethod def propagate(clauses: List[List[int]], assignment: Dict[int, bool], stats: DPLLStats) -> Tuple[Optional[List[List[int]]], Dict[int, bool]]:
    Lặp tìm mệnh đề có độ dài bằng 1 ([unit_lit]).
    Nếu biến abs(unit_lit) chưa có trong assignment, gán giá trị tương ứng và tăng stats.propagations += 1.
    Gọi ClauseReducer.apply_literal. Nếu trả về None, dừng ngay và trả về (None, assignment).
"""
