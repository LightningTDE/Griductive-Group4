# Bộ kiểm thử tích hợp toàn hệ thống (API FastAPI + 5 module thật + kiểm chứng chéo màn ngẫu nhiên từ Frontend).

import json
import os
import pathlib

from fastapi.testclient import TestClient

from api import create_app
from common.enums import LoopTerminalState, VerdictStatus
from engine.game_engine import GameEngine
from module_agent.logic_agent import LogicAgentModule
from module_cnf.kb_builder import CNFEncoderModule
from module_dpll.dpll_solver import DPLLSolverModule
from module_runner.deduction_loop import DeductionRunner

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_LEVELS_DIR = ROOT_DIR / "resources" / "levels"


def _resolve_levels_dir() -> pathlib.Path:
    # Lấy thư mục màn chơi từ biến môi trường (nếu CI vừa sinh random từ Frontend) hoặc mặc định resources/levels.
    env_dir = os.environ.get("GRIDUCTIVE_TEST_LEVELS_DIR")
    return pathlib.Path(env_dir) if env_dir else DEFAULT_LEVELS_DIR


def test_api_health_endpoint() -> None:
    # Kiểm tra endpoint /api/health hoạt động ổn định ngay cả ở giai đoạn khung ban đầu.
    client = TestClient(create_app())
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_full_pipeline_on_generated_or_saved_levels() -> None:
    # Kiểm chứng chéo toàn bộ 5 module thật trên mọi màn JSON (do Frontend sinh ngẫu nhiên hoặc lưu sẵn).
    levels_dir = _resolve_levels_dir()
    puzzle_files = sorted(levels_dir.glob("*.json"))
    assert len(puzzle_files) > 0, (
        f"No puzzle JSON files found in {levels_dir}. "
        "Run 'npm --prefix frontend run generate:levels' and set GRIDUCTIVE_TEST_LEVELS_DIR."
    )

    encoder = CNFEncoderModule()
    solver = DPLLSolverModule()
    agent = LogicAgentModule(encoder, solver)

    for fp in puzzle_files:
        raw = json.loads(fp.read_text(encoding="utf-8"))
        expected = {cell["cell_id"]: VerdictStatus(cell["solution"]) for cell in raw["cells"]}

        engine = GameEngine()
        engine.load_puzzle(str(fp))

        # 1. Kiểm toán nghiệm duy nhất và xác minh ngữ nghĩa độc lập.
        report = agent.check_uniqueness(engine.export_full_puzzle_for_audit())
        assert report.has_solution is True, f"{fp.name}: no solution"
        assert report.is_unique is True, f"{fp.name}: puzzle is not unique"
        assert report.semantic_verified is True, f"{fp.name}: semantic check failed"
        assert report.primary_solution == expected, f"{fp.name}: audit solution mismatch"

        # 2. Tự động giải tuần tự không đoán mò từ trạng thái ban đầu.
        engine.restart()
        terminal, traces, _stats = DeductionRunner(engine, encoder, agent).run_all(timeout_sec=60.0)
        assert terminal == LoopTerminalState.SOLVED, f"{fp.name}: ended in {terminal}"
        assert engine.is_solved() is True
        assert len(traces) > 0
        assert engine.get_public_state().get_proved_verdicts() == expected


def test_fastapi_gameplay_endpoints_end_to_end(tmp_path: pathlib.Path) -> None:
    # Kiểm tra luồng REST API đầy đủ: register -> hint -> verdict -> auto-step -> audit -> restart -> auto-solve -> save.
    levels_dir = _resolve_levels_dir()
    first_puzzle = sorted(levels_dir.glob("*.json"))[0]
    payload = json.loads(first_puzzle.read_text(encoding="utf-8"))

    client = TestClient(create_app(levels_dir=tmp_path))

    # 1. Register
    reg = client.post("/api/game/register", json=payload)
    assert reg.status_code == 200
    assert reg.json()["is_solved"] is False

    # 2. Hint
    hint = client.post("/api/game/hint")
    assert hint.status_code == 200
    hint_body = hint.json()
    assert hint_body["has_hint"] is True

    # 3. Verdict theo gợi ý (phải ACCEPTED)
    verdict = client.post(
        "/api/game/verdict",
        json={"cell_id": hint_body["target_cell"], "verdict": hint_body["inferred_status"]},
    )
    assert verdict.status_code == 200
    assert verdict.json()["result"] == "ACCEPTED"

    # 4. Auto-step
    step = client.post("/api/game/auto-step")
    assert step.status_code == 200

    # 5. Audit
    audit = client.get("/api/game/audit")
    assert audit.status_code == 200
    assert audit.json()["is_unique"] is True

    # 6. Restart & Auto-solve
    restart = client.post("/api/game/restart")
    assert restart.status_code == 200
    assert restart.json()["is_solved"] is False

    solved = client.post("/api/game/auto-solve")
    assert solved.status_code == 200
    assert solved.json()["terminal_state"] == "SOLVED"
    assert solved.json()["is_solved"] is True

    # 7. Save level
    saved = client.post("/api/game/save")
    assert saved.status_code == 200
    assert (tmp_path / saved.json()["filename"]).exists()
