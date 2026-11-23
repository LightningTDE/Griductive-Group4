# Phân giải tọa độ lưới và chuyển đổi `RegionSpec` sang danh sách mã ô hợp lệ.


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
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("RegionResolver.parse_coord")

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

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("RegionResolver.are_adjacent_8")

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

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("RegionResolver.are_adjacent_4")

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
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("RegionResolver.resolve")
