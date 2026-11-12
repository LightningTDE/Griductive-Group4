"""
File: game_engine.py — Lớp GameEngine thực thi IGameEngine (Mục 4.1)

Nhiệm vụ:
- Quản lý màn chơi và bảo vệ đáp án ẩn (Information Hiding).
- def load_puzzle(self, filepath: str) -> None:
    Đọc file JSON và khởi tạo trạng thái ẩn và thẻ ban đầu.

- def restart(self) -> None:
    Đặt lại trạng thái ban đầu chỉ với các thẻ ban đầu được lật.

- def get_public_state(self) -> PublicKnowledgeState:
    Trả về trạng thái công khai chứa các thẻ đã lật.

- def is_solved(self) -> bool:
    Kiểm tra xem toàn bộ các thẻ đã được lật hay chưa.

- def apply_forced_verdict(self, cell_id: str, verdict: VerdictStatus) -> Optional[Clue]:
    Lật thẻ tại cell_id và trả về manh mối mới nếu có.

- def export_full_puzzle_for_audit(self) -> FullPuzzleAuditData:
    Xuất toàn bộ dữ liệu câu đố để phục vụ kiểm toán duy nhất offline.
"""
