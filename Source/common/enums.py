from enum import Enum

class VerdictStatus(Enum):
    CRIMINAL = "CRIMINAL"
    INNOCENT = "INNOCENT"
    UNKNOWN = "UNKNOWN"
    INCONSISTENT = "INCONSISTENT"

class MoveValidationResult(Enum):
    ACCEPTED = "ACCEPTED"
    NOT_PROVABLE = "NOT_PROVABLE"
    CONTRADICTED = "CONTRADICTED"
    INCONSISTENT = "INCONSISTENT"

class ClueType(Enum):
    FACT = "FACT"
    SAME = "SAME"
    DIFFERENT = "DIFFERENT"
    EXACTLY = "EXACTLY"
    AT_LEAST = "AT_LEAST"
    AT_MOST = "AT_MOST"
    PARITY = "PARITY"
    COMPARE_REGION = "COMPARE_REGION"

class CompareOperator(Enum):
    EQ = "=="
    NE = "!="
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="

class RegionType(Enum):
    ROW = "ROW"
    COL = "COL"
    NEIGHBORS = "NEIGHBORS"
    EXPLICIT = "EXPLICIT"
    COMMON_NEIGHBORS = "COMMON_NEIGHBORS"
    CORNERS = "CORNERS"

class LoopTerminalState(Enum):
    SOLVED = "SOLVED"
    STUCK_AMBIGUOUS = "STUCK_AMBIGUOUS"
    INCONSISTENT_KB = "INCONSISTENT_KB"
    TIMEOUT = "TIMEOUT"
