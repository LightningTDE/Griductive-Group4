# Điều phối vòng lặp suy luận logic từng bước và tự động giải toàn màn chơi.

import time

from common.enums import LoopTerminalState, VerdictStatus
from common.exceptions import SolverTimeoutError
from common.interfaces import ICNFEncoderModule, IGameEngine, ILogicAgentModule
from common.models import DPLLStats, DeductionTraceStep


class DeductionRunner:
    """Chạy vòng lặp suy luận từng bước hoặc tự động hoàn toàn trên trạng thái công khai.

    Parameters
    ----------
    engine : IGameEngine
        Engine quản lý trạng thái bàn chơi và thực hiện lật ô.
    encoder : ICNFEncoderModule
        Bộ mã hóa trạng thái công khai sang cơ sở tri thức CNF.
    agent : ILogicAgentModule
        Logic Agent dùng để phân loại trạng thái các ô chưa lật.

    Attributes
    ----------
    engine : IGameEngine
        Thực thể quản lý màn chơi.
    encoder : ICNFEncoderModule
        Module mã hóa CNF.
    agent : ILogicAgentModule
        Logic Agent.
    _step_counter : int
        Bộ đếm số bước suy luận đã hoàn thành.
    """

    def __init__(
        self,
        engine: IGameEngine,
        encoder: ICNFEncoderModule,
        agent: ILogicAgentModule,
    ) -> None:
        """Khởi tạo bộ điều phối vòng lặp suy luận.

        Parameters
        ----------
        engine : IGameEngine
            Engine quản lý bàn chơi.
        encoder : ICNFEncoderModule
            Bộ mã hóa trạng thái công khai sang CNF.
        agent : ILogicAgentModule
            Logic Agent phân loại entailment.
        """
        self.engine = engine
        self.encoder = encoder
        self.agent = agent
        self._step_counter = 0
        self._last_step_stats = DPLLStats()

    def step_once(
        self, deadline: float | None = None
    ) -> tuple[DeductionTraceStep | None, LoopTerminalState | None]:
        """Thực hiện đúng một bước suy luận để tìm và lật ô đầu tiên bị ép trạng thái.

        Nếu bàn chơi đã hoàn thành, cơ sở tri thức mâu thuẫn hoặc không còn ô nào suy ra được,
        trả về `(None, terminal_state)` tương ứng; ngược lại áp dụng phán quyết và trả về
        `(trace_step, None)`.

        Parameters
        ----------
        deadline : float | None, optional, default: None
            Mốc thời gian `time.perf_counter()` tối đa cho bước suy luận.

        Returns
        -------
        tuple[DeductionTraceStep | None, LoopTerminalState | None]
            Bộ gồm bản ghi vết bước vừa lật (nếu có) và trạng thái kết thúc (nếu đã dừng).

        Raises
        ------
        SolverTimeoutError
            Nếu vượt quá `deadline` trong quá trình phân loại.
        """
        step_stats = DPLLStats()
        self._last_step_stats = step_stats

        if self.engine.is_solved():
            return None, LoopTerminalState.SOLVED

        if deadline is not None and time.perf_counter() > deadline:
            raise SolverTimeoutError("DeductionRunner exceeded deadline before step.")

        state = self.engine.get_public_state()
        unsolved_cells = state.get_unsolved_cells()
        if not unsolved_cells:
            return None, LoopTerminalState.SOLVED

        kb = self.encoder.build_knowledge_base(state)
        active_clue_ids = [clue.clue_id for clue in state.get_revealed_clues()]

        for idx, cid in enumerate(unsolved_cells):
            if deadline is not None and time.perf_counter() > deadline:
                raise SolverTimeoutError(f"DeductionRunner exceeded deadline at cell {cid}.")

            cls_res = self.agent.classify_character(
                state,
                cid,
                precomputed_kb=kb,
                check_kb_consistency=(idx == 0),
                deadline=deadline,
            )
            step_stats.merge(cls_res.stats)

            if cls_res.status == VerdictStatus.INCONSISTENT:
                return None, LoopTerminalState.INCONSISTENT_KB

            if cls_res.status in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT):
                new_clue = self.engine.apply_forced_verdict(cid, cls_res.status)
                newly_revealed_clue_id = (
                    None
                    if new_clue is None
                    else (new_clue if isinstance(new_clue, str) else new_clue.clue_id)
                )

                self._step_counter += 1
                trace_step = DeductionTraceStep(
                    step_number=self._step_counter,
                    active_clue_ids=active_clue_ids,
                    target_cell=cid,
                    sat_queries=list(cls_res.sat_queries_log),
                    verdict=cls_res.status,
                    newly_revealed_clue_id=newly_revealed_clue_id,
                    step_stats=step_stats,
                )
                return trace_step, None

        return None, LoopTerminalState.STUCK_AMBIGUOUS

    def run_all(
        self, timeout_sec: float | None = None
    ) -> tuple[LoopTerminalState, list[DeductionTraceStep], DPLLStats]:
        """Lặp gọi `step_once` cho tới khi gặp trạng thái kết thúc hoặc vượt quá thời hạn.

        Parameters
        ----------
        timeout_sec : float | None, optional, default: None
            Giới hạn thời gian chạy tính bằng giây cho toàn bộ vòng lặp, hoặc `None` nếu không giới hạn.

        Returns
        -------
        tuple[LoopTerminalState, list[DeductionTraceStep], DPLLStats]
            Bộ gồm trạng thái kết thúc, danh sách vết từng bước và tổng thống kê DPLL.
        """
        deadline = (
            time.perf_counter() + timeout_sec
            if timeout_sec is not None
            else None
        )
        traces: list[DeductionTraceStep] = []
        total_stats = DPLLStats()

        while True:
            try:
                trace_step, terminal_state = self.step_once(deadline=deadline)
            except SolverTimeoutError:
                total_stats.merge(self._last_step_stats)
                return LoopTerminalState.TIMEOUT, traces, total_stats

            total_stats.merge(self._last_step_stats)

            if terminal_state is not None:
                return terminal_state, traces, total_stats

            if trace_step is not None:
                traces.append(trace_step)