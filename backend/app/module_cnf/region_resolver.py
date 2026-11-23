# Phân giải tọa độ lưới và chuyển đổi `RegionSpec` sang danh sách mã ô hợp lệ.


from common.enums import RegionType
from common.exceptions import InvalidClueError
from common.models import RegionSpec


class RegionResolver:
    """Kiểm tra biên tọa độ và phân giải toàn bộ 10 loại `RegionType` theo thứ tự Row-Major.

    Hỗ trợ cả lưới vuông và lưới chữ nhật bằng cách suy kích thước biên
    (`max_col`, `max_row`) trực tiếp từ `ordered_cells`.
    """

    @staticmethod
    def parse_coord(cell_id: str, max_col: int, max_row: int) -> tuple[int, int]:
        """Chuyển mã ô dạng chữ-số sang tọa độ 1-indexed `(col_idx, row_idx)` và kiểm tra biên.

        Parameters
        ----------
        cell_id : str
            Mã ô cần phân tích (ví dụ `"B3"`).
        max_col : int
            Số cột tối đa hợp lệ của lưới.
        max_row : int
            Số hàng tối đa hợp lệ của lưới.

        Returns
        -------
        tuple[int, int]
            Bộ `(col_idx, row_idx)` đánh số từ 1.

        Raises
        ------
        InvalidClueError
            Nếu định dạng `cell_id` sai hoặc tọa độ vượt quá biên lưới.
        """
        col, row = RegionResolver._decode_coord(cell_id)
        if col > max_col or row > max_row:
            raise InvalidClueError(f"Cell outside grid: {cell_id}")
        return col, row

    @staticmethod
    def are_adjacent_8(c1: str, c2: str) -> bool:
        """Kiểm tra hai ô có kề nhau theo 8 hướng (kể cả đường chéo) và khác nhau hay không.

        Parameters
        ----------
        c1 : str
            Mã ô thứ nhất.
        c2 : str
            Mã ô thứ hai.

        Returns
        -------
        bool
            `True` nếu hai ô khác nhau và khoảng cách Chebyshev bằng 1, ngược lại `False`.
        """
        col1, row1 = RegionResolver._decode_coord(c1)
        col2, row2 = RegionResolver._decode_coord(c2)
        return max(abs(col1 - col2), abs(row1 - row2)) == 1

    @staticmethod
    def are_adjacent_4(c1: str, c2: str) -> bool:
        """Kiểm tra hai ô có kề cạnh trực giao theo 4 hướng hay không.

        Parameters
        ----------
        c1 : str
            Mã ô thứ nhất.
        c2 : str
            Mã ô thứ hai.

        Returns
        -------
        bool
            `True` nếu khoảng cách Manhattan giữa hai ô bằng 1, ngược lại `False`.
        """
        col1, row1 = RegionResolver._decode_coord(c1)
        col2, row2 = RegionResolver._decode_coord(c2)
        return abs(col1 - col2) + abs(row1 - row2) == 1

    @staticmethod
    def resolve(
        region: RegionSpec,
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> list[str]:
        """Phân giải một đặc tả vùng thành danh sách mã ô con thuộc `ordered_cells`.

        Hỗ trợ đầy đủ 10 loại `RegionType`: `ROW`, `COL`, `NEIGHBORS`, `EXPLICIT`,
        `COMMON_NEIGHBORS`, `CORNERS`, `EDGES`, `BETWEEN`, `DIRECTION` và `PROFESSION`.

        Parameters
        ----------
        region : RegionSpec
            Đặc tả vùng cần phân giải.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách toàn bộ mã ô hợp lệ theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp dùng cho vùng loại `PROFESSION`.

        Returns
        -------
        list[str]
            Danh sách mã ô thuộc vùng, không trùng lặp và giữ thứ tự `ordered_cells`.

        Raises
        ------
        InvalidClueError
            Nếu tham số vùng thiếu, không hợp lệ hoặc tham chiếu ô ngoài lưới.
        """
        coordinates = {cell: RegionResolver._decode_coord(cell) for cell in ordered_cells}
        max_col = max((col for col, _ in coordinates.values()), default=0)
        max_row = max((row for _, row in coordinates.values()), default=0)

        def require_cell(cell_id: str | None) -> tuple[int, int]:
            if cell_id not in coordinates:
                raise InvalidClueError(f"Unknown cell in region: {cell_id!r}")
            return coordinates[cell_id]

        kind = region.region_type
        if kind == RegionType.ROW:
            row = region.row_index
            if type(row) is not int or not 1 <= row <= max_row:
                raise InvalidClueError(f"Invalid region row: {row!r}")
            return [cell for cell, (_, y) in coordinates.items() if y == row]

        if kind == RegionType.COL:
            col, _ = RegionResolver.parse_coord(f"{region.col_letter}1", max_col, max_row)
            return [cell for cell, (x, _) in coordinates.items() if x == col]

        if kind in (RegionType.CORNERS, RegionType.EDGES):
            return [
                cell for cell, (x, y) in coordinates.items()
                if sum((x in (1, max_col), y in (1, max_row)))
                >= (2 if kind == RegionType.CORNERS else 1)
            ]

        if kind == RegionType.EXPLICIT:
            for cell in region.explicit_cells:
                require_cell(cell)
            selected = set(region.explicit_cells)
            return [cell for cell in coordinates if cell in selected]

        if kind == RegionType.PROFESSION:
            if not region.profession or professions is None:
                raise InvalidClueError("PROFESSION requires a profession and a profession map")
            return [cell for cell in coordinates if professions.get(cell) == region.profession]

        if kind in (RegionType.NEIGHBORS, RegionType.COMMON_NEIGHBORS):
            first = require_cell(region.center_cell)
            centers = [first]
            if kind == RegionType.COMMON_NEIGHBORS:
                centers.append(require_cell(region.second_cell))
            return [
                cell for cell, (x, y) in coordinates.items()
                if all(max(abs(x - cx), abs(y - cy)) == 1 for cx, cy in centers)
            ]

        if kind == RegionType.BETWEEN:
            col, row = require_cell(region.center_cell)
            other_col, other_row = require_cell(region.second_cell)
            if row == other_row:
                left, right = sorted((col, other_col))
                return [cell for cell, (x, y) in coordinates.items() if y == row and left < x < right]
            if col == other_col:
                top, bottom = sorted((row, other_row))
                return [cell for cell, (x, y) in coordinates.items() if x == col and top < y < bottom]
            raise InvalidClueError("BETWEEN requires cells in the same row or column")

        if kind == RegionType.DIRECTION:
            col, row = require_cell(region.center_cell)
            direction = region.direction
            if direction == "above":
                return [cell for cell, (x, y) in coordinates.items() if x == col and y < row]
            if direction == "below":
                return [cell for cell, (x, y) in coordinates.items() if x == col and y > row]
            if direction == "left":
                return [cell for cell, (x, y) in coordinates.items() if y == row and x < col]
            if direction == "right":
                return [cell for cell, (x, y) in coordinates.items() if y == row and x > col]
            raise InvalidClueError(f"Invalid region direction: {direction!r}")

        raise InvalidClueError(f"Unsupported region type: {kind!r}")

    @staticmethod
    def _decode_coord(cell_id: str) -> tuple[int, int]:
        if not isinstance(cell_id, str) or len(cell_id) < 2:
            raise InvalidClueError(f"Invalid cell ID: {cell_id!r}")

        col_letter, row_text = cell_id[0], cell_id[1:]
        if not "A" <= col_letter <= "Z" or row_text[0] == "0":
            raise InvalidClueError(f"Invalid cell ID: {cell_id!r}")

        for digit in row_text:
            if not "0" <= digit <= "9":
                raise InvalidClueError(f"Invalid cell ID: {cell_id!r}")

        try:
            row = int(row_text)
        except ValueError as exc:
            raise InvalidClueError(f"Invalid row in cell ID: {cell_id!r}") from exc
        return ord(col_letter) - ord("A") + 1, row
