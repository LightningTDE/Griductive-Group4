# Đánh giá ngữ nghĩa trực tiếp của từng loại manh mối độc lập với bộ mã hóa CNF.


from operator import eq, ge, gt, le, lt, ne

from common.enums import ClueType, CompareOperator, VerdictStatus
from common.exceptions import InvalidClueError
from common.models import Clue, RegionSpec

from .region_resolver import RegionResolver


_CARD_STATUSES = (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT)
_COMPARISONS = {
    CompareOperator.EQ: eq,
    CompareOperator.NE: ne,
    CompareOperator.GT: gt,
    CompareOperator.GE: ge,
    CompareOperator.LT: lt,
    CompareOperator.LE: le,
}


class SemanticEvaluator:
    # Kiểm định giá trị đúng sai trực tiếp của `Clue` trên một phép gán đầy đủ.

    @staticmethod
    def evaluate(
        clue: Clue,
        complete_assignment: dict[str, VerdictStatus],
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> bool:
        """Đánh giá trực tiếp tất cả 14 loại `ClueType` theo định nghĩa toán học gốc.

        Được sử dụng làm bộ kiểm chứng độc lập để đối chiếu tính đúng đắn của bộ mã hóa CNF.

        Parameters
        ----------
        clue : Clue
            Manh mối cần kiểm tra.
        complete_assignment : dict[str, VerdictStatus]
            Phép gán đầy đủ trạng thái cho mọi ô trên bàn chơi.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp phục vụ phân giải vùng `PROFESSION`.

        Returns
        -------
        bool
            `True` nếu phép gán thỏa mãn manh mối, ngược lại `False`.

        Raises
        ------
        InvalidClueError
            Nếu loại manh mối, tham số đi kèm hoặc phép gán không hợp lệ.
        """
        kind = clue.clue_type
        if not isinstance(kind, ClueType):
            raise InvalidClueError(f"Unsupported clue type: {kind!r}")
        if kind == ClueType.FLAVOR:
            return True

        assignment = {
            cell: SemanticEvaluator._cell_status(complete_assignment, cell) for cell in ordered_cells
        }

        if kind == ClueType.FACT:
            (status,) = SemanticEvaluator._target_statuses(clue, assignment, 1)
            if clue.fact_status not in _CARD_STATUSES:
                raise InvalidClueError("FACT requires a CRIMINAL or INNOCENT fact_status")
            return status == clue.fact_status

        if kind in (ClueType.SAME, ClueType.DIFFERENT):
            left, right = SemanticEvaluator._target_statuses(clue, assignment, 2)
            return left == right if kind == ClueType.SAME else left != right

        trait = clue.target_trait
        if trait not in _CARD_STATUSES:
            raise InvalidClueError(f"Invalid target trait: {trait!r}")

        if kind == ClueType.EXACTLY_ONE_GROUP:
            k = SemanticEvaluator._required_count(clue)
            return sum(
                sum(SemanticEvaluator._cell_status(assignment, cell) == trait for cell in group) == k
                for group in clue.subset_groups
            ) == 1

        region_cells = SemanticEvaluator._resolve_region(clue.region, grid_size, ordered_cells, professions)
        matches = [cell for cell in region_cells if assignment[cell] == trait]
        count = len(matches)

        match kind:
            case ClueType.EXACTLY:
                return count == SemanticEvaluator._required_count(clue)
            case ClueType.AT_LEAST:
                return count >= SemanticEvaluator._required_count(clue)
            case ClueType.AT_MOST:
                return count <= SemanticEvaluator._required_count(clue)
            case ClueType.PARITY:
                if type(clue.parity_val) is not int or clue.parity_val not in (0, 1):
                    raise InvalidClueError("PARITY requires parity_val of 0 or 1")
                return count % 2 == clue.parity_val
            case ClueType.BOTH_NEIGHBORS:
                return count == 2 and RegionResolver.are_adjacent_8(*matches)
            case ClueType.CONNECTED:
                return SemanticEvaluator._is_connected(matches)
            case ClueType.IS_ONE_OF:
                (status,) = SemanticEvaluator._target_statuses(clue, assignment, 1)
                k = SemanticEvaluator._required_count(clue)
                return clue.target_cells[0] in region_cells and status == trait and count == k
            case ClueType.COMPARE_REGION | ClueType.SHARE_COUNT:
                other_cells = SemanticEvaluator._resolve_region(
                    clue.secondary_region, grid_size, ordered_cells, professions
                )
                if kind == ClueType.SHARE_COUNT:
                    return len(set(matches).intersection(other_cells)) == SemanticEvaluator._required_count(clue)

                compare_op = clue.compare_op
                if not isinstance(compare_op, CompareOperator):
                    raise InvalidClueError(f"Invalid comparison operator: {clue.compare_op!r}")
                other_count = sum(assignment[cell] == trait for cell in other_cells)
                return _COMPARISONS[compare_op](count, other_count)

        raise InvalidClueError(f"Unsupported clue type: {kind!r}")

    @staticmethod
    def _cell_status(assignment: dict[str, VerdictStatus], cell: str) -> VerdictStatus:
        status = assignment.get(cell)
        if status is None or status not in _CARD_STATUSES:
            raise InvalidClueError(f"Cell {cell!r} requires a CRIMINAL or INNOCENT assignment")
        return status

    @staticmethod
    def _target_statuses(
        clue: Clue, assignment: dict[str, VerdictStatus], expected_count: int
    ) -> list[VerdictStatus]:
        if len(clue.target_cells) != expected_count:
            raise InvalidClueError(f"{clue.clue_type.value} requires {expected_count} target cells")
        return [SemanticEvaluator._cell_status(assignment, cell) for cell in clue.target_cells]

    @staticmethod
    def _required_count(clue: Clue) -> int:
        if type(clue.count_k) is not int:
            raise InvalidClueError(f"{clue.clue_type.value} requires an integer count_k")
        return clue.count_k

    @staticmethod
    def _resolve_region(
        region: RegionSpec | None,
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None,
    ) -> list[str]:
        if region is None:
            raise InvalidClueError("Missing region")
        return RegionResolver.resolve(region, grid_size, ordered_cells, professions)

    @staticmethod
    def _is_connected(cells: list[str]) -> bool:
        if len(cells) <= 1:
            return True

        remaining = set(cells[1:])
        pending = [cells[0]]
        while pending and remaining:
            cell = pending.pop()
            adjacent = {
                other for other in remaining if RegionResolver.are_adjacent_4(cell, other)
            }
            remaining.difference_update(adjacent)
            pending.extend(adjacent)

        return not remaining
