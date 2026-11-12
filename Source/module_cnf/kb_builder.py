"""
File: kb_builder.py — Lớp CNFEncoderModule(ICNFEncoderModule)

Nhiệm vụ:
- def __init__(self) -> None

- def build_knowledge_base(self, state: PublicKnowledgeState) -> CNFKnowledgeBase:
    Mã hóa state.get_proved_verdicts() thành danh sách mệnh đề đơn vị unit_clauses.
    Mã hóa từng clue trong state.get_revealed_clues(), lưu vào clue_clause_map[clue.clue_id].
    Trả về CNFKnowledgeBase chứa tổng hợp clauses = unit_clauses + clue_clauses.

- def encode_full_puzzle_clues(self, grid_size: int, ordered_cells: List[str], all_clues: List[Clue], initial_facts: Dict[str, VerdictStatus]) -> CNFKnowledgeBase:
    Mã hóa toàn bộ all_clues cùng initial_facts để phục vụ check_uniqueness.

- def get_referenced_cells(self, clue: Clue, grid_size: int, ordered_cells: List[str]) -> List[str]:
    Trả về danh sách các ô liên quan tới clue (gồm target_cells, các ô trong region và secondary_region) để GUI tô sáng (highlight).

- def evaluate_clue_semantically(self, clue: Clue, complete_assignment: Dict[str, VerdictStatus], grid_size: int, ordered_cells: List[str]) -> bool:
    Gọi SemanticEvaluator.evaluate(...).
"""
