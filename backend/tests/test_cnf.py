# Bộ kiểm thử độc lập cho Module 1 - CNF (Mục 4.2): VariableManager, RegionResolver, ClauseEncoders, SemanticEvaluator và CNFEncoderModule.

import pytest

from common.enums import ClueType, CompareOperator, RegionType, VerdictStatus
from common.exceptions import InvalidClueError
from common.models import CharacterCardPublic, Clue, PublicKnowledgeState, RegionSpec
from module_cnf.clause_encoders import ClauseEncoders
from module_cnf.kb_builder import CNFEncoderModule
from module_cnf.region_resolver import RegionResolver
from module_cnf.semantic_evaluator import SemanticEvaluator
from module_cnf.var_manager import VariableManager

CELLS_3X3 = ["A1", "B1", "C1", "A2", "B2", "C2", "A3", "B3", "C3"]
CELLS_3X4 = ["A1", "B1", "C1", "A2", "B2", "C2", "A3", "B3", "C3", "A4", "B4", "C4"]


def _satisfies(clauses: list[list[int]], model: dict[int, bool]) -> bool:
    # Đánh giá trực tiếp công thức CNF trên một phép gán biến chân trị.
    return all(
        any((model[abs(lit)] if lit > 0 else not model[abs(lit)]) for lit in clause)
        for clause in clauses
    )


def _count_models(clauses: list[list[int]], primary_vars: list[int], total_vars: int) -> int:
    # Đếm số phép gán biến chính có mở rộng thỏa mãn công thức CNF (dùng cho quy mô nhỏ).
    valid_primary: set[tuple[bool, ...]] = set()
    for mask in range(1 << total_vars):
        model = {v: bool((mask >> (v - 1)) & 1) for v in range(1, total_vars + 1)}
        if _satisfies(clauses, model):
            valid_primary.add(tuple(model[v] for v in primary_vars))
    return len(valid_primary)


def test_variable_manager_mapping_and_aux_allocation() -> None:
    # Kiểm tra ánh xạ Row-Major 1..N, literal có dấu và cấp phát biến phụ trợ.
    vm = VariableManager(CELLS_3X3)
    assert vm.get_var("A1") == 1
    assert vm.get_var("C3") == 9
    assert vm.get_literal("B1", True) == 2
    assert vm.get_literal("B1", False) == -2
    assert vm.num_aux_vars == 0
    assert vm.allocate_aux_var() == 10
    assert vm.allocate_aux_var() == 11
    assert vm.num_aux_vars == 2

    with pytest.raises(InvalidClueError):
        vm.get_var("Z9")


def test_region_resolver_square_and_rectangular_regions() -> None:
    # Kiểm tra phân giải các loại vùng trên cả lưới vuông 3x3 và lưới chữ nhật 3x4.
    assert RegionResolver.resolve(RegionSpec(RegionType.ROW, row_index=2), 3, CELLS_3X3) == [
        "A2", "B2", "C2"
    ]
    assert RegionResolver.resolve(RegionSpec(RegionType.COL, col_letter="A"), 3, CELLS_3X4) == [
        "A1", "A2", "A3", "A4"
    ]
    assert RegionResolver.resolve(
        RegionSpec(RegionType.NEIGHBORS, center_cell="A3"), 3, CELLS_3X3
    ) == ["A2", "B2", "B3"]
    assert RegionResolver.resolve(RegionSpec(RegionType.CORNERS), 3, CELLS_3X4) == [
        "A1", "C1", "A4", "C4"
    ]
    assert RegionResolver.resolve(
        RegionSpec(RegionType.COMMON_NEIGHBORS, center_cell="A1", second_cell="C1"), 3, CELLS_3X3
    ) == ["B1", "B2"]
    assert RegionResolver.resolve(
        RegionSpec(RegionType.BETWEEN, center_cell="A1", second_cell="A4"), 3, CELLS_3X4
    ) == ["A2", "A3"]
    assert RegionResolver.resolve(
        RegionSpec(RegionType.DIRECTION, center_cell="B2", direction="below"), 3, CELLS_3X4
    ) == ["B3", "B4"]

    profs = {cid: ("Cook" if cid.startswith("A") else "Guard") for cid in CELLS_3X3}
    assert RegionResolver.resolve(
        RegionSpec(RegionType.PROFESSION, profession="Cook"), 3, CELLS_3X3, professions=profs
    ) == ["A1", "A2", "A3"]

    with pytest.raises(InvalidClueError):
        RegionResolver.resolve(RegionSpec(RegionType.ROW, row_index=9), 3, CELLS_3X3)


def test_clause_encoders_edge_cases_and_semantics() -> None:
    # Kiểm tra các ca biên của encode_at_most, encode_at_least, encode_exactly, parity và compare_region.
    assert ClauseEncoders.encode_fact(3) == [[3]]
    assert ClauseEncoders.encode_at_most([1, 2, 3], -1) == [[]]
    assert ClauseEncoders.encode_at_most([1, 2, 3], 3) == []
    assert ClauseEncoders.encode_at_most([1, 2, 3], 0) == [[-1], [-2], [-3]]
    assert ClauseEncoders.encode_at_least([1, 2, 3], 0) == []
    assert ClauseEncoders.encode_at_least([1, 2, 3], 4) == [[]]
    assert ClauseEncoders.encode_at_least([1, 2, 3], 3) == [[1], [2], [3]]

    # Exactly 2 trên 3 biến phải có đúng C(3,2) = 3 nghiệm.
    ex2 = ClauseEncoders.encode_exactly([1, 2, 3], 2)
    assert _count_models(ex2, [1, 2, 3], 3) == 3

    # Parity lẻ trên 3 biến phải có 4 nghiệm (tổng = 1 hoặc 3).
    odd = ClauseEncoders.encode_parity([1, 2, 3], 1)
    assert _count_models(odd, [1, 2, 3], 3) == 4

    # Compare region: |{1,2}| > |{3}| trên 3 biến có 4 nghiệm (1+2=2 với 3=0/1; 1+2=1 với 3=0).
    gt = ClauseEncoders.encode_compare_region([1, 2], [3], CompareOperator.GT)
    assert _count_models(gt, [1, 2, 3], 3) == 4

    # Same & Different.
    assert _count_models(ClauseEncoders.encode_same(1, 2), [1, 2], 2) == 2
    assert _count_models(ClauseEncoders.encode_different(1, 2), [1, 2], 2) == 2


def test_kb_builder_and_semantic_evaluator() -> None:
    # Kiểm tra CNFEncoderModule xây KB từ trạng thái công khai và đánh giá ngữ nghĩa khớp nhau.
    clue = Clue(
        clue_id="c_A1",
        owner_cell="A1",
        clue_type=ClueType.EXACTLY,
        region=RegionSpec(RegionType.ROW, row_index=1),
        count_k=2,
        target_trait=VerdictStatus.CRIMINAL,
        display_text="Row 1 has 2 criminals",
    )
    cards = {
        cid: CharacterCardPublic(
            cell_id=cid,
            name=cid,
            profession="Cook",
            is_revealed=(cid == "A1"),
            known_status=(VerdictStatus.CRIMINAL if cid == "A1" else None),
            revealed_clue=(clue if cid == "A1" else None),
        )
        for cid in CELLS_3X3
    }
    state = PublicKnowledgeState(
        puzzle_id="unit-cnf",
        grid_size=3,
        ordered_cells=CELLS_3X3,
        cards=cards,
        grid_width=3,
        grid_height=3,
    )

    encoder = CNFEncoderModule()
    kb = encoder.build_knowledge_base(state)
    assert kb.num_primary_vars == 9
    assert kb.char_to_var["A1"] == 1
    assert "c_A1" in kb.clue_clause_map
    assert [1] in kb.unit_clauses
    assert encoder.get_referenced_cells(clue, 3, CELLS_3X3) == ["A1", "B1", "C1"]

    assignment = {cid: VerdictStatus.INNOCENT for cid in CELLS_3X3}
    assignment["A1"] = VerdictStatus.CRIMINAL
    assignment["B1"] = VerdictStatus.CRIMINAL
    assert SemanticEvaluator.evaluate(clue, assignment, 3, CELLS_3X3) is True
    assert encoder.evaluate_clue_semantically(clue, assignment, 3, CELLS_3X3) is True
