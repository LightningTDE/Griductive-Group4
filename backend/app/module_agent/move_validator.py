"""
File: move_validator.py — Lớp MoveValidator

Nhiệm vụ:
- def __init__(self, classifier: EntailmentClassifier) -> None

- def validate_player_move(self, state: PublicKnowledgeState, cell_id: str, proposed_verdict: VerdictStatus) -> ValidationResponse:
    Gọi cls_res = classifier.classify_character(state, cell_id, check_kb_consistency=True).
    + Nếu cls_res.status == VerdictStatus.INCONSISTENT -> trả về MoveValidationResult.INCONSISTENT.
    + Nếu cls_res.status == VerdictStatus.UNKNOWN -> trả về MoveValidationResult.NOT_PROVABLE.
    + Nếu cls_res.status != proposed_verdict -> trả về MoveValidationResult.CONTRADICTED.
    + Nếu cls_res.status == proposed_verdict -> trả về MoveValidationResult.ACCEPTED.
"""
