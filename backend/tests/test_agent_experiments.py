# Bộ kiểm thử bổ sung cho Mục 4.4 (1) và Mục 4.5 (chạy độc lập bằng fakes.py).

from pathlib import Path
import sys
import tempfile
import time
import unittest

TESTS_DIR = Path(__file__).resolve().parent
APP_DIR = TESTS_DIR.parent / "app"
for path in (str(APP_DIR), str(TESTS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from common.enums import (  # noqa: E402
    ClueType,
    LoopTerminalState,
    MoveValidationResult,
    RegionType,
    VerdictStatus,
)
from common.exceptions import InvalidClueError, SolverTimeoutError  # noqa: E402
from common.models import (  # noqa: E402
    CharacterCardPublic,
    Clue,
    PublicKnowledgeState,
    RegionSpec,
)
from fakes import (  # noqa: E402
    FakeCNFEncoder,
    FakeDPLLSolver,
    FakeGameEngine,
    FakeLogicAgent,
)
from module_agent.entailment_classifier import EntailmentClassifier  # noqa: E402
from module_agent.hint_service import HintService  # noqa: E402
from module_agent.move_validator import MoveValidator  # noqa: E402
from module_runner.experiment_runner import ExperimentRunner  # noqa: E402


def _make_state(
    revealed: dict[str, tuple[VerdictStatus, Clue | None]],
    ordered_cells: list[str] | None = None,
) -> PublicKnowledgeState:
    cells = ordered_cells or ["A1", "B1", "C1", "D1"]
    cards: dict[str, CharacterCardPublic] = {}
    for cid in cells:
        if cid in revealed:
            status, clue = revealed[cid]
            cards[cid] = CharacterCardPublic(
                cell_id=cid,
                name=f"Person {cid}",
                profession="Cook",
                is_revealed=True,
                known_status=status,
                revealed_clue=clue,
            )
        else:
            cards[cid] = CharacterCardPublic(
                cell_id=cid,
                name=f"Person {cid}",
                profession="Cook",
                is_revealed=False,
            )
    return PublicKnowledgeState(
        puzzle_id="agent-exp-unit",
        grid_size=len(cells),
        ordered_cells=cells,
        cards=cards,
        grid_width=len(cells),
        grid_height=1,
    )


class EntailmentClassifierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.encoder = FakeCNFEncoder()
        self.solver = FakeDPLLSolver()
        self.classifier = EntailmentClassifier(self.encoder, self.solver)

    def test_unknown_cell_raises_invalid_clue_error(self) -> None:
        state = _make_state({"A1": (VerdictStatus.CRIMINAL, None)})
        with self.assertRaises(InvalidClueError):
            self.classifier.classify_character(state, "Z9")

    def test_expired_deadline_raises_timeout(self) -> None:
        state = _make_state({"A1": (VerdictStatus.CRIMINAL, None)})
        with self.assertRaises(SolverTimeoutError):
            self.classifier.classify_character(
                state,
                "B1",
                deadline=time.perf_counter() - 1.0,
            )

    def test_classify_all_unresolved_reuses_inconsistency_without_extra_calls(self) -> None:
        bad_clue = Clue(
            clue_id="c_bad",
            owner_cell="A1",
            clue_type=ClueType.FACT,
            target_cells=["A1"],
            fact_status=VerdictStatus.INNOCENT,
        )
        state = _make_state({"A1": (VerdictStatus.CRIMINAL, bad_clue)})
        res = self.classifier.classify_all_unresolved(state)
        self.assertEqual(list(res.keys()), ["B1", "C1", "D1"])
        self.assertEqual(res["B1"].status, VerdictStatus.INCONSISTENT)
        self.assertEqual(res["C1"].status, VerdictStatus.INCONSISTENT)
        self.assertEqual(res["D1"].status, VerdictStatus.INCONSISTENT)
        self.assertEqual(res["B1"].stats.sat_calls, 1)
        self.assertEqual(res["C1"].stats.sat_calls, 0)
        self.assertEqual(res["D1"].stats.sat_calls, 0)


class MoveValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.encoder = FakeCNFEncoder()
        self.solver = FakeDPLLSolver()
        self.validator = MoveValidator(EntailmentClassifier(self.encoder, self.solver))

    def test_rejects_invalid_verdict_and_revealed_cell(self) -> None:
        state = _make_state({"A1": (VerdictStatus.CRIMINAL, None)})
        with self.assertRaises(ValueError):
            self.validator.validate_player_move(state, "B1", VerdictStatus.UNKNOWN)
        with self.assertRaises(InvalidClueError):
            self.validator.validate_player_move(state, "A1", VerdictStatus.CRIMINAL)
        with self.assertRaises(InvalidClueError):
            self.validator.validate_player_move(state, "Z9", VerdictStatus.CRIMINAL)

    def test_inconsistent_kb_returns_inconsistent_result(self) -> None:
        bad_clue = Clue(
            clue_id="c_bad",
            owner_cell="A1",
            clue_type=ClueType.FACT,
            target_cells=["A1"],
            fact_status=VerdictStatus.INNOCENT,
        )
        state = _make_state({"A1": (VerdictStatus.CRIMINAL, bad_clue)})
        resp = self.validator.validate_player_move(state, "B1", VerdictStatus.CRIMINAL)
        self.assertEqual(resp.result, MoveValidationResult.INCONSISTENT)
        self.assertEqual(resp.forced_status, VerdictStatus.INCONSISTENT)


class HintServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.encoder = FakeCNFEncoder()
        self.solver = FakeDPLLSolver()
        self.classifier = EntailmentClassifier(self.encoder, self.solver)
        self.hint_service = HintService(self.encoder, self.solver, self.classifier)

    def test_deletion_mus_keeps_jointly_required_clues_and_prunes_redundant(self) -> None:
        # Cần kết hợp c_req1 và c_req2 để suy ra B1=CRIMINAL; c_extra và c_flavor dư thừa phải bị loại.
        c_req1 = Clue(
            clue_id="c_req1",
            owner_cell="A1",
            clue_type=ClueType.EXACTLY,
            region=RegionSpec(RegionType.EXPLICIT, explicit_cells=["B1", "C1"]),
            count_k=1,
            target_trait=VerdictStatus.CRIMINAL,
        )
        c_req2 = Clue(
            clue_id="c_req2",
            owner_cell="A2",
            clue_type=ClueType.DIFFERENT,
            target_cells=["A1", "C1"],
        )
        c_extra = Clue(
            clue_id="c_extra",
            owner_cell="A3",
            clue_type=ClueType.SAME,
            target_cells=["A1", "D1"],
        )
        c_flavor = Clue(clue_id="c_flavor", owner_cell="A4", clue_type=ClueType.FLAVOR)
        state = _make_state(
            {
                "A1": (VerdictStatus.CRIMINAL, c_req1),
                "A2": (VerdictStatus.INNOCENT, c_req2),
                "A3": (VerdictStatus.INNOCENT, c_extra),
                "A4": (VerdictStatus.INNOCENT, c_flavor),
            },
            ordered_cells=["A1", "B1", "C1", "D1", "A2", "A3", "A4"],
        )

        hint = self.hint_service.get_hint(state)
        self.assertTrue(hint.has_hint)
        self.assertEqual(hint.target_cell, "B1")
        self.assertEqual(hint.inferred_status, VerdictStatus.CRIMINAL)
        self.assertEqual(set(hint.supporting_clue_ids), {"c_req1", "c_req2"})
        self.assertEqual(hint.referenced_cells, ["A1", "B1", "C1"])

    def test_hint_returns_false_when_solved_or_inconsistent(self) -> None:
        solved_state = _make_state(
            {
                "A1": (VerdictStatus.CRIMINAL, None),
                "B1": (VerdictStatus.INNOCENT, None),
            },
            ordered_cells=["A1", "B1"],
        )
        self.assertFalse(self.hint_service.get_hint(solved_state).has_hint)

        bad_clue = Clue(
            clue_id="c_bad",
            owner_cell="A1",
            clue_type=ClueType.FACT,
            target_cells=["A1"],
            fact_status=VerdictStatus.INNOCENT,
        )
        inc_state = _make_state({"A1": (VerdictStatus.CRIMINAL, bad_clue)})
        self.assertFalse(self.hint_service.get_hint(inc_state).has_hint)


class ExperimentRunnerTests(unittest.TestCase):
    @staticmethod
    def _make_fake_engine(puzzle_id: str = "exp-unit") -> FakeGameEngine:
        return FakeGameEngine(
            puzzle_id=puzzle_id,
            ordered_cells=["A1", "B1", "C1"],
            solutions={
                "A1": VerdictStatus.INNOCENT,
                "B1": VerdictStatus.CRIMINAL,
                "C1": VerdictStatus.INNOCENT,
            },
            clues={
                "A1": Clue(clue_id="c_A1", owner_cell="A1", clue_type=ClueType.FLAVOR),
                "B1": Clue(clue_id="c_B1", owner_cell="B1", clue_type=ClueType.FLAVOR),
                "C1": Clue(clue_id="c_C1", owner_cell="C1", clue_type=ClueType.FLAVOR),
            },
            initial_revealed=["A1"],
        )

    def test_preserves_solved_timeout_and_error_cases_and_exports_files(self) -> None:
        encoder = FakeCNFEncoder()
        solver = FakeDPLLSolver()
        agent = FakeLogicAgent(
            {"B1": VerdictStatus.CRIMINAL, "C1": VerdictStatus.INNOCENT},
            unique_flag=True,
        )

        def factory(filepath: str) -> FakeGameEngine:
            if filepath.endswith("corrupt.json"):
                raise ValueError("Invalid JSON format")
            return self._make_fake_engine(Path(filepath).stem)

        runner = ExperimentRunner(factory, encoder, solver, agent)
        rows = runner.evaluate_puzzle_suite(["good.json", "corrupt.json"], timeout_sec=10.0)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(runner.last_run_details), 2)
        self.assertEqual(rows[0].terminal_state, LoopTerminalState.SOLVED)
        self.assertTrue(runner.last_run_details[0]["metrics_complete"])
        self.assertGreaterEqual(runner.last_run_details[0]["audit_sat_calls"], 1)
        self.assertGreaterEqual(runner.last_run_details[0]["deduction_sat_calls"], 2)

        self.assertEqual(runner.last_run_details[1]["terminal_state"], "ERROR")
        self.assertFalse(runner.last_run_details[1]["metrics_complete"])
        self.assertIn("Invalid JSON format", runner.last_run_details[1]["error"])

        # Kiểm tra ca TIMEOUT không bị loại bỏ.
        timeout_agent = FakeLogicAgent({}, raise_timeout=True)
        timeout_runner = ExperimentRunner(
            lambda _fp: self._make_fake_engine("timeout-case"),
            encoder,
            solver,
            timeout_agent,
        )
        t_rows = timeout_runner.evaluate_puzzle_suite(["timeout.json"], timeout_sec=1.0)
        self.assertEqual(len(t_rows), 1)
        self.assertEqual(t_rows[0].terminal_state, LoopTerminalState.TIMEOUT)
        self.assertFalse(timeout_runner.last_run_details[0]["metrics_complete"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "results.csv"
            md_path = Path(tmp_dir) / "results.md"
            ExperimentRunner.save_csv(rows, str(csv_path), details=runner.last_run_details)
            ExperimentRunner.save_markdown(rows, str(md_path), details=runner.last_run_details)
            csv_text = csv_path.read_text(encoding="utf-8")
            md_text = md_path.read_text(encoding="utf-8")
            self.assertIn("audit_sat_calls", csv_text)
            self.assertIn("Invalid JSON format", csv_text)
            self.assertIn("good", md_text)
            self.assertIn("ERROR", md_text)


if __name__ == "__main__":
    unittest.main()
