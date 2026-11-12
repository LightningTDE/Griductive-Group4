from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from common.enums import VerdictStatus
from common.models import (
    Clue, PublicKnowledgeState, CNFKnowledgeBase, DPLLResult,
    CharacterClassification, ValidationResponse, HintResponse,
    UniquenessReport, FullPuzzleAuditData
)

class ICNFEncoderModule(ABC):
    @abstractmethod
    def build_knowledge_base(self, state: PublicKnowledgeState) -> CNFKnowledgeBase:
        pass

    @abstractmethod
    def encode_full_puzzle_clues(
        self, grid_size: int, ordered_cells: List[str],
        all_clues: List[Clue], initial_facts: Dict[str, VerdictStatus]
    ) -> CNFKnowledgeBase:
        pass

    @abstractmethod
    def get_referenced_cells(
        self, clue: Clue, grid_size: int, ordered_cells: List[str]
    ) -> List[str]:
        pass

    @abstractmethod
    def evaluate_clue_semantically(
        self, clue: Clue, complete_assignment: Dict[str, VerdictStatus],
        grid_size: int, ordered_cells: List[str]
    ) -> bool:
        pass

class IDPLLSolverModule(ABC):
    @abstractmethod
    def solve(
        self, clauses: List[List[int]], num_vars: int,
        assumptions: Optional[List[int]] = None, deadline: Optional[float] = None
    ) -> DPLLResult:
        pass

class ILogicAgentModule(ABC):
    @abstractmethod
    def classify_character(
        self, state: PublicKnowledgeState, cell_id: str,
        precomputed_kb: Optional[CNFKnowledgeBase] = None,
        check_kb_consistency: bool = True, deadline: Optional[float] = None
    ) -> CharacterClassification:
        pass

    @abstractmethod
    def classify_all_unresolved(
        self, state: PublicKnowledgeState, deadline: Optional[float] = None
    ) -> Dict[str, CharacterClassification]:
        pass

    @abstractmethod
    def validate_player_move(
        self, state: PublicKnowledgeState, cell_id: str, proposed_verdict: VerdictStatus
    ) -> ValidationResponse:
        pass

    @abstractmethod
    def get_hint(self, state: PublicKnowledgeState) -> HintResponse:
        pass

    @abstractmethod
    def check_uniqueness(
        self, audit_data: FullPuzzleAuditData, deadline: Optional[float] = None
    ) -> UniquenessReport:
        pass

class IGameEngine(ABC):
    @abstractmethod
    def load_puzzle(self, filepath: str) -> None:
        pass

    @abstractmethod
    def restart(self) -> None:
        pass

    @abstractmethod
    def get_public_state(self) -> PublicKnowledgeState:
        pass

    @abstractmethod
    def is_solved(self) -> bool:
        pass

    @abstractmethod
    def apply_forced_verdict(self, cell_id: str, verdict: VerdictStatus) -> Optional[Clue]:
        pass

    @abstractmethod
    def export_full_puzzle_for_audit(self) -> FullPuzzleAuditData:
        pass
