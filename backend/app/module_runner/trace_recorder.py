# Tiện ích định dạng và xuất nhật ký trace suy luận ra bảng văn bản hoặc tệp JSON.

from enum import Enum
import json
from pathlib import Path
from typing import Any

from common.models import DPLLStats, DeductionTraceStep


class TraceRecorder:
    # Định dạng và lưu trữ danh sách các bước trace suy luận `DeductionTraceStep`.

    @staticmethod
    def _enum_to_str(value: Any) -> str:
        """Chuyển đổi giá trị Enum (hoặc đối tượng bất kỳ) sang chuỗi thuần."""
        return str(value.value) if isinstance(value, Enum) else str(value)

    @staticmethod
    def _serialize_step(step: DeductionTraceStep) -> dict[str, Any]:
        """Chuyển một `DeductionTraceStep` thành dict thuần tương thích JSON."""
        return {
            "step_number": step.step_number,
            "active_clue_ids": list(step.active_clue_ids),
            "target_cell": step.target_cell,
            "sat_queries": list(step.sat_queries),
            "verdict": TraceRecorder._enum_to_str(step.verdict),
            "newly_revealed_clue_id": step.newly_revealed_clue_id,
            "step_stats": {
                "sat_calls": step.step_stats.sat_calls,
                "decisions": step.step_stats.decisions,
                "propagations": step.step_stats.propagations,
                "backtracks": step.step_stats.backtracks,
                "runtime_sec": step.step_stats.runtime_sec,
            },
        }

    @staticmethod
    def format_trace_table(traces: list[DeductionTraceStep]) -> str:
        """Định dạng danh sách bước suy luận thành chuỗi bảng văn bản dễ đọc.

        Parameters
        ----------
        traces : list[DeductionTraceStep]
            Danh sách các bước suy luận theo thứ tự thực hiện.

        Returns
        -------
        str
            Chuỗi bảng trình bày số bước, ô mục tiêu, phán quyết, manh mối mở mới và thống kê.
        """
        headers = [
            "Step",
            "Target",
            "Verdict",
            "New Clue",
            "SAT Calls",
            "Decisions",
            "Propagations",
            "Backtracks",
            "Runtime (s)",
        ]

        rows: list[list[str]] = []
        total_stats = DPLLStats()

        for step in traces:
            stats = step.step_stats
            total_stats.merge(stats)
            rows.append([
                str(step.step_number),
                step.target_cell,
                TraceRecorder._enum_to_str(step.verdict),
                step.newly_revealed_clue_id or "-",
                str(stats.sat_calls),
                str(stats.decisions),
                str(stats.propagations),
                str(stats.backtracks),
                f"{stats.runtime_sec:.4f}",
            ])

        if rows:
            rows.append([
                "TOTAL",
                f"{len(traces)} cells",
                "-",
                "-",
                str(total_stats.sat_calls),
                str(total_stats.decisions),
                str(total_stats.propagations),
                str(total_stats.backtracks),
                f"{total_stats.runtime_sec:.4f}",
            ])
        else:
            rows.append(["(empty)", "-", "-", "-", "0", "0", "0", "0", "0.0000"])

        col_widths = [
            max(len(headers[i]), max(len(row[i]) for row in rows))
            for i in range(len(headers))
        ]

        def _render_row(cells: list[str]) -> str:
            padded = [cells[i].ljust(col_widths[i]) for i in range(len(cells))]
            return "| " + " | ".join(padded) + " |"

        separator = "| " + " | ".join("-" * width for width in col_widths) + " |"
        lines = [_render_row(headers), separator]
        lines.extend(_render_row(row) for row in rows)
        return "\n".join(lines)

    @staticmethod
    def save_trace_json(traces: list[DeductionTraceStep], filepath: str) -> None:
        """Lưu danh sách bước suy luận ra tệp JSON với các enum chuyển đổi sang chuỗi.

        Parameters
        ----------
        traces : list[DeductionTraceStep]
            Danh sách các bước suy luận cần lưu.
        filepath : str
            Đường dẫn tệp JSON đầu ra.

        Returns
        -------
        None
            Ghi trực tiếp nội dung JSON xuống đường dẫn chỉ định.
        """
        payload = [TraceRecorder._serialize_step(step) for step in traces]
        out_path = Path(filepath)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )