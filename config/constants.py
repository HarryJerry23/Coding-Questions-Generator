from enum import Enum


class Toughness(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"


class Decision(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    KEEP = "KEEP"
    REVISE = "REVISE"
    ALLOW_WITH_NOTE = "ALLOW_WITH_NOTE"
    PASS = "PASS"
    REGEN = "REGEN"


class ContentType(str, Enum):
    READING_MATERIAL = "reading_material"
    SESSION_CODE = "session_code"
    CONCEPT_NOTE = "concept_note"
    OUT_OF_SCOPE_RULE = "out_of_scope_rule"


class RecordType(str, Enum):
    USE_CASE_DECISION = "use_case_decision"
    SCOPE_FLAG = "scope_flag"
    TEST_PATTERN = "test_pattern"
    SPLIT_EXAMPLE = "split_example"


class DifficultyFlag(str, Enum):
    TOO_EASY = "TOO_EASY"
    CALIBRATED = "CALIBRATED"
    TOO_HARD = "TOO_HARD"
    UNSET = "UNSET"


class ScopeVerdict(str, Enum):
    PASS = "PASS"
    REVISE = "REVISE"


class VerificationVerdict(str, Enum):
    PASS = "PASS"
    REGEN = "REGEN"


class DevGateAction(str, Enum):
    APPROVE = "APPROVE"
    REGENERATE = "REGENERATE"
    APPROVE_MODIFIED = "APPROVE_MODIFIED"
