from common.exceptions import InvalidClueError

# Quản lý ánh xạ biến SAT chính và cấp phát biến phụ Tseitin cho bộ mã hóa CNF.



class VariableManager:
    """Ánh xạ tất định giữa mã ô và biến SAT chính `1..N`, đồng thời cấp phát biến phụ.

    Parameters
    ----------
    ordered_cells : list[str]
        Danh sách mã ô theo thứ tự Row-Major dùng để đánh số biến chính.

    Attributes
    ----------
    ordered_cells : list[str]
        Bản sao danh sách mã ô theo thứ tự chuẩn.
    char_to_var : dict[str, int]
        Ánh xạ từ mã ô sang chỉ số biến SAT nguyên dương (`1..N`).
    var_to_char : dict[int, str]
        Ánh xạ ngược từ chỉ số biến SAT chính sang mã ô.
    num_primary_vars : int
        Tổng số biến chính tương ứng số lượng ô trên lưới.
    """

    def __init__(self, ordered_cells: list[str]) -> None:
        """Khởi tạo bảng quản lý biến cho danh sách ô đã cho.

        Parameters
        ----------
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        """
        self.ordered_cells: list[str] = list(ordered_cells)
        self.char_to_var: dict[str, int] = {
            cell_id: var for var, cell_id in enumerate(self.ordered_cells, start=1)
        }
        self.var_to_char: dict[int, str] = {
            var: cell_id for cell_id, var in self.char_to_var.items()
        }
        self.num_primary_vars: int = len(self.ordered_cells)
        self._num_aux_vars = 0

    def get_var(self, cell_id: str) -> int:
        """Lấy chỉ số biến SAT nguyên dương (`1..N`) tương ứng với mã ô.

        Parameters
        ----------
        cell_id : str
            Mã ô cần tra cứu biến SAT.

        Returns
        -------
        int
            Chỉ số biến nguyên dương thuộc khoảng `1..num_primary_vars`.

        Raises
        ------
        InvalidClueError
            Nếu `cell_id` không tồn tại trong bảng ánh xạ.
        """
        try:
            return self.char_to_var[cell_id]
        except KeyError as exc:
            raise InvalidClueError(f'Unknown cell ID: {cell_id}') from exc

    def get_literal(self, cell_id: str, is_criminal: bool) -> int:
        """Tạo literal SAT biểu diễn trạng thái tội phạm hoặc vô tội của một ô.

        Parameters
        ----------
        cell_id : str
            Mã ô cần lấy literal.
        is_criminal : bool
            `True` trả về literal dương (`+var`), `False` trả về literal âm (`-var`).

        Returns
        -------
        int
            Literal nguyên khác 0 biểu diễn mệnh đề đơn về `cell_id`.

        Raises
        ------
        InvalidClueError
            Nếu `cell_id` không hợp lệ.
        """
        var = self.get_var(cell_id)
        return var if is_criminal else -var

    def allocate_aux_var(self) -> int:
        """Cấp phát một biến phụ Tseitin mới tăng tuần tự bắt đầu từ `N + 1`.

        Returns
        -------
        int
            Chỉ số biến phụ nguyên dương vừa được cấp phát.
        """
        self._num_aux_vars += 1
        return self.num_primary_vars + self._num_aux_vars

    @property
    def num_aux_vars(self) -> int:
        """Số lượng biến phụ Tseitin đã được cấp phát.

        Returns
        -------
        int
            Tổng số biến phụ hiện đã tạo.
        """
        return self._num_aux_vars
