from typing import TypedDict, Optional, List
from dataclasses import dataclass, field


@dataclass
class SimilarCase:
    log_id: str
    similarity_score: float
    failure_type: str
    component: str
    root_cause: str
    resolution: str
    platform: str
    snippet: str


@dataclass
class DiagnosisResult:
    root_cause: str
    confidence: float
    confidence_label: str
    affected_components: List[str]
    failure_type: str
    severity: str
    explanation: str
    recommended_actions: List[str]
    similar_cases: List[SimilarCase]
    bug_report_title: str
    bug_report_description: str
    mock_mode: bool = True


class AgentState(TypedDict):
    raw_log: str
    platform: str
    build_id: str

    # Node outputs
    failure_type: Optional[str]
    component: Optional[str]
    severity: Optional[str]
    keywords: Optional[List[str]]

    similar_cases: Optional[List[SimilarCase]]

    root_cause: Optional[str]
    confidence: Optional[float]
    confidence_label: Optional[str]
    affected_components: Optional[List[str]]
    explanation: Optional[str]
    recommended_actions: Optional[List[str]]

    bug_report_title: Optional[str]
    bug_report_description: Optional[str]

    error: Optional[str]
    current_step: Optional[str]
    mock_mode: Optional[bool]