# Điều phối vòng lặp suy luận logic từng bước và tự động giải toàn màn chơi.


from common.enums import LoopTerminalState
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
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("DeductionRunner.step_once")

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

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("DeductionRunner.run_all")
