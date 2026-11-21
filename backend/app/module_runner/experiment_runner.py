# Đánh giá thực nghiệm hàng loạt các tệp màn chơi JSON và tổng hợp chỉ số đo đạc.

from collections.abc import Callable

from common.interfaces import (
    ICNFEncoderModule,
    IDPLLSolverModule,
    IGameEngine,
    ILogicAgentModule,
)
from common.models import ExperimentRow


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

    def evaluate_puzzle_suite(
        self, puzzle_files: list[str], timeout_sec: float = 60.0
    ) -> list[ExperimentRow]:
        """Đánh giá lần lượt danh sách tệp màn chơi và tổng hợp kết quả thành `ExperimentRow`.

        Với từng tệp: kiểm toán nghiệm duy nhất, khởi động lại engine, chạy `DeductionRunner.run_all`,
        đo kích thước CNF cuối cùng và đóng gói toàn bộ thống kê.

        Parameters
        ----------
        puzzle_files : list[str]
            Danh sách đường dẫn các tệp JSON màn chơi cần đánh giá.
        timeout_sec : float, optional, default: 60.0
            Giới hạn thời gian chạy vòng lặp tự giải (tính bằng giây) cho mỗi màn chơi.

        Returns
        -------
        list[ExperimentRow]
            Danh sách bản ghi tổng hợp chỉ số của từng màn chơi theo thứ tự đầu vào.

        Raises
        ------
        NotImplementedError
            Hàm khung chưa được cài đặt.
        """
        raise NotImplementedError("ExperimentRunner.evaluate_puzzle_suite")
