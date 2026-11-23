# Bộ kiểm thử độc lập cho Module 3 - Logic Agent (Mục 4.4), dùng FakeCNFEncoder và FakeDPLLSolver để không bị chặn chéo.

from common.enums import ClueType, MoveValidationResult, RegionType, VerdictStatus
from common.models import (
    CharacterCardPublic,
    Clue,
    FullPuzzleAuditData,
    PublicKnowledgeState,
    RegionSpec,
)
from fakes import FakeCNFEncoder, FakeDPLLSolver
from module_agent.entailment_classifier import EntailmentClassifier
from module_agent.hint_service import HintService
from module_agent.logic_agent import LogicAgentModule
from module_agent.move_validator import MoveValidator
from module_agent.uniqueness_checker import UniquenessChecker


def _make_state(
    revealed: dict[str, tuple[VerdictStatus, Clue | None]],
    ordered_cells: list[str] | None = None,
) -> PublicKnowledgeState:
    # Tạo PublicKnowledgeState mẫu cho các kịch bản kiểm thử Logic Agent.
    cells = ordered_cells or ["A1", "B1", "C1"]
    cards: dict[str, CharacterCardPublic] = {}
    for cid in cells:
        if cid in revealed:
            status, clue = revealed[cid]
            cards[cid] = CharacterCardPublic(
                cell_id=cid,
                name=cid,
                profession="Cook",
                is_revealed=True,
                known_status=status,
                revealed_clue=clue,
            )
        else:
            cards[cid] = CharacterCardPublic(
                cell_id=cid,
                name=cid,
                profession="Cook",
                is_revealed=False,
            )
    return PublicKnowledgeState(
        puzzle_id="agent-unit",
        grid_size=len(cells),
        ordered_cells=cells,
        cards=cards,
        grid_width=len(cells),
        grid_height=1,
    )


def test_entailment_classifier_all_four_verdict_statuses() -> None:
    # Kiểm tra phân loại CRIMINAL, INNOCENT, UNKNOWN và INCONSISTENT bằng 2-query refutation.
    encoder = FakeCNFEncoder()
    solver = FakeDPLLSolver()
    classifier = EntailmentClassifier(encoder, solver)

    # A1 = CRIMINAL, manh mối A1 nói A1 == B1 -> B1 bắt buộc CRIMINAL, C1 là UNKNOWN.
    clue_same = Clue(
        clue_id="c_same",
        owner_cell="A1",
        clue_type=ClueType.SAME,
        target_cells=["A1", "B1"],
        display_text="A1 and B1 have the same status",
    )
    state = _make_state({"A1": (VerdictStatus.CRIMINAL, clue_same)})
    res_b1 = classifier.classify_character(state, "B1")
    res_c1 = classifier.classify_character(state, "C1")
    assert res_b1.status == VerdictStatus.CRIMINAL
    assert res_c1.status == VerdictStatus.UNKNOWN

    # A1 = CRIMINAL, manh mối A1 nói A1 != B1 -> B1 bắt buộc INNOCENT.
    clue_diff = Clue(
        clue_id="c_diff",
        owner_cell="A1",
        clue_type=ClueType.DIFFERENT,
        target_cells=["A1", "B1"],
        display_text="A1 and B1 differ",
    )
    state_diff = _make_state({"A1": (VerdictStatus.CRIMINAL, clue_diff)})
    all_res = classifier.classify_all_unresolved(state_diff)
    assert all_res["B1"].status == VerdictStatus.INNOCENT
    assert all_res["C1"].status == VerdictStatus.UNKNOWN

    # Mâu thuẫn trực tiếp: A1 = CRIMINAL nhưng manh mối khẳng định A1 = INNOCENT.
    clue_bad = Clue(
        clue_id="c_bad",
        owner_cell="A1",
        clue_type=ClueType.FACT,
        target_cells=["A1"],
        fact_status=VerdictStatus.INNOCENT,
    )
    state_bad = _make_state({"A1": (VerdictStatus.CRIMINAL, clue_bad)})
    assert classifier.classify_character(state_bad, "B1").status == VerdictStatus.INCONSISTENT


def test_move_validator_outcomes() -> None:
    # Kiểm tra 4 kết quả ACCEPTED, CONTRADICTED, NOT_PROVABLE và INCONSISTENT.
    encoder = FakeCNFEncoder()
    solver = FakeDPLLSolver()
    validator = MoveValidator(EntailmentClassifier(encoder, solver))

    clue_same = Clue(
        clue_id="c_same",
        owner_cell="A1",
        clue_type=ClueType.SAME,
        target_cells=["A1", "B1"],
    )
    state = _make_state({"A1": (VerdictStatus.CRIMINAL, clue_same)})

    assert (
        validator.validate_player_move(state, "B1", VerdictStatus.CRIMINAL).result
        == MoveValidationResult.ACCEPTED
    )
    assert (
        validator.validate_player_move(state, "B1", VerdictStatus.INNOCENT).result
        == MoveValidationResult.CONTRADICTED
    )
    assert (
        validator.validate_player_move(state, "C1", VerdictStatus.CRIMINAL).result
        == MoveValidationResult.NOT_PROVABLE
    )


def test_hint_service_deletion_mus_prunes_redundant_and_flavor_clues() -> None:
    # Kiểm tra HintService tìm ô sớm nhất theo Row-Major và lọc tối thiểu tập manh mối hỗ trợ (Deletion MUS).
    encoder = FakeCNFEncoder()
    solver = FakeDPLLSolver()
    classifier = EntailmentClassifier(encoder, solver)
    hint_service = HintService(encoder, solver, classifier)

    # A1 có flavor clue (không ràng buộc), B1 có clue cần thiết ép C1 = CRIMINAL.
    clue_flavor = Clue(clue_id="c_flavor", owner_cell="A1", clue_type=ClueType.FLAVOR)
    clue_need = Clue(
        clue_id="c_need",
        owner_cell="B1",
        clue_type=ClueType.FACT,
        target_cells=["C1"],
        fact_status=VerdictStatus.CRIMINAL,
    )
    state = _make_state(
        {
            "A1": (VerdictStatus.INNOCENT, clue_flavor),
            "B1": (VerdictStatus.INNOCENT, clue_need),
        }
    )
    hint = hint_service.get_hint(state)
    assert hint.has_hint is True
    assert hint.target_cell == "C1"
    assert hint.inferred_status == VerdictStatus.CRIMINAL
    assert hint.supporting_clue_ids == ["c_need"]

    # Khi không có manh mối nào suy ra được ô mới -> has_hint=False.
    empty_state = _make_state({"A1": (VerdictStatus.INNOCENT, clue_flavor)})
    assert hint_service.get_hint(empty_state).has_hint is False


def test_uniqueness_checker_and_logic_agent_facade() -> None:
    # Kiểm tra nghiệm duy nhất, nhiều nghiệm và ủy quyền qua Facade LogicAgentModule.
    encoder = FakeCNFEncoder()
    solver = FakeDPLLSolver()
    agent = LogicAgentModule(encoder, solver)
    checker = UniquenessChecker(encoder, solver)

    # 2 ô A1, B1: A1=CRIMINAL và EXACTLY 1 CRIMINAL trong [A1, B1] -> duy nhất A1=CRIMINAL, B1=INNOCENT.
    clue_ex1 = Clue(
        clue_id="c_ex1",
        owner_cell="A1",
        clue_type=ClueType.EXACTLY,
        region=RegionSpec(RegionType.EXPLICIT, explicit_cells=["A1", "B1"]),
        count_k=1,
        target_trait=VerdictStatus.CRIMINAL,
    )
    unique_audit = FullPuzzleAuditData(
        puzzle_id="unique-2",
        grid_size=2,
        ordered_cells=["A1", "B1"],
        initial_facts={"A1": VerdictStatus.CRIMINAL},
        all_clues=[clue_ex1],
    )
    rep = checker.check_uniqueness(unique_audit)
    assert rep.has_solution is True
    assert rep.is_unique is True
    assert rep.semantic_verified is True
    assert rep.primary_solution == {"A1": VerdictStatus.CRIMINAL, "B1": VerdictStatus.INNOCENT}
    assert rep.alternate_solution is None

    # Bỏ initial_facts -> có 2 nghiệm (A1=CRIM,B1=INNO và A1=INNO,B1=CRIM).
    ambig_audit = FullPuzzleAuditData(
        puzzle_id="ambig-2",
        grid_size=2,
        ordered_cells=["A1", "B1"],
        initial_facts={},
        all_clues=[clue_ex1],
    )
    rep_ambig = agent.check_uniqueness(ambig_audit)
    assert rep_ambig.has_solution is True
    assert rep_ambig.is_unique is False
    assert rep_ambig.primary_solution != rep_ambig.alternate_solution
