"""
File: clause_reducer.py — Lớp ClauseReducer (Stateless @staticmethod)

Nhiệm vụ:
- @staticmethod def apply_literal(clauses: List[List[int]], lit: int) -> Optional[List[List[int]]]:
    Xóa các mệnh đề chứa lit, loại bỏ -lit khỏi các mệnh đề còn lại.
    Nếu xuất hiện mệnh đề rỗng [] thì trả về None (Conflict).
"""
