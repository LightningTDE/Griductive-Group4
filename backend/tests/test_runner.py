# Bộ kiểm thử độc lập cho Module 4 - Runner (Mục 4.4 & 4.5), dùng Fake để không bị chặn bởi các module khác.

import json
import pathlib

from common.enums import ClueType, LoopTerminalState, VerdictStatus
from common.models import Clue, DPLLStats, DeductionTraceStep
from fakes import FakeCNFEncoder, FakeDPLLSolver, FakeGameEngine, FakeLogicAgent
from module_runner.deduction_loop import DeductionRunner
from module_runner.experiment_runner import ExperimentRunner
from module_runner.trace_recorder import TraceRecorder


def _build_fake_engine() -> FakeGameEngine:
    # Tạo bàn 3 ô giả lập với A1 mở sẵn và B1, C1 chưa mở.
    clue_a1 = Clue(clue_id="c_A1", owner_cell="A1", clue_type=ClueType.FLAVOR)
    clue_b1 = Clue(clue_id="c_B1", owner_cell="B1", clue_type=ClueType.FLAVOR)
    clue_c1 = Clue(clue_id="c_C1", owner_cell="C1", clue_type=ClueType.FLAVOR)
    return FakeGameEngine(
        puzzle_id="runner-unit",
        ordered_cells=["A1", "B1", "C1"],
        solutions={
            "A1": VerdictStatus.INNOCENT,
            "B1": VerdictStatus.CRIMINAL,
            "C1": VerdictStatus.INNOCENT,
        },
        clues={"A1": clue_a1, "B1": clue_b1, "C1": clue_c1},
        initial_revealed=["A1"],
    )


def test_deduction_runner_solves_board_step_by_step() -> None:
    # Kiểm tra DeductionRunner suy luận tuần tự theo Row-Major tới trạng thái SOLVED.
    engine = _build_fake_engine()
    encoder = FakeCNFEncoder()
    agent = FakeLogicAgent({"B1": VerdictStatus.CRIMINAL, "C1": VerdictStatus.INNOCENT})
    runner = DeductionRunner(engine, encoder, agent)

    terminal, traces, total_stats = runner.run_all(timeout_sec=10.0)
    assert terminal == LoopTerminalState.SOLVED
    assert engine.is_solved() is True
    assert [step.target_cell for step in traces] == ["B1", "C1"]
    assert [step.verdict for step in traces] == [VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT]
    assert total_stats.sat_calls >= 2


def test_deduction_runner_terminal_states_ambiguous_inconsistent_and_timeout() -> None:
    # Kiểm tra các trạng thái kết thúc STUCK_AMBIGUOUS, INCONSISTENT_KB và TIMEOUT.
    encoder = FakeCNFEncoder()

    # STUCK_AMBIGUOUS khi mọi ô đều UNKNOWN.
    t_stuck, steps_stuck, _ = DeductionRunner(
        _build_fake_engine(), encoder, FakeLogicAgent({})
    ).run_all()
    assert t_stuck == LoopTerminalState.STUCK_AMBIGUOUS
    assert steps_stuck == []

    # INCONSISTENT_KB khi phát hiện cơ sở tri thức mâu thuẫn.
    t_inc, _, _ = DeductionRunner(
        _build_fake_engine(), encoder, FakeLogicAgent({"B1": VerdictStatus.INCONSISTENT})
    ).run_all()
    assert t_inc == LoopTerminalState.INCONSISTENT_KB

    # TIMEOUT khi SolverTimeoutError bị ném ra.
    t_to, _, _ = DeductionRunner(
        _build_fake_engine(), encoder, FakeLogicAgent(raise_timeout=True)
    ).run_all(timeout_sec=1.0)
    assert t_to == LoopTerminalState.TIMEOUT


def test_trace_recorder_format_and_save_json(tmp_path: pathlib.Path) -> None:
    # Kiểm tra định dạng bảng văn bản và xuất tệp JSON cho nhật ký trace suy luận.
    steps = [
        DeductionTraceStep(
            step_number=1,
            active_clue_ids=["c_A1"],
            target_cell="B1",
            sat_queries=["KB ^ ~B1 -> UNSAT"],
            verdict=VerdictStatus.CRIMINAL,
            newly_revealed_clue_id="c_B1",
            step_stats=DPLLStats(sat_calls=2, decisions=1, propagations=4, backtracks=0, runtime_sec=0.002),
        )
    ]
    table = TraceRecorder.format_trace_table(steps)
    assert "B1" in table
    assert "CRIMINAL" in table

    out_file = tmp_path / "trace.json"
    TraceRecorder.save_trace_json(steps, str(out_file))
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert isinstance(payload, list)
    assert len(payload) == 1
    assert payload[0]["target_cell"] == "B1"


def test_experiment_runner_evaluates_suite() -> None:
    # Kiểm tra ExperimentRunner tổng hợp ExperimentRow hoàn chỉnh qua các thành phần giả lập.
    encoder = FakeCNFEncoder()
    solver = FakeDPLLSolver()
    agent = FakeLogicAgent({"B1": VerdictStatus.CRIMINAL, "C1": VerdictStatus.INNOCENT}, unique_flag=True)
    exp = ExperimentRunner(lambda _fp: _build_fake_engine(), encoder, solver, agent)

    rows = exp.evaluate_puzzle_suite(["fake_level_1.json", "fake_level_2.json"], timeout_sec=10.0)
    assert len(rows) == 2
    for row in rows:
        assert row.puzzle_id == "runner-unit"
        assert row.terminal_state == LoopTerminalState.SOLVED
        assert row.is_unique_puzzle is True
        assert row.num_deduction_steps == 2
        assert row.sat_calls >= 2
