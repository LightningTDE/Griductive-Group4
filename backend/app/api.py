# Cung cấp tầng dịch vụ và các endpoint FastAPI cho backend Griductive.

import json
import re
import sys
from pathlib import Path
from typing import Any, Literal

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from common.enums import VerdictStatus
from common.exceptions import InvalidClueError, SolverTimeoutError
from common.models import DPLLStats, DeductionTraceStep
from engine.game_engine import GameEngine
from module_agent.logic_agent import LogicAgentModule
from module_cnf.kb_builder import CNFEncoderModule
from module_dpll.dpll_solver import DPLLSolverModule
from module_runner.deduction_loop import DeductionRunner

_PARENT_2 = Path(__file__).resolve().parents[2]
_PARENT_3 = Path(__file__).resolve().parents[3] if len(Path(__file__).resolve().parents) > 3 else _PARENT_2
if (_PARENT_2 / "resources").exists():
    LEVELS_DIR = _PARENT_2 / "resources" / "levels"
elif (_PARENT_3 / "resources").exists():
    LEVELS_DIR = _PARENT_3 / "resources" / "levels"
else:
    LEVELS_DIR = _PARENT_2 / "resources" / "levels"


class RegisterPuzzleRequest(BaseModel):
    """Dữ liệu yêu cầu đăng ký một màn chơi mới lên máy chủ.

    Attributes
    ----------
    puzzle_id : str
        Mã định danh duy nhất của màn chơi.
    level : str | None, optional, default: None
        Tên cấp độ hoặc phân nhóm màn chơi.
    seed : int | None, optional, default: None
        Hạt giống sinh màn chơi.
    title : str | None, optional, default: None
        Tiêu đề hiển thị của màn chơi.
    grid_size : int | None, optional, default: None
        Kích thước lưới chuẩn hóa cho lưới vuông.
    grid_width : int
        Số cột của lưới màn chơi.
    grid_height : int
        Số hàng của lưới màn chơi.
    cells : list[dict[str, Any]]
        Danh sách dữ liệu chi tiết từng ô trên lưới.
    """

    puzzle_id: str
    level: str | None = None
    seed: int | None = None
    title: str | None = None
    grid_size: int | None = None
    grid_width: int
    grid_height: int
    cells: list[dict[str, Any]]


class VerdictRequest(BaseModel):
    """Dữ liệu yêu cầu gửi phán quyết của người chơi cho một ô.

    Attributes
    ----------
    cell_id : str
        Mã ô mục tiêu cần phán quyết.
    verdict : Literal["CRIMINAL", "INNOCENT"]
        Phán quyết đề xuất cho ô mục tiêu.
    """

    cell_id: str
    verdict: Literal["CRIMINAL", "INNOCENT"]


class GriductiveApiService:
    """Điều phối các thành phần cốt lõi phục vụ tầng HTTP API của Griductive.

    Parameters
    ----------
    levels_dir : Path, optional, default: LEVELS_DIR
        Thư mục chứa các tệp JSON màn chơi dùng để tự động nạp khi cần.

    Attributes
    ----------
    levels_dir : Path
        Đường dẫn thư mục lưu trữ các màn chơi JSON.
    engine : GameEngine
        Bộ quản lý trạng thái màn chơi và quy tắc ẩn thông tin.
    encoder : CNFEncoderModule
        Bộ mã hóa tri thức công khai sang cơ sở tri thức CNF.
    solver : DPLLSolverModule
        Bộ giải DPLL SAT thuần túy.
    agent : LogicAgentModule
        Logic Agent kiểm chứng nước đi, gợi ý và kiểm toán.
    runner : DeductionRunner
        Bộ điều phối vòng lặp suy luận từng bước và tự động giải.
    loaded : bool
        Cờ đánh dấu đã có màn chơi được nạp vào dịch vụ hay chưa.
    """

    def __init__(self, levels_dir: Path = LEVELS_DIR) -> None:
        """Khởi tạo dịch vụ API cùng các module logic phụ thuộc.

        Parameters
        ----------
        levels_dir : Path, optional, default: LEVELS_DIR
            Thư mục chứa các tệp JSON màn chơi mặc định.
        """
        self.levels_dir = levels_dir
        self.engine = GameEngine()
        self.encoder = CNFEncoderModule()
        self.solver = DPLLSolverModule()
        self.agent = LogicAgentModule(self.encoder, self.solver)
        self.runner = DeductionRunner(self.engine, self.encoder, self.agent)
        self.loaded = False

    def ensure_loaded(self) -> None:
        """Bảo đảm đã có màn chơi được nạp, tự nạp tệp đầu tiên nếu có sẵn.

        Returns
        -------
        None
            Không trả về giá trị nếu màn chơi đã sẵn sàng.

        Raises
        ------
        HTTPException
            Mã lỗi 400 nếu chưa có màn chơi nào được đăng ký và thư mục rỗng.
        """
        if self.loaded:
            return
        if self.levels_dir.exists():
            files = sorted(self.levels_dir.glob("*.json"))
            if files:
                self.engine.load_puzzle(str(files[0]))
                self.runner = DeductionRunner(self.engine, self.encoder, self.agent)
                self.loaded = True
                return
        raise HTTPException(
            status_code=400,
            detail="No puzzle registered yet. Call POST /api/game/register.",
        )

    @staticmethod
    def serialize_stats(stats: DPLLStats) -> dict[str, Any]:
        """Chuyển đổi đối tượng thống kê DPLL sang từ điển JSON.

        Parameters
        ----------
        stats : DPLLStats
            Đối tượng chứa các chỉ số thực thi của bộ giải DPLL.

        Returns
        -------
        dict[str, Any]
            Từ điển chứa số lần gọi SAT, phân nhánh, lan truyền, quay lui và thời gian.
        """
        return {
            "sat_calls": stats.sat_calls,
            "decisions": stats.decisions,
            "propagations": stats.propagations,
            "backtracks": stats.backtracks,
            "runtime_sec": round(stats.runtime_sec, 6),
        }

    def serialize_public_snapshot(self) -> dict[str, Any]:
        """Đóng gói snapshot trạng thái công khai hiện tại và tóm tắt cơ sở tri thức.

        Returns
        -------
        dict[str, Any]
            Từ điển chứa trạng thái các ô công khai, thống kê CNF và cờ hoàn thành.
        """
        state = self.engine.get_public_state()
        kb = self.encoder.build_knowledge_base(state)
        professions = {cid: card.profession for cid, card in state.cards.items()}

        cards_out: dict[str, Any] = {}
        for cid in state.ordered_cells:
            card = state.cards[cid]
            clue_payload: dict[str, Any] | None = None
            if card.is_revealed and card.revealed_clue is not None:
                refs = self.encoder.get_referenced_cells(
                    card.revealed_clue, state.grid_size, state.ordered_cells, professions
                )
                clue_payload = {
                    "clue_id": card.revealed_clue.clue_id,
                    "owner_cell": card.revealed_clue.owner_cell,
                    "clue_type": card.revealed_clue.clue_type.value,
                    "display_text": card.revealed_clue.display_text,
                    "referenced_cells": refs,
                }
            cards_out[cid] = {
                "cell_id": card.cell_id,
                "name": card.name,
                "profession": card.profession,
                "is_revealed": card.is_revealed,
                "known_status": card.known_status.value if card.known_status else None,
                "revealed_clue": clue_payload,
            }

        return {
            "state": {
                "puzzle_id": state.puzzle_id,
                "grid_size": state.grid_size,
                "grid_width": state.grid_width,
                "grid_height": state.grid_height,
                "ordered_cells": state.ordered_cells,
                "cards": cards_out,
            },
            "kb_summary": {
                "num_primary_vars": kb.num_primary_vars,
                "num_aux_vars": kb.num_aux_vars,
                "num_clauses": kb.num_clauses,
            },
            "is_solved": self.engine.is_solved(),
        }

    def serialize_trace_step(self, step: DeductionTraceStep) -> dict[str, Any]:
        """Chuyển đổi một bước trace suy luận sang định dạng từ điển JSON.

        Parameters
        ----------
        step : DeductionTraceStep
            Bước suy luận cần tuần tự hóa.

        Returns
        -------
        dict[str, Any]
            Từ điển biểu diễn đầy đủ thông tin bước suy luận và thống kê kèm theo.
        """
        return {
            "step_number": step.step_number,
            "active_clue_ids": step.active_clue_ids,
            "target_cell": step.target_cell,
            "sat_queries": step.sat_queries,
            "verdict": step.verdict.value,
            "newly_revealed_clue_id": step.newly_revealed_clue_id,
            "step_stats": self.serialize_stats(step.step_stats),
        }


def create_app(levels_dir: Path = LEVELS_DIR) -> FastAPI:
    """Khởi tạo và cấu hình ứng dụng FastAPI cùng toàn bộ tuyến đường API.

    Parameters
    ----------
    levels_dir : Path, optional, default: LEVELS_DIR
        Thư mục lưu và đọc các tệp màn chơi JSON.

    Returns
    -------
    FastAPI
        Thực thể ứng dụng FastAPI đã đăng ký middleware, bộ xử lý lỗi và các endpoint.
    """
    app = FastAPI(title="Griductive Template Logic API", version="2.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(NotImplementedError)
    async def not_implemented_handler(
        _request: Request, exc: NotImplementedError
    ) -> JSONResponse:
        """Chuyển đổi ngoại lệ `NotImplementedError` thành phản hồi HTTP 501.

        Parameters
        ----------
        _request : Request
            Yêu cầu HTTP gốc.
        exc : NotImplementedError
            Ngoại lệ chưa cài đặt phát sinh trong quá trình xử lý.

        Returns
        -------
        JSONResponse
            Phản hồi JSON mã trạng thái 501 kèm chi tiết lỗi.
        """
        return JSONResponse(status_code=501, content={"detail": f"Chưa implement: {exc}"})

    @app.exception_handler(InvalidClueError)
    async def invalid_clue_handler(
        _request: Request, exc: InvalidClueError
    ) -> JSONResponse:
        """Chuyển đổi ngoại lệ `InvalidClueError` thành phản hồi HTTP 400.

        Parameters
        ----------
        _request : Request
            Yêu cầu HTTP gốc.
        exc : InvalidClueError
            Ngoại lệ dữ liệu màn chơi hoặc manh mối không hợp lệ.

        Returns
        -------
        JSONResponse
            Phản hồi JSON mã trạng thái 400 kèm thông báo lỗi.
        """
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(SolverTimeoutError)
    async def timeout_handler(
        _request: Request, exc: SolverTimeoutError
    ) -> JSONResponse:
        """Chuyển đổi ngoại lệ `SolverTimeoutError` thành phản hồi HTTP 504.

        Parameters
        ----------
        _request : Request
            Yêu cầu HTTP gốc.
        exc : SolverTimeoutError
            Ngoại lệ quá thời hạn từ bộ giải SAT.

        Returns
        -------
        JSONResponse
            Phản hồi JSON mã trạng thái 504 kèm thông báo lỗi.
        """
        return JSONResponse(status_code=504, content={"detail": str(exc)})

    svc = GriductiveApiService(levels_dir=levels_dir)
    app.state.service = svc

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        """Kiểm tra trạng thái hoạt động và tình trạng nạp màn chơi của API.

        Returns
        -------
        dict[str, Any]
            Trạng thái hoạt động và cờ `loaded`.
        """
        return {"status": "ok", "loaded": svc.loaded}

    @app.post("/api/game/register")
    def register_puzzle(req: RegisterPuzzleRequest) -> dict[str, Any]:
        """Đăng ký màn chơi mới vào engine và trả về trạng thái công khai ban đầu.

        Parameters
        ----------
        req : RegisterPuzzleRequest
            Dữ liệu cấu trúc màn chơi gửi từ client.

        Returns
        -------
        dict[str, Any]
            Snapshot trạng thái công khai và tóm tắt cơ sở tri thức CNF.
        """
        svc.engine.load_from_dict(req.model_dump())
        svc.runner = DeductionRunner(svc.engine, svc.encoder, svc.agent)
        svc.loaded = True
        return svc.serialize_public_snapshot()

    @app.post("/api/game/restart")
    def restart_game() -> dict[str, Any]:
        """Đưa màn chơi hiện tại về trạng thái khởi đầu ban đầu.

        Returns
        -------
        dict[str, Any]
            Snapshot trạng thái công khai sau khi khởi động lại.
        """
        svc.ensure_loaded()
        svc.engine.restart()
        svc.runner = DeductionRunner(svc.engine, svc.encoder, svc.agent)
        return svc.serialize_public_snapshot()

    @app.post("/api/game/verdict")
    def submit_verdict(req: VerdictRequest) -> dict[str, Any]:
        """Kiểm chứng phán quyết người chơi cho một ô và áp dụng nếu hợp lệ.

        Parameters
        ----------
        req : VerdictRequest
            Thông tin mã ô và phán quyết đề xuất.

        Returns
        -------
        dict[str, Any]
            Kết quả kiểm chứng, thông điệp, thống kê DPLL và trạng thái bàn chơi mới.

        Raises
        ------
        HTTPException
            Mã lỗi 400 nếu mã ô không tồn tại hoặc ô đã được lật.
        """
        svc.ensure_loaded()
        state = svc.engine.get_public_state()
        if req.cell_id not in state.cards:
            raise HTTPException(status_code=400, detail=f"Invalid cell_id {req.cell_id!r}")
        if state.cards[req.cell_id].is_revealed:
            raise HTTPException(status_code=400, detail=f"Cell {req.cell_id} already revealed")

        proposed = VerdictStatus(req.verdict)
        validation = svc.agent.validate_player_move(state, req.cell_id, proposed)

        if validation.result.value == "ACCEPTED":
            svc.engine.apply_forced_verdict(req.cell_id, proposed)

        snapshot = svc.serialize_public_snapshot()
        return {
            "result": validation.result.value,
            "forced_status": validation.forced_status.value,
            "message": validation.message,
            "stats": svc.serialize_stats(validation.stats),
            **snapshot,
        }

    @app.post("/api/game/hint")
    def get_hint() -> dict[str, Any]:
        """Tìm ô tiếp theo có thể suy luận chắc chắn cùng tập manh mối hỗ trợ tối thiểu.

        Returns
        -------
        dict[str, Any]
            Thông tin gợi ý, danh sách manh mối chứng minh, ô liên quan và thống kê DPLL.
        """
        svc.ensure_loaded()
        state = svc.engine.get_public_state()
        hint = svc.agent.get_hint(state)
        return {
            "has_hint": hint.has_hint,
            "target_cell": hint.target_cell,
            "inferred_status": hint.inferred_status.value if hint.inferred_status else None,
            "supporting_clue_ids": hint.supporting_clue_ids,
            "referenced_cells": hint.referenced_cells,
            "stats": svc.serialize_stats(hint.stats),
        }

    @app.post("/api/game/auto-step")
    def auto_step() -> dict[str, Any]:
        """Thực thi đúng một bước tự động suy luận trên trạng thái hiện tại.

        Returns
        -------
        dict[str, Any]
            Bước suy luận vừa thực hiện, trạng thái kết thúc nếu có và snapshot bàn chơi.
        """
        svc.ensure_loaded()
        step, terminal = svc.runner.step_once()
        snapshot = svc.serialize_public_snapshot()
        return {
            "step": svc.serialize_trace_step(step) if step else None,
            "terminal_state": terminal.value if terminal else None,
            **snapshot,
        }

    @app.post("/api/game/auto-solve")
    def auto_solve() -> dict[str, Any]:
        """Chạy tự động toàn bộ vòng lặp suy luận cho đến khi kết thúc hoặc hết hạn.

        Returns
        -------
        dict[str, Any]
            Trạng thái kết thúc, danh sách trace suy luận, tổng thống kê và trạng thái cuối.
        """
        svc.ensure_loaded()
        terminal, traces, total_stats = svc.runner.run_all(timeout_sec=30.0)
        snapshot = svc.serialize_public_snapshot()
        return {
            "terminal_state": terminal.value,
            "traces": [svc.serialize_trace_step(t) for t in traces],
            "total_stats": svc.serialize_stats(total_stats),
            **snapshot,
        }

    @app.get("/api/game/audit")
    def audit_uniqueness() -> dict[str, Any]:
        """Kiểm toán tính duy nhất nghiệm và xác minh ngữ nghĩa toàn bộ màn chơi.

        Returns
        -------
        dict[str, Any]
            Báo cáo khả năng có nghiệm, tính duy nhất, xác minh ngữ nghĩa và thống kê DPLL.
        """
        svc.ensure_loaded()
        audit_data = svc.engine.export_full_puzzle_for_audit()
        report = svc.agent.check_uniqueness(audit_data, deadline=None)
        return {
            "puzzle_id": audit_data.puzzle_id,
            "is_unique": report.is_unique,
            "has_solution": report.has_solution,
            "semantic_verified": report.semantic_verified,
            "stats": svc.serialize_stats(report.stats),
        }

    @app.post("/api/game/save")
    def save_level() -> dict[str, Any]:
        """Lưu dữ liệu JSON gốc của màn chơi hiện tại xuống thư mục màn chơi.

        Returns
        -------
        dict[str, Any]
            Thông tin xác nhận lưu thành công gồm tên tệp, đường dẫn tương đối và mã màn chơi.
        """
        svc.ensure_loaded()
        raw = svc.engine.export_raw_puzzle_dict()
        raw_level = str(raw.get("level") or "").strip()
        raw_seed = raw.get("seed")
        if raw_level and raw_seed is not None:
            stem = f"{raw_level}_{raw_seed}"
        else:
            stem = str(raw.get("puzzle_id", "puzzle")).replace("-", "_")
        safe_stem = re.sub(r"[^A-Za-z0-9._-]", "_", stem)
        filename = f"{safe_stem}.json"

        levels_dir.mkdir(parents=True, exist_ok=True)
        out_path = levels_dir / filename
        out_path.write_text(
            json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return {
            "saved": True,
            "filename": filename,
            "path": f"resources/levels/{filename}",
            "puzzle_id": raw["puzzle_id"],
        }

    return app


app = create_app()
