from dataclasses import dataclass, field
from typing import List, Dict, Optional
from common.enums import (
    VerdictStatus, MoveValidationResult, ClueType, CompareOperator,
    RegionType, LoopTerminalState
)

@dataclass(frozen=True)
class RegionSpec:
    region_type: RegionType
    row_index: Optional[int] = None          # 1..N (1-indexed) cho ROW
    col_letter: Optional[str] = None         # "A".."Z" cho COL
    center_cell: Optional[str] = None        # Mã ô cho NEIGHBORS hoặc COMMON_NEIGHBORS
    second_cell: Optional[str] = None        # Mã ô thứ 2 cho COMMON_NEIGHBORS
    explicit_cells: List[str] = field(default_factory=list)

@dataclass(frozen=True)
class Clue:
    clue_id: str
    owner_cell: str
    clue_type: ClueType
    region: Optional[RegionSpec] = None
    secondary_region: Optional[RegionSpec] = None
    target_cells: List[str] = field(default_factory=list)
    count_k: Optional[int] = None
    fact_status: Optional[VerdictStatus] = None
    parity_val: Optional[int] = None
    compare_op: Optional[CompareOperator] = None
    display_text: str = ""

@dataclass(frozen=True)
class CharacterCardPublic:
    cell_id: str
    name: str
    profession: str
    is_revealed: bool
    known_status: Optional[VerdictStatus] = None
    revealed_clue: Optional[Clue] = None

@dataclass(frozen=True)
class PublicKnowledgeState:
    puzzle_id: str
    grid_size: int
    ordered_cells: List[str]
    cards: Dict[str, CharacterCardPublic]

    def get_proved_verdicts(self) -> Dict[str, VerdictStatus]:
        return {
            cid: self.cards[cid].known_status
            for cid in self.ordered_cells
            if self.cards[cid].is_revealed
            and self.cards[cid].known_status in (VerdictStatus.CRIMINAL, VerdictStatus.INNOCENT)
        }

    def get_revealed_clues(self) -> List[Clue]:
        return [
            self.cards[cid].revealed_clue
            for cid in self.ordered_cells
            if self.cards[cid].is_revealed and self.cards[cid].revealed_clue is not None
        ]

    def get_unsolved_cells(self) -> List[str]:
        return [cid for cid in self.ordered_cells if not self.cards[cid].is_revealed]

@dataclass
class CNFKnowledgeBase:
    clauses: List[List[int]]
    char_to_var: Dict[str, int]
    var_to_char: Dict[int, str]
    num_primary_vars: int
    num_aux_vars: int
    clue_clause_map: Dict[str, List[List[int]]] = field(default_factory=dict)
    unit_clauses: List[List[int]] = field(default_factory=list)

    @property
    def total_vars(self) -> int:
        return self.num_primary_vars + self.num_aux_vars

    @property
    def num_clauses(self) -> int:
        return len(self.clauses)

@dataclass
class DPLLStats:
    sat_calls: int = 0
    decisions: int = 0
    propagations: int = 0
    backtracks: int = 0
    runtime_sec: float = 0.0

    def merge(self, other: "DPLLStats") -> None:
        self.sat_calls += other.sat_calls
        self.decisions += other.decisions
        self.propagations += other.propagations
        self.backtracks += other.backtracks
        self.runtime_sec += other.runtime_sec

    def __add__(self, other: "DPLLStats") -> "DPLLStats":
        return DPLLStats(
            sat_calls=self.sat_calls + other.sat_calls,
            decisions=self.decisions + other.decisions,
            propagations=self.propagations + other.propagations,
            backtracks=self.backtracks + other.backtracks,
            runtime_sec=self.runtime_sec + other.runtime_sec,
        )

@dataclass
class DPLLResult:
    is_sat: bool
    model: Optional[Dict[int, bool]]
    stats: DPLLStats

@dataclass
class CharacterClassification:
    cell_id: str
    status: VerdictStatus
    sat_queries_log: List[str]
    stats: DPLLStats

@dataclass
class ValidationResponse:
    result: MoveValidationResult
    forced_status: VerdictStatus
    message: str
    stats: DPLLStats

@dataclass
class HintResponse:
    has_hint: bool
    target_cell: Optional[str] = None
    inferred_status: Optional[VerdictStatus] = None
    supporting_clue_ids: List[str] = field(default_factory=list)
    referenced_cells: List[str] = field(default_factory=list)
    stats: DPLLStats = field(default_factory=DPLLStats)

@dataclass
class DeductionTraceStep:
    step_number: int
    active_clue_ids: List[str]
    target_cell: str
    sat_queries: List[str]
    verdict: VerdictStatus
    newly_revealed_clue_id: Optional[str]
    step_stats: DPLLStats

@dataclass
class UniquenessReport:
    is_unique: bool
    has_solution: bool
    primary_solution: Optional[Dict[str, VerdictStatus]]
    alternate_solution: Optional[Dict[str, VerdictStatus]]
    semantic_verified: bool
    stats: DPLLStats

@dataclass
class FullPuzzleAuditData:
    puzzle_id: str
    grid_size: int
    ordered_cells: List[str]
    initial_facts: Dict[str, VerdictStatus]
    all_clues: List[Clue]

@dataclass
class ExperimentRow:
    puzzle_id: str
    grid_size: int
    terminal_state: LoopTerminalState
    is_unique_puzzle: bool
    num_primary_vars: int
    num_aux_vars: int
    num_clauses_final: int
    num_deduction_steps: int
    sat_calls: int
    decisions: int
    propagations: int
    backtracks: int
    total_runtime_sec: float
