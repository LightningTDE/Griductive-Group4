# Bộ máy quản lý màn chơi, lưu trữ đáp án ẩn và xuất trạng thái công khai.

import copy
import json
from typing import Any
from common.enums import ClueType, CompareOperator, RegionType, VerdictStatus
from common.exceptions import InvalidClueError
from common.interfaces import IGameEngine
from common.models import (
    CharacterCardPublic,
    Clue,
    FullPuzzleAuditData,
    PublicKnowledgeState,
    RegionSpec,
)


def _row_major_cells(width: int, height: int) -> list[str]:
    """Sinh danh sách mã tọa độ ô theo thứ tự duyệt Row-Major.

    Parameters
    ----------
    width : int
        Số cột của lưới màn chơi.
    height : int
        Số hàng của lưới màn chơi.

    Returns
    -------
    list[str]
        Danh sách mã ô dạng `A1`, `B1`, ..., theo từng hàng từ trên xuống dưới.
    """
    cells: list[str] = []
    for r in range(1, height + 1):
        for c in range(width):
            cells.append(f"{chr(ord('A') + c)}{r}")
    return cells


def _parse_region(raw: dict[str, Any] | None) -> RegionSpec | None:
    """Chuyển đổi từ điển dữ liệu vùng thô sang đối tượng `RegionSpec`.

    Parameters
    ----------
    raw : dict[str, Any] | None
        Từ điển mô tả vùng từ dữ liệu màn chơi, hoặc None nếu không có vùng.

    Returns
    -------
    RegionSpec | None
        Đối tượng đặc tả vùng tương ứng, hoặc None nếu đầu vào là None.
    """
    if raw is None:
        return None
    return RegionSpec(
        region_type=RegionType(raw["region_type"]),
        row_index=raw.get("row_index"),
        col_letter=raw.get("col_letter"),
        center_cell=raw.get("center_cell"),
        second_cell=raw.get("second_cell"),
        explicit_cells=list(raw.get("explicit_cells", [])),
        profession=raw.get("profession"),
        direction=raw.get("direction"),
    )


def _parse_clue(raw: dict[str, Any]) -> Clue:
    """Chuyển đổi từ điển dữ liệu manh mối thô sang đối tượng `Clue`.

    Parameters
    ----------
    raw : dict[str, Any]
        Từ điển mô tả manh mối từ dữ liệu JSON của màn chơi.

    Returns
    -------
    Clue
        Đối tượng manh mối có cấu trúc đã phân tích kiểu liệt kê.
    """
    fact_raw = raw.get("fact_status")
    comp_raw = raw.get("compare_op")
    trait_raw = raw.get("target_trait", "CRIMINAL")
    return Clue(
        clue_id=str(raw["clue_id"]),
        owner_cell=str(raw["owner_cell"]),
        clue_type=ClueType(raw["clue_type"]),
        region=_parse_region(raw.get("region")),
        secondary_region=_parse_region(raw.get("secondary_region")),
        target_cells=list(raw.get("target_cells", [])),
        count_k=raw.get("count_k"),
        fact_status=VerdictStatus(fact_raw) if fact_raw else None,
        parity_val=raw.get("parity_val"),
        compare_op=CompareOperator(comp_raw) if comp_raw else None,
        target_trait=VerdictStatus(trait_raw),
        subset_groups=[list(g) for g in raw.get("subset_groups", [])],
        display_text=str(raw.get("display_text", "")),
    )


class GameEngine(IGameEngine):
    """Bộ máy quản lý màn chơi, trạng thái mở ô và bảo vệ đáp án ẩn.

    Attributes
    ----------
    _puzzle_id : str
        Mã định danh của màn chơi đang nạp.
    _title : str
        Tiêu đề mặc định của màn chơi.
    _title_vi : str
        Tiêu đề tiếng Việt của màn chơi.
    _grid_size : int
        Kích thước cạnh lớn nhất của lưới.
    _grid_width : int
        Số cột của lưới màn chơi.
    _grid_height : int
        Số hàng của lưới màn chơi.
    _ordered_cells : list[str]
        Danh sách mã ô theo thứ tự Row-Major.
    _names : dict[str, str]
        Ánh xạ mã ô sang tên nhân vật.
    _professions : dict[str, str]
        Ánh xạ mã ô sang nghề nghiệp nhân vật.
    _initial_cells : set[str]
        Tập mã các ô được mở sẵn ngay khi bắt đầu màn chơi.
    _revealed_cells : set[str]
        Tập mã các ô đã được mở trong phiên chơi hiện tại.
    _solutions : dict[str, VerdictStatus]
        Ánh xạ mã ô sang đáp án thật ẩn bên trong bộ máy.
    _clues : dict[str, Clue]
        Ánh xạ mã ô sang manh mối tương ứng của nhân vật.
    _raw_puzzle_data : dict[str, Any] | None
        Bản sao dữ liệu từ điển gốc của màn chơi đang nạp.
    """

    def __init__(self) -> None:
        # Khởi tạo bộ máy trò chơi ở trạng thái trống chưa nạp màn chơi.
        self._puzzle_id: str = ""
        self._title: str = ""
        self._title_vi: str = ""
        self._grid_size: int = 0
        self._grid_width: int = 0
        self._grid_height: int = 0
        self._ordered_cells: list[str] = []
        self._names: dict[str, str] = {}
        self._professions: dict[str, str] = {}
        self._initial_cells: set[str] = set()
        self._revealed_cells: set[str] = set()
        self._solutions: dict[str, VerdictStatus] = {}
        self._clues: dict[str, Clue] = {}
        self._raw_puzzle_data: dict[str, Any] | None = None

    def load_from_dict(self, data: dict[str, Any]) -> None:
        """Nạp và kiểm tra tính hợp lệ dữ liệu màn chơi từ từ điển Python.

        Parameters
        ----------
        data : dict[str, Any]
            Từ điển mô tả kích thước lưới, danh sách ô, đáp án và manh mối.

        Raises
        ------
        InvalidClueError
            Khi kích thước lưới không dương, tập mã ô không khớp lưới hoặc đáp án không hợp lệ.
        """
        width = int(data.get("grid_width") or data.get("grid_size", 0))
        height = int(data.get("grid_height") or data.get("grid_size", 0))
        if width <= 0 or height <= 0:
            raise InvalidClueError("Invalid grid dimensions")

        ordered_cells = _row_major_cells(width, height)
        cells_by_id = {c["cell_id"]: c for c in data["cells"]}
        if set(cells_by_id.keys()) != set(ordered_cells):
            raise InvalidClueError(
                f"Puzzle {data.get('puzzle_id')} cells do not match {width}x{height} grid"
            )

        self._puzzle_id = str(data["puzzle_id"])
        self._title = str(data.get("title", self._puzzle_id))
        self._title_vi = str(data.get("title_vi", self._title))
        self._grid_width = width
        self._grid_height = height
        self._grid_size = max(width, height)
        self._ordered_cells = ordered_cells
        self._names = {}
        self._professions = {}
        self._initial_cells = set()
        self._solutions = {}
        self._clues = {}

        for cid in ordered_cells:
            item = cells_by_id[cid]
            verdict = VerdictStatus(item["solution"])
            if verdict not in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT):
                raise InvalidClueError(
                    f"Cell {cid} solution must be CRIMINAL or INNOCENT"
                )
            self._names[cid] = str(item["name"])
            self._professions[cid] = str(item["profession"])
            self._solutions[cid] = verdict
            self._clues[cid] = _parse_clue(item["clue"])
            if item.get("is_initial", False):
                self._initial_cells.add(cid)

        self._raw_puzzle_data = copy.deepcopy(data)
        self.restart()

    def load_puzzle(self, filepath: str) -> None:
        """Đọc tệp màn chơi JSON và nạp vào bộ máy trò chơi.

        Parameters
        ----------
        filepath : str
            Đường dẫn tới tệp JSON chứa dữ liệu màn chơi.
        """
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.load_from_dict(data)

    def restart(self) -> None:
        # Khôi phục tập ô đã mở về đúng các ô khởi đầu của màn chơi.
        self._revealed_cells = set(self._initial_cells)

    def get_public_state(self) -> PublicKnowledgeState:
        """Tạo snapshot trạng thái công khai hiện tại mà không tiết lộ đáp án ô ẩn.

        Returns
        -------
        PublicKnowledgeState
            Trạng thái công khai gồm thẻ nhân vật và manh mối của các ô đã mở.
        """
        cards: dict[str, CharacterCardPublic] = {}
        for cid in self._ordered_cells:
            is_rev = cid in self._revealed_cells
            cards[cid] = CharacterCardPublic(
                cell_id=cid,
                name=self._names[cid],
                profession=self._professions[cid],
                is_revealed=is_rev,
                known_status=self._solutions[cid] if is_rev else None,
                revealed_clue=self._clues[cid] if is_rev else None,
            )
        return PublicKnowledgeState(
            puzzle_id=self._puzzle_id,
            grid_size=self._grid_size,
            ordered_cells=list(self._ordered_cells),
            cards=cards,
            grid_width=self._grid_width,
            grid_height=self._grid_height,
        )

    def is_solved(self) -> bool:
        """Kiểm tra toàn bộ các ô trên lưới đã được mở hay chưa.

        Returns
        -------
        bool
            True nếu màn chơi đã nạp và mọi ô đều đã được mở, ngược lại False.
        """
        return bool(self._ordered_cells) and len(self._revealed_cells) == len(
            self._ordered_cells
        )

    def apply_forced_verdict(
        self, cell_id: str, verdict: VerdictStatus
    ) -> Clue | None:
        """Xác nhận phán quyết cho một ô, đánh dấu đã mở và trả về manh mối của ô đó.

        Parameters
        ----------
        cell_id : str
            Mã ô cần mở.
        verdict : VerdictStatus
            Phán quyết cần áp dụng cho ô.

        Returns
        -------
        Clue | None
            Manh mối mới được tiết lộ từ ô vừa mở, hoặc None nếu không có.

        Raises
        ------
        InvalidClueError
            Khi `cell_id` không tồn tại trong màn chơi.
        ValueError
            Khi `verdict` không khớp với đáp án thật của ô.
        """
        if cell_id not in self._solutions:
            raise InvalidClueError(f"Unknown cell_id {cell_id!r}")
        if self._solutions[cell_id] != verdict:
            raise ValueError(
                f"Refusing to apply incorrect verdict {verdict.value} for {cell_id}"
            )
        self._revealed_cells.add(cell_id)
        return self._clues.get(cell_id)

    def export_full_puzzle_for_audit(self) -> FullPuzzleAuditData:
        """Xuất toàn bộ sự kiện khởi tạo, manh mối và nghề nghiệp để kiểm toán màn chơi.

        Returns
        -------
        FullPuzzleAuditData
            Dữ liệu đầy đủ của màn chơi cho quá trình kiểm tra nghiệm duy nhất.
        """
        initial_facts = {
            cid: self._solutions[cid]
            for cid in self._ordered_cells
            if cid in self._initial_cells
        }
        all_clues = [self._clues[cid] for cid in self._ordered_cells]
        return FullPuzzleAuditData(
            puzzle_id=self._puzzle_id,
            grid_size=self._grid_size,
            ordered_cells=list(self._ordered_cells),
            initial_facts=initial_facts,
            all_clues=all_clues,
            grid_width=self._grid_width,
            grid_height=self._grid_height,
            professions=dict(self._professions),
        )

    def export_raw_puzzle_dict(self) -> dict[str, Any]:
        """Trả về bản sao sâu của dữ liệu từ điển màn chơi gốc.

        Returns
        -------
        dict[str, Any]
            Bản sao độc lập của dữ liệu màn chơi gốc.

        Raises
        ------
        InvalidClueError
            Khi chưa có màn chơi nào được nạp vào bộ máy.
        """
        if self._raw_puzzle_data is None:
            raise InvalidClueError("No puzzle loaded")
        return copy.deepcopy(self._raw_puzzle_data)
