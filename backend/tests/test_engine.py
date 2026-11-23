# Bộ kiểm thử độc lập cho Module Engine (Mục 4.1): nạp màn chơi, Information Hiding và vòng đời bàn chơi.

import json
import pathlib
from typing import Any

import pytest

from common.enums import VerdictStatus
from common.exceptions import InvalidClueError
from engine.game_engine import GameEngine


def _make_sample_3x3_payload() -> dict[str, Any]:
    # Tạo dữ liệu màn chơi 3x3 tự chứa (không phụ thuộc tệp trong resources/levels).
    return {
        "puzzle_id": "unit-3x3-fixture",
        "level": "3x3",
        "seed": 1001,
        "title": "Unit 3x3 Fixture",
        "grid_size": 3,
        "grid_width": 3,
        "grid_height": 3,
        "cells": [
            {
                "cell_id": "A1",
                "name": "Cody",
                "profession": "Cook",
                "is_initial": False,
                "solution": "INNOCENT",
                "clue": {
                    "clue_id": "clue_A1",
                    "owner_cell": "A1",
                    "clue_type": "EXACTLY",
                    "region": {"region_type": "COL", "col_letter": "A"},
                    "count_k": 3,
                    "target_trait": "INNOCENT",
                    "display_text": "Exactly 3 innocents in column A",
                },
            },
            {
                "cell_id": "B1",
                "name": "Zane",
                "profession": "Operator",
                "is_initial": False,
                "solution": "CRIMINAL",
                "clue": {
                    "clue_id": "clue_B1",
                    "owner_cell": "B1",
                    "clue_type": "FACT",
                    "target_cells": ["A1"],
                    "fact_status": "INNOCENT",
                    "display_text": "Cody is innocent",
                },
            },
            {
                "cell_id": "C1",
                "name": "Uma",
                "profession": "Guard",
                "is_initial": True,
                "solution": "INNOCENT",
                "clue": {
                    "clue_id": "clue_C1",
                    "owner_cell": "C1",
                    "clue_type": "EXACTLY",
                    "region": {"region_type": "NEIGHBORS", "center_cell": "A3"},
                    "count_k": 3,
                    "target_trait": "INNOCENT",
                    "display_text": "Xena has exactly 3 innocent neighbors",
                },
            },
            {
                "cell_id": "A2",
                "name": "Senna",
                "profession": "Cook",
                "is_initial": False,
                "solution": "INNOCENT",
                "clue": {"clue_id": "clue_A2", "owner_cell": "A2", "clue_type": "FLAVOR", "display_text": "Quiet."},
            },
            {
                "cell_id": "B2",
                "name": "Liam",
                "profession": "Operator",
                "is_initial": False,
                "solution": "INNOCENT",
                "clue": {"clue_id": "clue_B2", "owner_cell": "B2", "clue_type": "FLAVOR", "display_text": "Quiet."},
            },
            {
                "cell_id": "C2",
                "name": "Jonas",
                "profession": "Guard",
                "is_initial": False,
                "solution": "CRIMINAL",
                "clue": {"clue_id": "clue_C2", "owner_cell": "C2", "clue_type": "FLAVOR", "display_text": "Quiet."},
            },
            {
                "cell_id": "A3",
                "name": "Xena",
                "profession": "Cook",
                "is_initial": False,
                "solution": "INNOCENT",
                "clue": {"clue_id": "clue_A3", "owner_cell": "A3", "clue_type": "FLAVOR", "display_text": "Quiet."},
            },
            {
                "cell_id": "B3",
                "name": "Mona",
                "profession": "Operator",
                "is_initial": False,
                "solution": "INNOCENT",
                "clue": {"clue_id": "clue_B3", "owner_cell": "B3", "clue_type": "FLAVOR", "display_text": "Quiet."},
            },
            {
                "cell_id": "C3",
                "name": "Ada",
                "profession": "Guard",
                "is_initial": False,
                "solution": "CRIMINAL",
                "clue": {"clue_id": "clue_C3", "owner_cell": "C3", "clue_type": "FLAVOR", "display_text": "Quiet."},
            },
        ],
    }


def _make_sample_3x4_payload() -> dict[str, Any]:
    # Tạo dữ liệu màn chơi lưới chữ nhật 3x4 tự chứa gồm 12 ô theo thứ tự Row-Major.
    cols = ["A", "B", "C"]
    cells: list[dict[str, Any]] = []
    for row in range(1, 5):
        for col in cols:
            cid = f"{col}{row}"
            cells.append(
                {
                    "cell_id": cid,
                    "name": f"Suspect_{cid}",
                    "profession": "Cook" if col == "A" else "Guard",
                    "is_initial": (cid == "A1"),
                    "solution": "INNOCENT" if (row % 2 == 1) else "CRIMINAL",
                    "clue": {
                        "clue_id": f"clue_{cid}",
                        "owner_cell": cid,
                        "clue_type": "FLAVOR",
                        "display_text": "Fixture clue",
                    },
                }
            )
    return {
        "puzzle_id": "unit-3x4-fixture",
        "level": "3x4",
        "seed": 1002,
        "title": "Unit 3x4 Fixture",
        "grid_size": 4,
        "grid_width": 3,
        "grid_height": 4,
        "cells": cells,
    }


def test_load_square_3x3_and_information_hiding(tmp_path: pathlib.Path) -> None:
    # Kiểm tra nạp tệp JSON 3x3 và bảo đảm mọi ô chưa lật không lộ trạng thái hay manh mối.
    puzzle_file = tmp_path / "3x3_fixture.json"
    puzzle_file.write_text(json.dumps(_make_sample_3x3_payload()), encoding="utf-8")

    engine = GameEngine()
    engine.load_puzzle(str(puzzle_file))

    state = engine.get_public_state()
    assert state.puzzle_id == "unit-3x3-fixture"
    assert state.ordered_cells == ["A1", "B1", "C1", "A2", "B2", "C2", "A3", "B3", "C3"]
    assert not engine.is_solved()

    # C1 là ô mở ban đầu; 8 ô còn lại phải bị ẩn hoàn toàn.
    assert state.cards["C1"].is_revealed is True
    assert state.cards["C1"].known_status == VerdictStatus.INNOCENT
    assert state.cards["C1"].revealed_clue is not None

    for cid in state.ordered_cells:
        if cid == "C1":
            continue
        card = state.cards[cid]
        assert card.is_revealed is False
        assert card.known_status is None
        assert card.revealed_clue is None


def test_load_rectangular_3x4_grid(tmp_path: pathlib.Path) -> None:
    # Kiểm tra hỗ trợ lưới chữ nhật 3x4 theo đúng thứ tự Row-Major 12 ô.
    puzzle_file = tmp_path / "3x4_fixture.json"
    puzzle_file.write_text(json.dumps(_make_sample_3x4_payload()), encoding="utf-8")

    engine = GameEngine()
    engine.load_puzzle(str(puzzle_file))

    state = engine.get_public_state()
    assert len(state.ordered_cells) == 12
    assert state.grid_width == 3
    assert state.grid_height == 4
    assert state.ordered_cells[:4] == ["A1", "B1", "C1", "A2"]
    assert state.ordered_cells[-1] == "C4"


def test_apply_forced_verdict_restart_and_solved() -> None:
    # Kiểm tra lật từng ô tới trạng thái hoàn thành và đặt lại về trạng thái khởi đầu.
    payload = _make_sample_3x3_payload()
    engine = GameEngine()
    engine.load_from_dict(payload)

    audit = engine.export_full_puzzle_for_audit()
    assert len(audit.ordered_cells) == 9
    assert len(audit.all_clues) >= 1

    raw = engine.export_raw_puzzle_dict()
    assert raw["puzzle_id"] == "unit-3x3-fixture"
    solutions = {cell["cell_id"]: VerdictStatus(cell["solution"]) for cell in raw["cells"]}

    for cid in engine.get_public_state().get_unsolved_cells():
        revealed_clue = engine.apply_forced_verdict(cid, solutions[cid])
        assert engine.get_public_state().cards[cid].is_revealed is True
        assert engine.get_public_state().cards[cid].known_status == solutions[cid]
        assert engine.get_public_state().cards[cid].revealed_clue == revealed_clue

    assert engine.is_solved() is True

    engine.restart()
    assert engine.is_solved() is False
    assert list(engine.get_public_state().get_proved_verdicts().keys()) == ["C1"]


def test_invalid_puzzle_dict_raises_invalid_clue_error() -> None:
    # Kiểm tra ném InvalidClueError khi dữ liệu màn chơi đầu vào bị thiếu hoặc sai cấu trúc.
    engine = GameEngine()
    with pytest.raises(InvalidClueError):
        engine.load_from_dict({"puzzle_id": "broken", "grid_width": 0, "grid_height": 0, "cells": []})
