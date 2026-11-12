"""
File: deduction_loop.py — Lớp DeductionRunner

Nhiệm vụ:
- def __init__(self, engine: IGameEngine, encoder: ICNFEncoderModule, agent: ILogicAgentModule) -> None

- def step_once(self, deadline: Optional[float] = None) -> Tuple[Optional[DeductionTraceStep], Optional[LoopTerminalState]]:
    Nếu engine.is_solved() -> trả về (None, LoopTerminalState.SOLVED).
    Lấy state = engine.get_public_state(), dựng kb = encoder.build_knowledge_base(state).
    Duyệt state.get_unsolved_cells() theo Row-Major: gọi agent.classify_character(state, cid, precomputed_kb=kb, check_kb_consistency=(idx == 0), deadline=deadline) và cộng dồn step_stats.
    Nếu gặp INCONSISTENT -> trả về (None, LoopTerminalState.INCONSISTENT_KB).
    Khi gặp ô đầu tiên có trạng thái CRIMINAL hoặc INNOCENT: gọi new_clue = engine.apply_forced_verdict(cid, status), đóng gói DeductionTraceStep và trả về (trace_step, None).
    Nếu duyệt hết vẫn chỉ toàn UNKNOWN -> trả về (None, LoopTerminalState.STUCK_AMBIGUOUS).

- def run_all(self, timeout_sec: Optional[float] = None) -> Tuple[LoopTerminalState, List[DeductionTraceStep], DPLLStats]:
    Lặp gọi step_once(deadline) cho tới khi chạm LoopTerminalState (bắt SolverTimeoutError để trả về LoopTerminalState.TIMEOUT).
"""
