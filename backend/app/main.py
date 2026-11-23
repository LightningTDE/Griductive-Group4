# Điểm khởi chạy dịch vụ FastAPI và bộ chạy thực nghiệm cho Griductive.

import argparse
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from api import LEVELS_DIR, app  # noqa: E402
from engine.game_engine import GameEngine  # noqa: E402
from module_agent.logic_agent import LogicAgentModule  # noqa: E402
from module_cnf.kb_builder import CNFEncoderModule  # noqa: E402
from module_dpll.dpll_solver import DPLLSolverModule  # noqa: E402
from module_runner.experiment_runner import ExperimentRunner  # noqa: E402


def _make_engine(filepath: str) -> GameEngine:
    """Khởi tạo `GameEngine` và nạp dữ liệu màn chơi từ tệp JSON.

    Parameters
    ----------
    filepath : str
        Đường dẫn tới tệp JSON mô tả màn chơi.

    Returns
    -------
    GameEngine
        Thực thể engine đã được nạp sẵn màn chơi.
    """
    eng = GameEngine()
    eng.load_puzzle(filepath)
    return eng


def run_experiments(levels_dir: Path = LEVELS_DIR) -> None:
    """Chạy đánh giá hàng loạt các màn chơi JSON và in bảng kết quả thống kê.

    Parameters
    ----------
    levels_dir : Path, optional, default: LEVELS_DIR
        Thư mục chứa các tệp JSON màn chơi cần đánh giá.

    Returns
    -------
    None
        Hàm không trả về giá trị mà in kết quả trực tiếp ra đầu ra chuẩn.
    """
    encoder = CNFEncoderModule()
    solver = DPLLSolverModule()
    agent = LogicAgentModule(encoder, solver)
    runner = ExperimentRunner(_make_engine, encoder, solver, agent)
    file_paths = sorted(levels_dir.glob("*.json")) if levels_dir.exists() else []
    files = [str(p) for p in file_paths]
    if not files:
        print(f"No puzzle JSON files found in {levels_dir}.")
        return
    rows = runner.evaluate_puzzle_suite(files, timeout_sec=60.0)
    print(
        f"{'Puzzle ID':<22} | {'N':>2} | {'State':<16} | {'Unique':<6} | "
        f"{'Vars(P/A)':<9} | {'Clauses':>7} | {'Steps':>5} | {'SAT':>4} | {'Dec':>4} | {'Prop':>5} | {'Back':>4} | {'Time(s)':>8}"
    )
    print("-" * 116)
    for r in rows:
        print(
            f"{r.puzzle_id:<22} | {r.grid_size:>2} | {r.terminal_state.value:<16} | {str(r.is_unique_puzzle):<6} | "
            f"{r.num_primary_vars}/{r.num_aux_vars:<6} | {r.num_clauses_final:>7} | {r.num_deduction_steps:>5} | "
            f"{r.sat_calls:>4} | {r.decisions:>4} | {r.propagations:>5} | {r.backtracks:>4} | {r.total_runtime_sec:>8.4f}"
        )


def main() -> None:
    """Phân tích tham số dòng lệnh để khởi chạy máy chủ API hoặc chạy thực nghiệm.

    Returns
    -------
    None
        Khởi chạy tiến trình máy chủ Uvicorn hoặc thực thi bộ đánh giá.
    """
    parser = argparse.ArgumentParser(description="Griductive Template Python Logic API")
    parser.add_argument("--experiment", action="store_true", help="Evaluate saved levels in levels directory")
    parser.add_argument(
        "--levels-dir",
        type=Path,
        default=LEVELS_DIR,
        help="Directory containing puzzle JSON files for --experiment",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.experiment:
        run_experiments(levels_dir=args.levels_dir)
        return

    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
