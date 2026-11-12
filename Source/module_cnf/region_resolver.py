"""
File: region_resolver.py — Lớp RegionResolver (Stateless @staticmethod)

Nhiệm vụ:
- @staticmethod def resolve(region: RegionSpec, grid_size: int, ordered_cells: List[str]) -> List[str]:
    Kiểm tra tọa độ hợp lệ (1 <= row_index <= grid_size, col_letter hợp lệ, các mã ô nằm trong ordered_cells; nếu sai ném InvalidClueError).
    Trả về danh sách mã ô theo đúng thứ tự Row-Major cho 6 loại vùng:
    1. ROW: Các ô trên cùng hàng row_index.
    2. COL: Các ô trên cùng cột col_letter.
    3. NEIGHBORS: Tối đa 8 ô xung quanh center_cell (không tính center_cell).
    4. EXPLICIT: Danh sách các ô trong explicit_cells.
    5. COMMON_NEIGHBORS: Giao của 2 tập láng giềng của center_cell và second_cell.
    6. CORNERS: 4 ô góc bàn cờ.
"""
