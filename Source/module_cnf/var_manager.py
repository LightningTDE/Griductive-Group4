"""
File: var_manager.py — Lớp VariableManager

Nhiệm vụ:
- def __init__(self, ordered_cells: List[str]) -> None:
    Ánh xạ tất định ordered_cells[i] <-> biến nguyên i + 1.
    Khởi tạo bộ đếm biến phụ _next_aux = len(ordered_cells) + 1.

- def get_var(self, cell_id: str) -> int:
    Trả về biến nguyên dương của cell_id (nếu không tồn tại ném InvalidClueError).

- def get_literal(self, cell_id: str, is_criminal: bool) -> int:
    Trả về +v nếu is_criminal=True, -v nếu False.

- def allocate_aux_var(self) -> int:
    Cấp phát và trả về 1 biến phụ trợ mới, tăng _next_aux thêm 1.
"""
