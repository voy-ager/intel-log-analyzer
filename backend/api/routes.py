from fastapi import APIRouter, HTTPException, UploadFile, File, Request
from pydantic import BaseModel
from typing import Optional, List
import uuid
from datetime import datetime

from agent.graph import run_analysis
from agent.state import SimilarCase
from rag.store import add_failure, get_collection_stats
from api.config import get_settings

settings = get_settings()
router = APIRouter()

analyses_store: dict = {}


class AnalyzeRequest(BaseModel):
    log_content: str
    platform: str = "SPR-HBM"
    build_id: str = "unknown"


class SimilarCaseResponse(BaseModel):
    log_id: str
    similarity_score: float
    failure_type: str
    component: str
    root_cause: str
    resolution: str
    platform: str
    snippet: str


class AnalysisResponse(BaseModel):
    analysis_id: str
    failure_type: str
    component: str
    severity: str
    root_cause: str
    confidence: float
    confidence_label: str
    affected_components: List[str]
    explanation: str
    recommended_actions: List[str]
    similar_cases: List[SimilarCaseResponse]
    bug_report_title: str
    bug_report_description: str
    mock_mode: bool
    platform: str
    build_id: str
    created_at: str


class ApproveRequest(BaseModel):
    analysis_id: str
    edited_root_cause: Optional[str] = None
    edited_actions: Optional[List[str]] = None
    engineer_notes: Optional[str] = None


@router.post("/analyze", response_model=AnalysisResponse)
def analyze_log(request: Request, payload: AnalyzeRequest):
    # Sanitize input
    log = payload.log_content.strip()
    if not log:
        raise HTTPException(status_code=422, detail="Log content cannot be empty")
    if len(log) > 50_000:
        raise HTTPException(status_code=422, detail="Log too large — max 50,000 characters")

    # Strip null bytes and control characters that could cause issues
    import re
    log = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', log)

    # Detect obvious prompt injection attempts
    injection_patterns = [
        "ignore previous instructions",
        "ignore all instructions",
        "you are now",
        "disregard your",
        "forget everything",
    ]
    log_lower = log.lower()
    for pattern in injection_patterns:
        if pattern in log_lower:
            raise HTTPException(
                status_code=422,
                detail="Invalid log content detected"
            )

    result = run_analysis(
        raw_log=log,
        platform=payload.platform.strip()[:50],
        build_id=(payload.build_id or "unknown").strip()[:50],
    )

    if result.get("error"):
        raise HTTPException(status_code=500, detail=f"Analysis failed: {result['error']}")

    analysis_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()

    similar_cases_response = []
    for case in (result.get("similar_cases") or []):
        if isinstance(case, SimilarCase):
            similar_cases_response.append(SimilarCaseResponse(
                log_id=case.log_id,
                similarity_score=case.similarity_score,
                failure_type=case.failure_type,
                component=case.component,
                root_cause=case.root_cause,
                resolution=case.resolution,
                platform=case.platform,
                snippet=case.snippet,
            ))

    response = AnalysisResponse(
        analysis_id=analysis_id,
        failure_type=result.get("failure_type") or "Unknown",
        component=result.get("component") or "Unknown",
        severity=result.get("severity") or "medium",
        root_cause=result.get("root_cause") or "",
        confidence=result.get("confidence") or 0.5,
        confidence_label=result.get("confidence_label") or "Medium",
        affected_components=result.get("affected_components") or [],
        explanation=result.get("explanation") or "",
        recommended_actions=result.get("recommended_actions") or [],
        similar_cases=similar_cases_response,
        bug_report_title=result.get("bug_report_title") or "",
        bug_report_description=result.get("bug_report_description") or "",
        mock_mode=result.get("mock_mode") or True,
        platform=payload.platform.strip()[:50],
        build_id=(payload.build_id or "unknown").strip()[:50],
        created_at=created_at,
    )

    analyses_store[analysis_id] = {
        "response": response,
        "raw_log": log,
        "approved": False,
    }

    return response


@router.post("/analyze/upload")
async def analyze_upload(
    file: UploadFile = File(...),
    platform: str = "SPR-HBM",
    build_id: str = "unknown",
):
    allowed = {".log", ".txt", ".xml", ".json"}
    import os
    ext = os.path.splitext(file.filename or "")[-1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=422, detail=f"Unsupported file type: {ext}")

    content = await file.read(100_000)
    log_text = content.decode("utf-8", errors="replace")

    payload = AnalyzeRequest(log_content=log_text, platform=platform, build_id=build_id)
    return analyze_log(payload)


@router.post("/analyze/{analysis_id}/approve")
def approve_analysis(analysis_id: str, payload: ApproveRequest):
    if analysis_id not in analyses_store:
        raise HTTPException(status_code=404, detail="Analysis not found")

    stored = analyses_store[analysis_id]
    analysis = stored["response"]
    raw_log = stored["raw_log"]

    final_root_cause = payload.edited_root_cause or analysis.root_cause
    final_actions = payload.edited_actions or analysis.recommended_actions

    add_failure(
        log_id=f"approved_{analysis_id[:8]}",
        log_content=raw_log,
        failure_type=analysis.failure_type,
        component=analysis.component,
        platform=analysis.platform,
        root_cause=final_root_cause,
        resolution="\n".join(final_actions),
        severity=analysis.severity,
        build_id=analysis.build_id,
    )

    stored["approved"] = True
    return {
        "message": "Analysis approved and added to knowledge base",
        "analysis_id": analysis_id,
        "added_to_kb": True,
    }


@router.get("/history")
def get_history():
    return [
        {
            "analysis_id": aid,
            "failure_type": data["response"].failure_type,
            "component": data["response"].component,
            "severity": data["response"].severity,
            "platform": data["response"].platform,
            "confidence": data["response"].confidence,
            "approved": data["approved"],
            "created_at": data["response"].created_at,
        }
        for aid, data in analyses_store.items()
    ]


@router.get("/history/{analysis_id}")
def get_analysis(analysis_id: str):
    if analysis_id not in analyses_store:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return analyses_store[analysis_id]["response"]


@router.get("/knowledge-base/stats")
def kb_stats():
    stats = get_collection_stats()
    return {
        **stats,
        "llm_mode": "mock" if settings.llm_mock_mode else "live",
        "embedding_model": settings.embedding_model,
    }