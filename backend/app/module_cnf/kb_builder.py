# Xây dựng cơ sở tri thức CNF từ trạng thái công khai hoặc dữ liệu toàn bàn chơi.


from common.enums import ClueType, CompareOperator, VerdictStatus
from common.exceptions import InvalidClueError
from common.interfaces import ICNFEncoderModule
from common.models import CNFKnowledgeBase, Clue, PublicKnowledgeState, RegionSpec

from .clause_encoders import ClauseEncoders
from .region_resolver import RegionResolver
from .semantic_evaluator import SemanticEvaluator
from .var_manager import VariableManager


class CNFEncoderModule(ICNFEncoderModule):
    # Facade mã hóa trạng thái công khai hoặc toàn bộ màn chơi sang `CNFKnowledgeBase`.

    def __init__(self) -> None:
        self._encoders = ClauseEncoders()
        self._resolver = RegionResolver()
        self._evaluator = SemanticEvaluator()

    def build_knowledge_base(self, state: PublicKnowledgeState) -> CNFKnowledgeBase:
        """Xây dựng cơ sở tri thức CNF chỉ từ các phán quyết và manh mối đã mở.

        Parameters
        ----------
        state : PublicKnowledgeState
            Trạng thái công khai hiện tại của bàn chơi.

        Returns
        -------
        CNFKnowledgeBase
            Cơ sở tri thức gồm mệnh đề đơn vị, bảng ánh xạ `clue_clause_map` và tổng mệnh đề CNF.

        Raises
        ------
        InvalidClueError
            Nếu manh mối đã mở có cấu trúc hoặc tham chiếu ô không hợp lệ.
        """
        professions = {cell: card.profession for cell, card in state.cards.items()}
        return self._build(
            state.grid_size,
            state.ordered_cells,
            state.get_revealed_clues(),
            state.get_proved_verdicts(),
            professions,
        )

    def encode_full_puzzle_clues(
        self,
        grid_size: int,
        ordered_cells: list[str],
        all_clues: list[Clue],
        initial_facts: dict[str, VerdictStatus],
        professions: dict[str, str] | None = None,
    ) -> CNFKnowledgeBase:
        """Mã hóa toàn bộ manh mối và sự kiện ban đầu của màn chơi phục vụ kiểm toán duy nhất.

        Parameters
        ----------
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        all_clues : list[Clue]
            Toàn bộ manh mối trong màn chơi.
        initial_facts : dict[str, VerdictStatus]
            Ánh xạ các ô mở sẵn ban đầu tới trạng thái gốc của chúng.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp của từng nhân vật.

        Returns
        -------
        CNFKnowledgeBase
            Cơ sở tri thức CNF bao phủ toàn bộ ràng buộc màn chơi.

        Raises
        ------
        InvalidClueError
            Nếu sự kiện hoặc manh mối có dữ liệu không hợp lệ.
        """
        return self._build(grid_size, ordered_cells, all_clues, initial_facts, professions)

    def get_referenced_cells(
        self,
        clue: Clue,
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> list[str]:
        """Trích xuất tập mã ô được manh mối đề cập theo đúng thứ tự `ordered_cells`.

        Gom các ô từ `target_cells`, `region`, `secondary_region` và `subset_groups`.

        Parameters
        ----------
        clue : Clue
            Manh mối cần trích xuất các ô tham chiếu.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp phục vụ phân giải vùng theo nghề.

        Returns
        -------
        list[str]
            Danh sách mã ô duy nhất được manh mối tham chiếu, giữ thứ tự bàn chơi.

        Raises
        ------
        InvalidClueError
            Nếu manh mối tham chiếu ô ngoài bàn hoặc vùng không hợp lệ.
        """
        referenced = set(clue.target_cells)
        for group in clue.subset_groups:
            referenced.update(group)
        for region in (clue.region, clue.secondary_region):
            if region is not None:
                referenced.update(self._resolve_region(region, grid_size, ordered_cells, professions))

        unknown_cells = referenced.difference(ordered_cells)
        if unknown_cells:
            raise InvalidClueError(f"Unknown referenced cells: {', '.join(sorted(unknown_cells))}")
        return [cell for cell in ordered_cells if cell in referenced]

    def evaluate_clue_semantically(
        self,
        clue: Clue,
        complete_assignment: dict[str, VerdictStatus],
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None = None,
    ) -> bool:
        """Ủy quyền đánh giá ngữ nghĩa trực tiếp của một manh mối cho `SemanticEvaluator`.

        Parameters
        ----------
        clue : Clue
            Manh mối cần đánh giá.
        complete_assignment : dict[str, VerdictStatus]
            Phép gán đầy đủ trạng thái cho toàn bộ ô trên lưới.
        grid_size : int
            Kích thước chuẩn của lưới.
        ordered_cells : list[str]
            Danh sách mã ô theo thứ tự Row-Major.
        professions : dict[str, str] | None, optional, default: None
            Ánh xạ mã ô tới nghề nghiệp.

        Returns
        -------
        bool
            `True` nếu phép gán thỏa mãn manh mối, ngược lại `False`.

        Raises
        ------
        InvalidClueError
            Nếu manh mối hoặc phép gán không hợp lệ.
        """
        return self._evaluator.evaluate(clue, complete_assignment, grid_size, ordered_cells, professions)

    def _build(
        self,
        grid_size: int,
        ordered_cells: list[str],
        clues: list[Clue],
        facts: dict[str, VerdictStatus],
        professions: dict[str, str] | None,
    ) -> CNFKnowledgeBase:
        variables = VariableManager(ordered_cells)
        unit_clauses = [
            [self._literal(variables, cell, facts[cell])]
            for cell in sorted(facts, key=variables.get_var)
        ]
        clauses = list(unit_clauses)
        clue_clause_map: dict[str, list[list[int]]] = {}
        for clue in clues:
            if clue.clue_id in clue_clause_map:
                raise InvalidClueError(f"Duplicate clue ID: {clue.clue_id!r}")
            clue_clauses = self._encode_clue(clue, variables, grid_size, professions)
            clue_clause_map[clue.clue_id] = clue_clauses
            clauses.extend(clue_clauses)

        return CNFKnowledgeBase(
            clauses=clauses,
            char_to_var=variables.char_to_var,
            var_to_char=variables.var_to_char,
            num_primary_vars=variables.num_primary_vars,
            num_aux_vars=variables.num_aux_vars,
            clue_clause_map=clue_clause_map,
            unit_clauses=unit_clauses,
        )

    def _encode_clue(
        self,
        clue: Clue,
        variables: VariableManager,
        grid_size: int,
        professions: dict[str, str] | None,
    ) -> list[list[int]]:
        kind = clue.clue_type
        if not isinstance(kind, ClueType):
            raise InvalidClueError(f"Unsupported clue type: {kind!r}")
        if kind == ClueType.FLAVOR:
            return []
        if kind == ClueType.FACT:
            (cell,) = self._targets(clue, 1)
            return self._encoders.encode_fact(self._literal(variables, cell, clue.fact_status))
        if kind in (ClueType.SAME, ClueType.DIFFERENT):
            first, second = self._targets(clue, 2)
            left, right = variables.get_var(first), variables.get_var(second)
            if kind == ClueType.SAME:
                return self._encoders.encode_same(left, right)
            return self._encoders.encode_different(left, right)

        trait = clue.target_trait
        if trait not in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT):
            raise InvalidClueError(f"Invalid target trait: {trait!r}")
        is_criminal = trait == VerdictStatus.CRIMINAL

        if kind == ClueType.EXACTLY_ONE_GROUP:
            k = self._required_count(clue)
            groups = [
                [variables.get_literal(cell, is_criminal) for cell in group]
                for group in clue.subset_groups
            ]
            return self._encoders.encode_exactly_one_group(groups, k, variables.allocate_aux_var)

        cells = self._resolve_region(clue.region, grid_size, variables.ordered_cells, professions)
        if kind == ClueType.SHARE_COUNT:
            secondary = set(self._resolve_region(
                clue.secondary_region, grid_size, variables.ordered_cells, professions
            ))
            cells = [cell for cell in cells if cell in secondary]

        lits = [variables.get_literal(cell, is_criminal) for cell in cells]
        match kind:
            case ClueType.EXACTLY | ClueType.SHARE_COUNT:
                return self._encoders.encode_exactly(lits, self._required_count(clue))
            case ClueType.AT_LEAST:
                return self._encoders.encode_at_least(lits, self._required_count(clue))
            case ClueType.AT_MOST:
                return self._encoders.encode_at_most(lits, self._required_count(clue))
            case ClueType.PARITY:
                parity = clue.parity_val
                if type(parity) is not int or parity not in (0, 1):
                    raise InvalidClueError("PARITY requires parity_val of 0 or 1")
                return self._encoders.encode_parity(lits, parity)
            case ClueType.COMPARE_REGION:
                compare_op = clue.compare_op
                if not isinstance(compare_op, CompareOperator):
                    raise InvalidClueError(f"Invalid comparison operator: {compare_op!r}")
                other_cells = self._resolve_region(
                    clue.secondary_region, grid_size, variables.ordered_cells, professions
                )
                other_lits = [variables.get_literal(cell, is_criminal) for cell in other_cells]
                return self._encoders.encode_compare_region(lits, other_lits, compare_op)
            case ClueType.BOTH_NEIGHBORS:
                return self._encoders.encode_both_neighbors(lits, cells)
            case ClueType.CONNECTED:
                return self._encoders.encode_connected(lits, cells)
            case ClueType.IS_ONE_OF:
                (target,) = self._targets(clue, 1)
                target_lit = variables.get_literal(target, is_criminal)
                k = self._required_count(clue)
                if target not in cells:
                    return [[]]
                return self._encoders.encode_fact(target_lit) + self._encoders.encode_exactly(lits, k)

        raise InvalidClueError(f"Unsupported clue type: {kind!r}")

    def _resolve_region(
        self,
        region: RegionSpec | None,
        grid_size: int,
        ordered_cells: list[str],
        professions: dict[str, str] | None,
    ) -> list[str]:
        if region is None:
            raise InvalidClueError("Missing region")
        return self._resolver.resolve(region, grid_size, ordered_cells, professions)

    def _required_count(self, clue: Clue) -> int:
        if type(clue.count_k) is not int:
            raise InvalidClueError(f"{clue.clue_type.value} requires an integer count_k")
        return clue.count_k

    def _targets(self, clue: Clue, expected_count: int) -> list[str]:
        if len(clue.target_cells) != expected_count:
            raise InvalidClueError(f"{clue.clue_type.value} requires {expected_count} target cells")
        return clue.target_cells

    def _literal(self, variables: VariableManager, cell: str, status: VerdictStatus | None) -> int:
        if status not in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT):
            raise InvalidClueError(f"Cell {cell!r} requires a CRIMINAL or INNOCENT verdict")
        return variables.get_literal(cell, status == VerdictStatus.CRIMINAL)
