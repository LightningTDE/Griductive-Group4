# Script chạy thực nghiệm Mục 4.5 trên bộ màn cố định và xuất CSV, Markdown, trace JSON, biểu đồ SVG.

from __future__ import annotations

import argparse
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "backend" / "app"


def _git_provenance() -> tuple[str | None, bool | None]:
    """Return the current commit and whether the worktree is dirty before export."""
    try:
        sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=ROOT, text=True
        )
        return sha, bool(status.strip())
    except (OSError, subprocess.CalledProcessError):
        return None, None


def _setup_sys_path(pipeline_dir: Path | None) -> None:
    if str(APP_DIR) not in sys.path:
        sys.path.insert(0, str(APP_DIR))
    if pipeline_dir is not None:
        resolved = pipeline_dir.resolve()
        if not resolved.exists():
            raise SystemExit(f"Không tìm thấy thư mục pipeline: {resolved}")
        sys.path.insert(0, str(resolved))


def _sort_puzzle_path(path: Path) -> tuple[int, int, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    w = int(data.get("grid_width", data.get("grid_size", 0)))
    h = int(data.get("grid_height", data.get("grid_size", 0)))
    return (w * h, w, path.name)


def _build_edge_cases(stress_5x5_path: Path) -> list[tuple[str, dict[str, Any] | str, float]]:
    # Tạo 3 ca kiểm thử biên: màn mơ hồ (STUCK_AMBIGUOUS), file JSON lỗi (ERROR), và quá hạn (TIMEOUT).
    coords = [f"{chr(ord('A') + c)}{r}" for r in range(1, 4) for c in range(3)]
    ambig_cells = []
    for idx, cid in enumerate(coords):
        sol = "CRIMINAL" if idx in (0, 4) else "INNOCENT"
        if cid == "A1":
            clue = {
                "clue_id": "clue_A1",
                "owner_cell": "A1",
                "clue_type": "AT_LEAST",
                "region": {"region_type": "ROW", "row_index": 1},
                "count_k": 1,
                "target_trait": "CRIMINAL",
                "display_text": "At least 1 criminal in row 1",
            }
        else:
            clue = {
                "clue_id": f"clue_{cid}",
                "owner_cell": cid,
                "clue_type": "FLAVOR",
                "display_text": "No additional constraint",
            }
        ambig_cells.append(
            {
                "cell_id": cid,
                "name": f"Person {cid}",
                "profession": "Clerk",
                "is_initial": cid == "A1",
                "solution": sol,
                "clue": clue,
            }
        )

    ambig_puzzle = {
        "puzzle_id": "edge-ambiguous-3x3",
        "level": "3x3",
        "seed": 990001,
        "title": "Ambiguous 3x3",
        "grid_size": 3,
        "grid_width": 3,
        "grid_height": 3,
        "cells": ambig_cells,
    }

    timeout_puzzle = json.loads(stress_5x5_path.read_text(encoding="utf-8"))
    timeout_puzzle["puzzle_id"] = "edge-timeout-5x5"

    return [
        ("edge-ambiguous-3x3.json", ambig_puzzle, 60.0),
        ("edge-corrupt-input.json", "{invalid json", 60.0),
        ("edge-timeout-5x5.json", timeout_puzzle, 1e-6),
    ]


def _render_scaling_svg(summary: list[dict[str, Any]], out_path: Path) -> None:
    # Biểu đồ cột so sánh số mệnh đề CNF cuối và tổng số lần gọi SAT theo từng màn chơi.
    width, height = 900, 430
    ml, mr, mt, mb = 65, 35, 58, 102
    pw, ph = width - ml - mr, height - mt - mb

    max_val = max(max(int(r["num_clauses_final"]), int(r["sat_calls"])) for r in summary)
    max_y = max(100, ((max_val + 99) // 100) * 100)
    group_w = pw / max(len(summary), 1)
    bar_w = min(24, group_w * 0.34)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#1f2937}.t{font-size:15px;font-weight:700}.s{font-size:11px;fill:#6b7280}.a{font-size:10px;fill:#4b5563}.v{font-size:9px;font-weight:600}</style>',
        '<text x="65" y="26" class="t">So sánh số mệnh đề CNF và tổng số truy vấn SAT</text>',
        '<text x="65" y="43" class="s">Bộ 10 màn chơi cố định (3×3, 3×4, 4×4, 5×5)</text>',
        f'<rect x="{width - 265}" y="16" width="12" height="12" fill="#2563eb"/>',
        f'<text x="{width - 248}" y="26" class="a">CNF Clauses</text>',
        f'<rect x="{width - 145}" y="16" width="12" height="12" fill="#f59e0b"/>',
        f'<text x="{width - 128}" y="26" class="a">SAT Calls</text>',
    ]

    for step in range(6):
        yv = int(max_y * step / 5)
        yp = mt + ph - (ph * step / 5)
        lines.append(f'<line x1="{ml}" y1="{yp:.1f}" x2="{width - mr}" y2="{yp:.1f}" stroke="#e5e7eb"/>')
        lines.append(f'<text x="{ml - 8}" y="{yp + 3:.1f}" text-anchor="end" class="a">{yv}</text>')

    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="#374151"/>')
    lines.append(f'<line x1="{ml}" y1="{mt + ph}" x2="{width - mr}" y2="{mt + ph}" stroke="#374151"/>')

    for i, r in enumerate(summary):
        cx = ml + group_w * (i + 0.5)
        cl, sat = int(r["num_clauses_final"]), int(r["sat_calls"])
        h1, h2 = ph * cl / max_y, ph * sat / max_y
        x1, y1 = cx - bar_w - 2, mt + ph - h1
        x2, y2 = cx + 2, mt + ph - h2

        lines.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{bar_w:.1f}" height="{h1:.1f}" fill="#2563eb"/>')
        lines.append(f'<text x="{x1 + bar_w / 2:.1f}" y="{y1 - 4:.1f}" text-anchor="middle" class="v">{cl}</text>')
        lines.append(f'<rect x="{x2:.1f}" y="{y2:.1f}" width="{bar_w:.1f}" height="{h2:.1f}" fill="#f59e0b"/>')
        lines.append(f'<text x="{x2 + bar_w / 2:.1f}" y="{y2 - 4:.1f}" text-anchor="middle" class="v">{sat}</text>')
        lines.append(
            f'<text x="{cx:.1f}" y="{mt + ph + 16}" text-anchor="end" transform="rotate(-28 {cx:.1f} {mt + ph + 16})" class="a">{r["puzzle_id"]}</text>'
        )

    lines.append("</svg>")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _render_runtime_svg(summary: list[dict[str, Any]], out_path: Path) -> None:
    # Biểu đồ ngang biểu diễn thời gian trung vị (ms) tách theo Audit và Deduction Loop.
    width, row_h = 900, 32
    ml, mr, mt, mb = 155, 110, 62, 56
    pw, ph = width - ml - mr, row_h * len(summary)
    height = mt + ph + mb

    max_ms = max(float(r["median_runtime_sec"]) * 1000.0 for r in summary)
    max_x = max(10.0, ((int(max_ms) // 25) + 1) * 25.0)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#1f2937}.t{font-size:15px;font-weight:700}.s{font-size:11px;fill:#6b7280}.a{font-size:10px;fill:#4b5563}.v{font-size:10px;font-weight:600}</style>',
        '<text x="24" y="26" class="t">Thời gian chạy trung vị (ms): Uniqueness Audit vs Deduction Loop</text>',
        '<text x="24" y="43" class="s">Trung vị qua 3 lần chạy đo sau 1 lần warm-up</text>',
        f'<rect x="{width - 310}" y="16" width="12" height="12" fill="#10b981"/>',
        f'<text x="{width - 293}" y="26" class="a">Uniqueness Audit</text>',
        f'<rect x="{width - 175}" y="16" width="12" height="12" fill="#6366f1"/>',
        f'<text x="{width - 158}" y="26" class="a">Deduction Loop</text>',
    ]

    for step in range(6):
        xv = max_x * step / 5
        xp = ml + pw * step / 5
        lines.append(f'<line x1="{xp:.1f}" y1="{mt}" x2="{xp:.1f}" y2="{mt + ph}" stroke="#e5e7eb"/>')
        lines.append(f'<text x="{xp:.1f}" y="{mt + ph + 18}" text-anchor="middle" class="a">{xv:.0f} ms</text>')

    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="#374151"/>')

    for i, r in enumerate(summary):
        y = mt + i * row_h + 6
        bh = row_h - 12
        a_ms = float(r["median_audit_runtime_sec"]) * 1000.0
        d_ms = float(r["median_deduction_runtime_sec"]) * 1000.0
        tot_ms = float(r["median_runtime_sec"]) * 1000.0
        w_tot = pw * tot_ms / max_x
        w_a = w_tot * (a_ms / max(a_ms + d_ms, 1e-9))
        w_d = max(0.0, w_tot - w_a)

        lines.append(f'<text x="{ml - 10}" y="{y + bh / 2 + 4:.1f}" text-anchor="end" class="a">{r["puzzle_id"]} ({r["board_dims"]})</text>')
        lines.append(f'<rect x="{ml:.1f}" y="{y:.1f}" width="{max(w_a, 1.0):.1f}" height="{bh:.1f}" fill="#10b981"/>')
        lines.append(f'<rect x="{ml + w_a:.1f}" y="{y:.1f}" width="{max(w_d, 1.0):.1f}" height="{bh:.1f}" fill="#6366f1"/>')
        lines.append(f'<text x="{ml + w_tot + 8:.1f}" y="{y + bh / 2 + 4:.1f}" class="v">{tot_ms:.2f} ms</text>')

    lines.append("</svg>")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy thực nghiệm Mục 4.5 cho Griductive")
    parser.add_argument("--levels-dir", type=Path, default=ROOT / "docs" / "experiments" / "puzzles")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs" / "experiments")
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--timeout-sec", type=float, default=60.0)
    parser.add_argument("--pipeline-dir", type=Path, default=None)
    args = parser.parse_args()
    git_sha, working_tree_dirty_before_run = _git_provenance()

    if args.repetitions < 1 or args.timeout_sec <= 0:
        raise SystemExit("repetitions và timeout-sec phải lớn hơn 0")

    _setup_sys_path(args.pipeline_dir)

    from engine.game_engine import GameEngine  # noqa: E402
    from module_agent.logic_agent import LogicAgentModule  # noqa: E402
    from module_cnf.kb_builder import CNFEncoderModule  # noqa: E402
    from module_dpll.dpll_solver import DPLLSolverModule  # noqa: E402
    from module_runner.deduction_loop import DeductionRunner  # noqa: E402
    from module_runner.experiment_runner import ExperimentRunner  # noqa: E402
    from module_runner.trace_recorder import TraceRecorder  # noqa: E402

    def make_engine(filepath: str) -> GameEngine:
        eng = GameEngine()
        eng.load_puzzle(filepath)
        return eng

    puzzle_files = sorted(args.levels_dir.glob("*.json"), key=_sort_puzzle_path)
    if not puzzle_files:
        raise SystemExit(f"Không có tệp JSON nào trong {args.levels_dir}")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    encoder = CNFEncoderModule()
    solver = DPLLSolverModule()
    agent = LogicAgentModule(encoder, solver)
    runner = ExperimentRunner(make_engine, encoder, solver, agent)

    # Chạy 1 lần warm-up (không ghi số liệu)
    runner.evaluate_puzzle_suite([str(p) for p in puzzle_files], timeout_sec=args.timeout_sec)

    # Chạy đo lặp trên cùng bộ dữ liệu cố định
    raw_fixed: list[dict[str, Any]] = []
    for run_idx in range(1, args.repetitions + 1):
        runner.evaluate_puzzle_suite([str(p) for p in puzzle_files], timeout_sec=args.timeout_sec)
        for detail in runner.last_run_details:
            src_path = Path(detail["source_file"])
            try:
                rel_src = str(src_path.relative_to(ROOT))
            except ValueError:
                rel_src = str(src_path)
            raw_fixed.append({"suite": "fixed", "run_index": run_idx, **detail, "source_file": rel_src})

    # Chạy 3 ca kiểm thử biên để đảm bảo failure/timeout luôn được giữ trong kết quả
    stress_5x5 = next((p for p in puzzle_files if p.name.startswith("5x5_")), puzzle_files[-1])
    edge_records: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        for fname, content, case_timeout in _build_edge_cases(stress_5x5):
            fp = tmp_root / fname
            if isinstance(content, str):
                fp.write_text(content, encoding="utf-8")
            else:
                fp.write_text(json.dumps(content, indent=2), encoding="utf-8")
            runner.evaluate_puzzle_suite([str(fp)], timeout_sec=case_timeout)
            detail = dict(runner.last_run_details[0])
            detail["source_file"] = fname
            if detail.get("error"):
                detail["error"] = str(detail["error"]).replace(str(fp), fname)
            edge_records.append({"suite": "edge", "run_index": 1, **detail})

    all_raw = raw_fixed + edge_records
    with (args.output_dir / "raw-results.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_raw[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_raw)

    # Tổng hợp theo từng màn chơi
    grouped: dict[str, list[dict[str, Any]]] = {}
    for rec in raw_fixed:
        grouped.setdefault(rec["puzzle_id"], []).append(rec)

    check_fields = (
        "terminal_state",
        "is_unique_puzzle",
        "semantic_verified",
        "num_primary_vars",
        "num_aux_vars",
        "num_clauses_final",
        "num_deduction_steps",
        "sat_calls",
        "decisions",
        "propagations",
        "backtracks",
        "audit_sat_calls",
        "deduction_sat_calls",
    )

    summary_rows: list[dict[str, Any]] = []
    for p_path in puzzle_files:
        p_id = json.loads(p_path.read_text(encoding="utf-8"))["puzzle_id"]
        recs = grouped[p_id]
        first = recs[0]
        stable = all(len({r[k] for r in recs}) == 1 for k in check_fields)
        summary_rows.append(
            {
                "puzzle_id": p_id,
                "source_file": first["source_file"],
                "board_dims": f"{first['grid_width']}x{first['grid_height']}",
                "grid_size": first["grid_size"],
                "terminal_state": first["terminal_state"],
                "is_unique_puzzle": first["is_unique_puzzle"],
                "semantic_verified": first["semantic_verified"],
                "num_primary_vars": first["num_primary_vars"],
                "num_aux_vars": first["num_aux_vars"],
                "num_clauses_final": first["num_clauses_final"],
                "num_deduction_steps": first["num_deduction_steps"],
                "sat_calls": first["sat_calls"],
                "decisions": first["decisions"],
                "propagations": first["propagations"],
                "backtracks": first["backtracks"],
                "audit_sat_calls": first["audit_sat_calls"],
                "audit_decisions": first["audit_decisions"],
                "audit_propagations": first["audit_propagations"],
                "audit_backtracks": first["audit_backtracks"],
                "deduction_sat_calls": first["deduction_sat_calls"],
                "deduction_decisions": first["deduction_decisions"],
                "deduction_propagations": first["deduction_propagations"],
                "deduction_backtracks": first["deduction_backtracks"],
                "median_runtime_sec": statistics.median(r["total_runtime_sec"] for r in recs),
                "min_runtime_sec": min(r["total_runtime_sec"] for r in recs),
                "max_runtime_sec": max(r["total_runtime_sec"] for r in recs),
                "median_audit_runtime_sec": statistics.median(r["audit_runtime_sec"] for r in recs),
                "median_deduction_runtime_sec": statistics.median(r["deduction_runtime_sec"] for r in recs),
                "runs": len(recs),
                "structural_metrics_consistent": stable,
                "error": first["error"],
            }
        )

    with (args.output_dir / "benchmark-summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary_rows)

    md_lines = [
        "# Kết quả thực nghiệm Mục 4.5",
        "",
        "Chạy lặp 3 lần sau 1 lần warm-up trên bộ 10 màn chơi cố định (`timeout = 60s`). Thời gian báo cáo là trung vị (median).",
        "",
        "## 1. Bảng tổng hợp 10 màn chơi cố định",
        "",
        "| Puzzle | Board | State | Unique | Semantic | Vars (P/A) | Clauses | Steps | SAT | Dec | Prop | Back | Median (ms) | Stable |",
        "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in summary_rows:
        md_lines.append(
            f"| `{r['puzzle_id']}` | {r['board_dims']} | {r['terminal_state']} | "
            f"{r['is_unique_puzzle']} | {r['semantic_verified']} | "
            f"{r['num_primary_vars']}/{r['num_aux_vars']} | {r['num_clauses_final']} | "
            f"{r['num_deduction_steps']} | {r['sat_calls']} | {r['decisions']} | "
            f"{r['propagations']} | {r['backtracks']} | "
            f"{r['median_runtime_sec'] * 1000:.2f} | {r['structural_metrics_consistent']} |"
        )

    md_lines.extend(
        [
            "",
            "## 2. Chi phí tách riêng: Uniqueness Audit vs Deduction Loop",
            "",
            "| Puzzle | Board | Audit SAT | Audit Dec | Audit Prop | Audit Back | Audit (ms) | Ded SAT | Ded Dec | Ded Prop | Ded Back | Ded (ms) |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in summary_rows:
        md_lines.append(
            f"| `{r['puzzle_id']}` | {r['board_dims']} | "
            f"{r['audit_sat_calls']} | {r['audit_decisions']} | {r['audit_propagations']} | {r['audit_backtracks']} | "
            f"{r['median_audit_runtime_sec'] * 1000:.2f} | "
            f"{r['deduction_sat_calls']} | {r['deduction_decisions']} | {r['deduction_propagations']} | {r['deduction_backtracks']} | "
            f"{r['median_deduction_runtime_sec'] * 1000:.2f} |"
        )

    md_lines.extend(
        [
            "",
            "## 3. Các trường hợp biên (Ambiguous / Error / Timeout)",
            "",
            "| Case | State | Unique | Complete | Steps | SAT | Time (ms) | Chi tiết |",
            "|---|---|---|---|---:|---:|---:|---|",
        ]
    )
    for e in edge_records:
        err = str(e["error"]).replace("|", "\\|") or "-"
        md_lines.append(
            f"| `{e['puzzle_id']}` | {e['terminal_state']} | {e['is_unique_puzzle']} | "
            f"{e['metrics_complete']} | {e['num_deduction_steps']} | {e['sat_calls']} | "
            f"{e['total_runtime_sec'] * 1000:.2f} | {err} |"
        )

    md_lines.extend(
        [
            "",
            "## 4. Biểu đồ",
            "",
            "![CNF Clauses vs SAT Calls](chart-scaling-clauses-sat.svg)",
            "",
            "![Median Runtime Breakdown](chart-runtime-breakdown.svg)",
        ]
    )
    (args.output_dir / "benchmark-results.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Xuất trace suy luận mẫu cho 3x3, 4x4 và 5x5
    for fname, out_name in (
        ("3x3_202611227.json", "deduction-trace-3x3.json"),
        ("4x4_202611421.json", "deduction-trace-4x4.json"),
        ("5x5_202611518.json", "deduction-trace-5x5.json"),
    ):
        target = args.levels_dir / fname
        if target.exists():
            eng = make_engine(str(target))
            term, traces, _ = DeductionRunner(eng, encoder, agent).run_all(args.timeout_sec)
            if term.value != "SOLVED":
                raise RuntimeError(f"Màn {target.name} dừng ở {term.value}")
            TraceRecorder.save_trace_json(traces, str(args.output_dir / out_name))

    _render_scaling_svg(summary_rows, args.output_dir / "chart-scaling-clauses-sat.svg")
    _render_runtime_svg(summary_rows, args.output_dir / "chart-runtime-breakdown.svg")

    env_info = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "git_sha": git_sha,
        "working_tree_dirty_before_run": working_tree_dirty_before_run,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu": platform.machine(),
        "logical_cpu_count": os.cpu_count(),
        "repetitions": args.repetitions,
        "timeout_sec": args.timeout_sec,
        "num_fixed_puzzles": len(puzzle_files),
        "puzzles": [p.name for p in puzzle_files],
    }
    (args.output_dir / "environment.json").write_text(
        json.dumps(env_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Đã xuất kết quả thực nghiệm vào {args.output_dir}")


if __name__ == "__main__":
    main()
