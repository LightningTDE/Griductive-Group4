"""
File: experiment_runner.py — Lớp ExperimentRunner

Nhiệm vụ:
- def __init__(self, engine_factory: Callable[[str], IGameEngine], encoder: ICNFEncoderModule, solver: IDPLLSolverModule, agent: ILogicAgentModule) -> None

- def evaluate_puzzle_suite(self, puzzle_files: List[str], timeout_sec: float = 60.0) -> List[ExperimentRow]:
    Với mỗi file trong puzzle_files:
    + Khởi tạo engine = engine_factory(filepath).
    + Kiểm tra tính duy nhất qua agent.check_uniqueness(engine.export_full_puzzle_for_audit()).
    + Chạy DeductionRunner.run_all(timeout_sec).
    + Thu thập đủ các thông số vào ExperimentRow: puzzle_id, grid_size, terminal_state, is_unique_puzzle,
      num_primary_vars, num_aux_vars, num_clauses_final, num_deduction_steps, sat_calls, decisions,
      propagations, backtracks, total_runtime_sec.
"""
