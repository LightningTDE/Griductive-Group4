# Đánh giá thực nghiệm hàng loạt các tệp màn chơi JSON và tổng hợp chỉ số đo đạc.

from collections.abc import Callable
import csv
from pathlib import Path
import time
from typing import Any

from common.enums import LoopTerminalState
from common.exceptions import SolverTimeoutError
from common.interfaces import (
    ICNFEncoderModule,
    IDPLLSolverModule,
    IGameEngine,
    ILogicAgentModule,
)
from common.models import DPLLStats, ExperimentRow
from module_runner.deduction_loop import DeductionRunner


class ExperimentRunner:
    """Chạy kiểm toán tính duy nhất và vòng lặp tự giải trên tập màn chơi JSON để thu thập số liệu.

    Parameters
    ----------
    engine_factory : Callable[[str], IGameEngine]
        Hàm khởi tạo `IGameEngine` đã nạp sẵn màn chơi từ đường dẫn tệp JSON.
    encoder : ICNFEncoderModule
        Bộ mã hóa CNF dùng để đo kích thước cơ sở tri thức cuối cùng.
    solver : IDPLLSolverModule
        Bộ giải DPLL SAT tham gia đánh giá.
    agent : ILogicAgentModule
        Logic Agent dùng để kiểm toán nghiệm duy nhất và suy luận tự động.

    Attributes
    ----------
    engine_factory : Callable[[str], IGameEngine]
        Hàm tạo engine theo đường dẫn tệp màn chơi.
    encoder : ICNFEncoderModule
        Module mã hóa CNF.
    solver : IDPLLSolverModule
        Module giải SAT.
    agent : ILogicAgentModule
        Logic Agent.
    last_run_details : list[dict[str, Any]]
        Bản ghi chi tiết của đợt chạy gần nhất (tách riêng thống kê Uniqueness Audit
        và Deduction Loop, kèm cờ `semantic_verified`, `metrics_complete` và `error`).
    """

    def __init__(
        self,
        engine_factory: Callable[[str], IGameEngine],
        encoder: ICNFEncoderModule,
        solver: IDPLLSolverModule,
        agent: ILogicAgentModule,
    ) -> None:
        """Khởi tạo bộ chạy thực nghiệm với các thành phần phụ thuộc.

        Parameters
        ----------
        engine_factory : Callable[[str], IGameEngine]
            Hàm tạo engine từ đường dẫn tệp JSON màn chơi.
        encoder : ICNFEncoderModule
            Bộ mã hóa CNF.
        solver : IDPLLSolverModule
            Bộ giải DPLL SAT.
        agent : ILogicAgentModule
            Logic Agent.
        """
        self.engine_factory = engine_factory
        self.encoder = encoder
        self.solver = solver
        self.agent = agent
        self.last_run_details: list[dict[str, Any]] = []

    def evaluate_puzzle_suite(
        self, puzzle_files: list[str], timeout_sec: float = 60.0
    ) -> list[ExperimentRow]:
        """Đánh giá lần lượt danh sách tệp màn chơi và tổng hợp kết quả thành `ExperimentRow`.

        Với từng tệp: kiểm toán nghiệm duy nhất, khởi động lại engine, chạy `DeductionRunner.run_all`,
        đo kích thước CNF cuối cùng và đóng gói toàn bộ thống kê. Mọi trường hợp thất bại hoặc quá hạn
        vẫn được giữ lại trong kết quả thay vì bị loại bỏ.

        Parameters
        ----------
        puzzle_files : list[str]
            Danh sách đường dẫn các tệp JSON màn chơi cần đánh giá.
        timeout_sec : float, optional, default: 60.0
            Ngân sách thời gian chung (tính bằng giây) cho kiểm toán duy nhất và vòng lặp tự giải.

        Returns
        -------
        list[ExperimentRow]
            Danh sách bản ghi tổng hợp chỉ số của từng màn chơi theo thứ tự đầu vào.
        """
        rows: list[ExperimentRow] = []
        details: list[dict[str, Any]] = []

        for filepath in puzzle_files:
            started = time.perf_counter()
            deadline = started + timeout_sec
            engine: IGameEngine | None = None
            audit_stats = DPLLStats()
            audit_runtime = 0.0
            deduction_stats = DPLLStats()
            deduction_runtime = 0.0

            try:
                engine = self.engine_factory(filepath)
                audit_data = engine.export_full_puzzle_for_audit()

                audit_t0 = time.perf_counter()
                uniqueness = self.agent.check_uniqueness(audit_data, deadline=deadline)
                audit_runtime = time.perf_counter() - audit_t0
                audit_stats = uniqueness.stats

                engine.restart()
                remaining = max(0.0, deadline - time.perf_counter())

                deduction_t0 = time.perf_counter()
                deduction = DeductionRunner(engine, self.encoder, self.agent)
                terminal, traces, deduction_stats = deduction.run_all(timeout_sec=remaining)
                deduction_runtime = time.perf_counter() - deduction_t0

                final_state = engine.get_public_state()
                final_kb = self.encoder.build_knowledge_base(final_state)

                total_stats = audit_stats + deduction_stats
                total_runtime = time.perf_counter() - started
                metrics_complete = terminal != LoopTerminalState.TIMEOUT
                error_msg = (
                    None
                    if metrics_complete
                    else f"Deduction timeout after {len(traces)} completed steps"
                )

                row = ExperimentRow(
                    puzzle_id=audit_data.puzzle_id,
                    grid_size=audit_data.grid_size,
                    terminal_state=terminal,
                    is_unique_puzzle=uniqueness.is_unique,
                    num_primary_vars=final_kb.num_primary_vars,
                    num_aux_vars=final_kb.num_aux_vars,
                    num_clauses_final=final_kb.num_clauses,
                    num_deduction_steps=len(traces),
                    sat_calls=total_stats.sat_calls,
                    decisions=total_stats.decisions,
                    propagations=total_stats.propagations,
                    backtracks=total_stats.backtracks,
                    total_runtime_sec=total_runtime,
                )
                rows.append(row)
                details.append(
                    {
                        "source_file": str(filepath),
                        "puzzle_id": row.puzzle_id,
                        "grid_size": row.grid_size,
                        "grid_width": final_state.grid_width,
                        "grid_height": final_state.grid_height,
                        "terminal_state": row.terminal_state.value,
                        "has_solution": uniqueness.has_solution,
                        "is_unique_puzzle": uniqueness.is_unique,
                        "semantic_verified": uniqueness.semantic_verified,
                        "num_primary_vars": row.num_primary_vars,
                        "num_aux_vars": row.num_aux_vars,
                        "num_clauses_final": row.num_clauses_final,
                        "num_deduction_steps": row.num_deduction_steps,
                        "sat_calls": row.sat_calls,
                        "decisions": row.decisions,
                        "propagations": row.propagations,
                        "backtracks": row.backtracks,
                        "total_runtime_sec": row.total_runtime_sec,
                        "audit_sat_calls": audit_stats.sat_calls,
                        "audit_decisions": audit_stats.decisions,
                        "audit_propagations": audit_stats.propagations,
                        "audit_backtracks": audit_stats.backtracks,
                        "audit_runtime_sec": audit_runtime,
                        "deduction_sat_calls": deduction_stats.sat_calls,
                        "deduction_decisions": deduction_stats.decisions,
                        "deduction_propagations": deduction_stats.propagations,
                        "deduction_backtracks": deduction_stats.backtracks,
                        "deduction_runtime_sec": deduction_runtime,
                        "metrics_complete": metrics_complete,
                        "error": error_msg or "",
                    }
                )
            except SolverTimeoutError as exc:
                row, detail = self._build_failure_entry(
                    filepath=filepath,
                    engine=engine,
                    terminal=LoopTerminalState.TIMEOUT,
                    status_label=LoopTerminalState.TIMEOUT.value,
                    started=started,
                    error=str(exc) or "SolverTimeoutError",
                    audit_stats=audit_stats,
                    audit_runtime=audit_runtime,
                )
                rows.append(row)
                details.append(detail)
            except Exception as exc:
                row, detail = self._build_failure_entry(
                    filepath=filepath,
                    engine=engine,
                    terminal=LoopTerminalState.INCONSISTENT_KB,
                    status_label="ERROR",
                    started=started,
                    error=f"{type(exc).__name__}: {exc}",
                    audit_stats=audit_stats,
                    audit_runtime=audit_runtime,
                )
                rows.append(row)
                details.append(detail)

        self.last_run_details = details
        return rows

    def _build_failure_entry(
        self,
        filepath: str,
        engine: IGameEngine | None,
        terminal: LoopTerminalState,
        status_label: str,
        started: float,
        error: str,
        audit_stats: DPLLStats,
        audit_runtime: float,
    ) -> tuple[ExperimentRow, dict[str, Any]]:
        """Tạo bản ghi thất bại hoặc quá hạn mà không loại bỏ màn chơi khỏi bảng kết quả."""
        puzzle_id = Path(filepath).stem
        grid_size = 0
        grid_width = 0
        grid_height = 0
        primary = 0
        auxiliary = 0
        clauses = 0

        if engine is not None:
            try:
                state = engine.get_public_state()
                puzzle_id = state.puzzle_id
                grid_size = state.grid_size
                grid_width = state.grid_width
                grid_height = state.grid_height
                kb = self.encoder.build_knowledge_base(state)
                primary = kb.num_primary_vars
                auxiliary = kb.num_aux_vars
                clauses = kb.num_clauses
            except Exception:
                pass

        elapsed = time.perf_counter() - started
        row = ExperimentRow(
            puzzle_id=puzzle_id,
            grid_size=grid_size,
            terminal_state=terminal,
            is_unique_puzzle=False,
            num_primary_vars=primary,
            num_aux_vars=auxiliary,
            num_clauses_final=clauses,
            num_deduction_steps=0,
            sat_calls=audit_stats.sat_calls,
            decisions=audit_stats.decisions,
            propagations=audit_stats.propagations,
            backtracks=audit_stats.backtracks,
            total_runtime_sec=elapsed,
        )
        detail = {
            "source_file": str(filepath),
            "puzzle_id": puzzle_id,
            "grid_size": grid_size,
            "grid_width": grid_width,
            "grid_height": grid_height,
            "terminal_state": status_label,
            "has_solution": False,
            "is_unique_puzzle": False,
            "semantic_verified": False,
            "num_primary_vars": primary,
            "num_aux_vars": auxiliary,
            "num_clauses_final": clauses,
            "num_deduction_steps": 0,
            "sat_calls": audit_stats.sat_calls,
            "decisions": audit_stats.decisions,
            "propagations": audit_stats.propagations,
            "backtracks": audit_stats.backtracks,
            "total_runtime_sec": elapsed,
            "audit_sat_calls": audit_stats.sat_calls,
            "audit_decisions": audit_stats.decisions,
            "audit_propagations": audit_stats.propagations,
            "audit_backtracks": audit_stats.backtracks,
            "audit_runtime_sec": audit_runtime,
            "deduction_sat_calls": 0,
            "deduction_decisions": 0,
            "deduction_propagations": 0,
            "deduction_backtracks": 0,
            "deduction_runtime_sec": 0.0,
            "metrics_complete": False,
            "error": error,
        }
        return row, detail

    @staticmethod
    def save_csv(
        rows: list[ExperimentRow],
        filepath: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        """Lưu toàn bộ dòng kết quả thực nghiệm (bao gồm cả failure/timeout) ra tệp CSV."""
        out_path = Path(filepath)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        if details is not None and len(details) == len(rows) and details:
            fieldnames = list(details[0].keys())
            with out_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(details)
            return

        fieldnames = [
            "puzzle_id",
            "grid_size",
            "terminal_state",
            "is_unique_puzzle",
            "num_primary_vars",
            "num_aux_vars",
            "num_clauses_final",
            "num_deduction_steps",
            "sat_calls",
            "decisions",
            "propagations",
            "backtracks",
            "total_runtime_sec",
        ]
        with out_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        "puzzle_id": row.puzzle_id,
                        "grid_size": row.grid_size,
                        "terminal_state": row.terminal_state.value,
                        "is_unique_puzzle": row.is_unique_puzzle,
                        "num_primary_vars": row.num_primary_vars,
                        "num_aux_vars": row.num_aux_vars,
                        "num_clauses_final": row.num_clauses_final,
                        "num_deduction_steps": row.num_deduction_steps,
                        "sat_calls": row.sat_calls,
                        "decisions": row.decisions,
                        "propagations": row.propagations,
                        "backtracks": row.backtracks,
                        "total_runtime_sec": row.total_runtime_sec,
                    }
                )

    @staticmethod
    def save_markdown(
        rows: list[ExperimentRow],
        filepath: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        """Xuất bảng Markdown phục vụ báo cáo mà không loại bỏ các ca thất bại hoặc quá hạn."""
        out_path = Path(filepath)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        def _esc(val: object) -> str:
            return str(val).replace("|", "\\|").replace("\n", " ")

        header = (
            "| Puzzle | N | State | Unique | Vars (P/A) | Clauses | "
            "Steps | SAT | Dec | Prop | Back | Time (s) | Error |"
        )
        separator = "|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"
        lines = ["# Griductive Experiment Results", "", header, separator]

        for idx, row in enumerate(rows):
            detail = details[idx] if details and idx < len(details) else None
            state_label = detail["terminal_state"] if detail else row.terminal_state.value
            error_text = _esc(detail.get("error", "")) if detail else ""
            lines.append(
                f"| {_esc(row.puzzle_id)} | {row.grid_size} | {state_label} | "
                f"{row.is_unique_puzzle} | {row.num_primary_vars}/{row.num_aux_vars} | "
                f"{row.num_clauses_final} | {row.num_deduction_steps} | "
                f"{row.sat_calls} | {row.decisions} | {row.propagations} | "
                f"{row.backtracks} | {row.total_runtime_sec:.6f} | {error_text} |"
            )

        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
