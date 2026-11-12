"""
File: semantic_evaluator.py — Lớp SemanticEvaluator (Stateless @staticmethod)

Nhiệm vụ:
- @staticmethod def evaluate(clue: Clue, complete_assignment: Dict[str, VerdictStatus], grid_size: int, ordered_cells: List[str]) -> bool:
    Kiểm tra trực tiếp giá trị đúng/sai của clue trên complete_assignment bằng phép đếm số lượng
    VerdictStatus.CRIMINAL (không gọi ClauseEncoders).
"""
