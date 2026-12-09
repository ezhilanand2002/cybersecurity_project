"""FastAPI application for real-time cyberbullying and English+Tanglish cybersecurity threat detection."""

import datetime
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import List, Optional

import uvicorn
from fastapi import FastAPI, Depends, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from src.api.schemas import (
    PredictionRequest,
    BatchPredictionRequest,
    PredictionResponse,
    BatchPredictionResponse,
    ModeratorActionRequest,
    HealthResponse,
    ThreatDetectRequest,
    BatchThreatDetectRequest,
    ThreatDetectResponse,
    BatchThreatDetectResponse,
    RuleCreateRequest,
    RulePatchRequest,
    RuleResponse,
    FullAnalyzeRequest,
    URLAnalyzeRequest,
    BatchAnalyzeRequest,
    ModerationReviewRequest,
)
from src.api.analytics_service import (
    build_dashboard_analytics,
    inspect_urls_detailed,
    list_builtin_datasets,
    run_batch_intelligence,
    run_full_intelligence_analysis,
)
from src.db.models import PredictionRecord, ThreatDetectionRecord, ThreatRule, ThreatLexicon, AuditAssessmentRecord, ModerationAuditLog
from src.db.session import init_db, get_db
from src.explainability.explain import explain_text
from src.models.severity_inference import Phase5SeverityPredictor, get_severity_predictor
from src.models.transformer import predict as transformer_predict
from src.models.baseline import BaselinePipeline
from src.preprocessing.clean_text import TextCleaner
from src.threat_detection.analyzer import CybersecurityThreatAnalyzer
from src.threat_detection.lexicon_rules import DEFAULT_RULES, ENGLISH_CREDENTIALS, TANGLISH_CREDENTIALS

SEVERITY_LABELS = ["None", "Low", "Medium", "High"]
SEVERITY_WEIGHTS = [0.0, 33.33, 66.67, 100.0]

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

# Global state holders
text_cleaner: Optional[TextCleaner] = None
threat_analyzer: Optional[CybersecurityThreatAnalyzer] = None
severity_predictor: Optional[Phase5SeverityPredictor] = None
model_dir = "improve/models_v2_opt"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager: initializes DB tables and pre-warms threat analyzers at startup."""
    global text_cleaner, threat_analyzer, severity_predictor
    logger.info("Initializing system resources at startup...")
    
    # Initialize DB
    init_db()
    
    # Initialize TextCleaner & Threat Analyzer
    text_cleaner = TextCleaner()
    threat_analyzer = CybersecurityThreatAnalyzer()

    # Pre-warm Phase 5 4-class stacked severity model
    logger.info("Loading frozen Phase 5 4-class cyberbullying classification stack...")
    try:
        severity_predictor = get_severity_predictor()
        severity_predictor.predict("Warmup prediction test")
        logger.info("Phase 5 4-class severity predictor pre-warmed successfully.")
    except Exception as e:
        logger.warning(f"Could not pre-warm Phase 5 predictor: {e}")

    yield
    logger.info("Shutting down API service.")


app = FastAPI(
    title="Real-Time Cyberbullying & Cybersecurity Threat Detection API",
    description="Production-grade REST API for real-time cyberbullying text analysis and English+Tanglish cybersecurity threat detection.",
    version="2.0.0",
    lifespan=lifespan
)

# Enable CORS for localhost and local network development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_request_latency(request: Request, call_next):
    """Middleware measuring and logging per-request latency."""
    start_time = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"
    logger.info(f"[{request.method}] {request.url.path} - Status: {response.status_code} - Latency: {duration_ms:.2f}ms")
    return response


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check():
    """System health check endpoint."""
    return HealthResponse(
        status="ok",
        model_loaded=True,
        database="connected"
    )


# =====================================================================
# V1: CYBERBULLYING DETECTION ENDPOINTS (PRESERVED)
# =====================================================================

def _derive_severity_and_risk(label: int, all_scores: dict) -> tuple[str, float]:
    severity = SEVERITY_LABELS[label] if 0 <= label < len(SEVERITY_LABELS) else ("High" if label else "None")
    if all_scores and all(k in all_scores for k in SEVERITY_LABELS):
        risk = sum(SEVERITY_WEIGHTS[i] * float(all_scores[SEVERITY_LABELS[i]]) for i in range(4))
        return severity, round(min(100.0, max(0.0, risk)), 2)
    fallback_risk = SEVERITY_WEIGHTS[label] if 0 <= label < len(SEVERITY_WEIGHTS) else 0.0
    return severity, round(fallback_risk, 2)


def _to_prediction_response(record: PredictionRecord, explanation_html: Optional[str] = None, risk_override: Optional[float] = None) -> PredictionResponse:
    scores = record.all_scores or {}
    severity, computed_risk = _derive_severity_and_risk(record.predicted_label, scores)
    return PredictionResponse(
        id=record.id,
        input_text=record.input_text,
        clean_text=record.clean_text,
        label=record.predicted_label,
        severity=severity,
        risk_score=risk_override if risk_override is not None else computed_risk,
        confidence=record.confidence,
        is_bullying=record.is_bullying,
        all_scores=scores,
        explanation_html=explanation_html,
        created_at=record.created_at.isoformat() if record.created_at else None,
        moderator_action=record.moderator_action,
        reviewed_at=record.reviewed_at.isoformat() if record.reviewed_at else None,
    )


@app.post("/predict", response_model=PredictionResponse, tags=["Cyberbullying V1"])
def predict_single(
    payload: PredictionRequest,
    explain: bool = Query(False, description="Set to true to compute token attribution HTML visualization"),
    db: Session = Depends(get_db)
):
    """Analyze a single text message for 4-class cyberbullying severity, record history in DB, and optionally explain."""
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Input text cannot be empty.")

    global severity_predictor
    risk_override: Optional[float] = None
    try:
        if severity_predictor is None:
            severity_predictor = get_severity_predictor()
        res = severity_predictor.predict(payload.text)
        clean_txt = res.get("clean_text") or (text_cleaner.clean_pipeline(payload.text) if text_cleaner else payload.text)
        risk_override = res.get("risk_score")
    except Exception as e:
        logger.warning(f"Phase 5 severity inference error, falling back to transformer: {e}")
        clean_txt = text_cleaner.clean_pipeline(payload.text) if text_cleaner else payload.text
        try:
            res = transformer_predict(payload.text, model_dir="models_saved/transformer")
        except Exception:
            baseline_pipeline = BaselinePipeline()
            res = baseline_pipeline.predict(payload.text)
            res["all_scores"] = {
                "0": round(1.0 - res["confidence"] if res["is_bullying"] else res["confidence"], 4),
                "1": round(res["confidence"] if res["is_bullying"] else 1.0 - res["confidence"], 4),
            }

    explanation_html = None
    if explain:
        try:
            _, explanation_html = explain_text(payload.text, model_dir=model_dir)
        except Exception as e:
            logger.warning(f"Could not generate explanation: {e}")

    record = PredictionRecord(
        input_text=payload.text,
        clean_text=clean_txt,
        predicted_label=res["label"],
        confidence=res["confidence"],
        is_bullying=res["is_bullying"],
        all_scores=res["all_scores"],
        created_at=datetime.datetime.utcnow()
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return _to_prediction_response(record, explanation_html=explanation_html, risk_override=risk_override)


@app.post("/predict/batch", response_model=BatchPredictionResponse, tags=["Cyberbullying V1"])
def predict_batch(
    payload: BatchPredictionRequest,
    db: Session = Depends(get_db)
):
    """Batch analyze multiple text messages for 4-class cyberbullying severity."""
    global severity_predictor
    valid_texts = [t for t in payload.texts if t.strip()]
    if not valid_texts:
        return BatchPredictionResponse(predictions=[])

    try:
        if severity_predictor is None:
            severity_predictor = get_severity_predictor()
        batch_res = severity_predictor.predict_batch(valid_texts)
    except Exception as e:
        logger.warning(f"Batch Phase 5 predictor failed, falling back per item: {e}")
        batch_res = [transformer_predict(t, model_dir="models_saved/transformer") for t in valid_texts]

    results = []
    for txt, res in zip(valid_texts, batch_res):
        clean_txt = res.get("clean_text") or (text_cleaner.clean_pipeline(txt) if text_cleaner else txt)
        record = PredictionRecord(
            input_text=txt,
            clean_text=clean_txt,
            predicted_label=res["label"],
            confidence=res["confidence"],
            is_bullying=res["is_bullying"],
            all_scores=res["all_scores"],
            created_at=datetime.datetime.utcnow()
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        results.append(_to_prediction_response(record, risk_override=res.get("risk_score")))

    return BatchPredictionResponse(predictions=results)


@app.get("/history", response_model=List[PredictionResponse], tags=["Cyberbullying V1"])
def get_history(
    limit: int = Query(50, ge=1, le=500),
    is_bullying: Optional[bool] = Query(None, description="Filter history by cyberbullying flag"),
    db: Session = Depends(get_db)
):
    """Retrieve recent cyberbullying prediction history from database."""
    query = db.query(PredictionRecord)
    if is_bullying is not None:
        query = query.filter(PredictionRecord.is_bullying == is_bullying)

    records = query.order_by(PredictionRecord.created_at.desc()).limit(limit).all()
    return [_to_prediction_response(r) for r in records]


@app.patch("/history/{record_id}", response_model=PredictionResponse, tags=["Cyberbullying V1"])
def update_moderator_action(
    record_id: int,
    payload: ModeratorActionRequest,
    db: Session = Depends(get_db)
):
    """Update moderator review action ('confirmed' or 'overturned') on a prediction record."""
    record = db.query(PredictionRecord).filter(PredictionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Prediction record with ID {record_id} not found.")

    record.moderator_action = payload.moderator_action
    record.reviewed_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(record)

    return _to_prediction_response(record)


# =====================================================================
# V2: ENGLISH + TANGLISH CYBERSECURITY THREAT DETECTION ENDPOINTS
# =====================================================================

@app.post("/api/v2/threat-detect", response_model=ThreatDetectResponse, tags=["Threat Detection V2"])
def threat_detect_single(
    payload: ThreatDetectRequest,
    db: Session = Depends(get_db)
):
    """Real-time English and Tanglish cybersecurity threat detection endpoint."""
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Input text cannot be empty.")

    # Fetch active rules from DB if present
    db_rules = []
    try:
        rules_in_db = db.query(ThreatRule).filter(ThreatRule.is_active == True).all()
        db_rules = [r.to_dict() for r in rules_in_db]
    except Exception as e:
        logger.warning(f"Could not fetch dynamic DB rules, using default rule engine: {e}")

    analyzer = threat_analyzer if threat_analyzer else CybersecurityThreatAnalyzer()
    res = analyzer.analyze(payload.text, db_rules=db_rules)

    # Persist threat record to DB
    record = ThreatDetectionRecord(
        original_text=res["originalText"],
        normalized_text=res["normalizedText"],
        language=res["language"],
        risk_score=res["riskScore"],
        severity=res["severity"],
        categories=res["classification"],
        detected_indicators=res["detectedIndicators"],
        url_risk=res["urlRisk"],
        confidence=res["confidence"],
        recommendation=res["recommendation"],
        created_at=datetime.datetime.utcnow()
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    dict_res = record.to_dict()
    return ThreatDetectResponse(**dict_res)


@app.post("/api/v2/threat-detect/batch", response_model=BatchThreatDetectResponse, tags=["Threat Detection V2"])
def threat_detect_batch(
    payload: BatchThreatDetectRequest,
    db: Session = Depends(get_db)
):
    """Batch analyze multiple text messages for English & Tanglish cybersecurity threats."""
    analyzer = threat_analyzer if threat_analyzer else CybersecurityThreatAnalyzer()
    results = []

    for txt in payload.texts:
        if not txt.strip():
            continue
        res = analyzer.analyze(txt)
        record = ThreatDetectionRecord(
            original_text=res["originalText"],
            normalized_text=res["normalizedText"],
            language=res["language"],
            risk_score=res["riskScore"],
            severity=res["severity"],
            categories=res["classification"],
            detected_indicators=res["detectedIndicators"],
            url_risk=res["urlRisk"],
            confidence=res["confidence"],
            recommendation=res["recommendation"],
            created_at=datetime.datetime.utcnow()
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        results.append(ThreatDetectResponse(**record.to_dict()))

    return BatchThreatDetectResponse(predictions=results)


@app.get("/api/v2/threat-history", response_model=List[ThreatDetectResponse], tags=["Threat Detection V2"])
def get_threat_history(
    limit: int = Query(50, ge=1, le=500),
    severity: Optional[str] = Query(None, description="Filter by severity e.g. HIGH, CRITICAL, SAFE"),
    language: Optional[str] = Query(None, description="Filter by language e.g. English, Tanglish"),
    db: Session = Depends(get_db)
):
    """Retrieve recent cybersecurity threat detection history from database."""
    query = db.query(ThreatDetectionRecord)
    if severity:
        query = query.filter(ThreatDetectionRecord.severity == severity.upper())
    if language:
        query = query.filter(ThreatDetectionRecord.language.like(f"%{language}%"))

    records = query.order_by(ThreatDetectionRecord.created_at.desc()).limit(limit).all()
    return [ThreatDetectResponse(**r.to_dict()) for r in records]


@app.get("/api/v2/rules", response_model=List[RuleResponse], tags=["Threat Rules Admin"])
def get_threat_rules(db: Session = Depends(get_db)):
    """Retrieve all dynamic threat detection rules."""
    rules = db.query(ThreatRule).order_by(ThreatRule.id.asc()).all()
    if not rules:
        # Seed default rules if empty
        for d_rule in DEFAULT_RULES:
            r = ThreatRule(
                name=d_rule["name"],
                pattern_condition=d_rule["patternCondition"],
                category=d_rule["category"],
                severity=d_rule["severity"],
                risk_score=d_rule["riskScore"],
                is_active=d_rule["isActive"]
            )
            db.add(r)
        db.commit()
        rules = db.query(ThreatRule).order_by(ThreatRule.id.asc()).all()

    return [RuleResponse(**r.to_dict()) for r in rules]


@app.post("/api/v2/rules", response_model=RuleResponse, tags=["Threat Rules Admin"])
def create_threat_rule(
    payload: RuleCreateRequest,
    db: Session = Depends(get_db)
):
    """Add a new dynamic threat detection rule to the database without restarting server."""
    rule = ThreatRule(
        name=payload.name,
        language=payload.language,
        pattern_condition=payload.patternCondition,
        category=payload.category,
        severity=payload.severity.upper(),
        risk_score=payload.riskScore,
        recommendation=payload.recommendation,
        is_active=payload.isActive,
        created_at=datetime.datetime.utcnow()
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return RuleResponse(**rule.to_dict())



@app.patch("/api/v2/rules/{rule_id}", response_model=RuleResponse, tags=["Threat Rules Admin"])
def update_threat_rule(
    rule_id: int,
    payload: RulePatchRequest,
    db: Session = Depends(get_db)
):
    """Update or toggle active status on a dynamic threat detection rule."""
    rule = db.query(ThreatRule).filter(ThreatRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail=f"Threat rule with ID {rule_id} not found.")

    if payload.isActive is not None:
        rule.is_active = payload.isActive
    if payload.riskScore is not None:
        rule.risk_score = payload.riskScore
    if payload.severity is not None:
        rule.severity = payload.severity.upper()

    db.commit()
    db.refresh(rule)
    return RuleResponse(**rule.to_dict())


@app.get("/api/v2/lexicon", tags=["Threat Rules Admin"])
def get_lexicons():
    """Retrieve pre-populated English & Tanglish threat vocabulary lexicons."""
    return {
        "englishCredentials": list(ENGLISH_CREDENTIALS),
        "tanglishCredentials": list(TANGLISH_CREDENTIALS),
        "totalTerms": len(ENGLISH_CREDENTIALS) + len(TANGLISH_CREDENTIALS)
    }


# =====================================================================
# V3: ADVANCED CYBER THREAT INTELLIGENCE & NLP ANALYTICS ENDPOINTS
# =====================================================================

@app.post("/api/v3/full-analyze", tags=["Threat Intelligence V3"])
def full_intelligence_analyze(payload: FullAnalyzeRequest, db: Session = Depends(get_db)):
    """Execute unified 4-class severity, 10-vector threat radar, URL security, and explainability assessment."""
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be empty.")
    return run_full_intelligence_analysis(payload.model_dump(), db=db)


@app.post("/api/v3/analyze-urls", tags=["Threat Intelligence V3"])
def analyze_urls_endpoint(payload: URLAnalyzeRequest):
    """Inspect multiple URLs for IP hosts, shorteners, suspicious TLDs, HTTPS status, and domain patterns."""
    details = inspect_urls_detailed(payload.urls, "")
    return {"count": len(details), "urls": details}


@app.post("/api/v3/batch-analyze", tags=["Threat Intelligence V3"])
def batch_intelligence_analyze(payload: BatchAnalyzeRequest):
    """Execute batch 4-class severity and cybersecurity threat classification."""
    return run_batch_intelligence(payload.model_dump())


@app.get("/api/v3/dashboard-analytics", tags=["Threat Intelligence V3"])
def get_dashboard_analytics(
    days: int = Query(30, ge=1, le=365),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return real DB-driven KPIs, 10-vector stats, trends, heatmaps, security alerts, and verified model metrics."""
    return build_dashboard_analytics(db=db, days=days, start_date=start_date, end_date=end_date)


@app.post("/api/v3/moderation-review", tags=["Moderator Console V3"])
def submit_moderation_review(payload: ModerationReviewRequest, db: Session = Depends(get_db)):
    """Record human-controlled moderator confirmation, overturn, escalation, or dismissal with audit trail."""
    prev_label = None
    if payload.recordType == "prediction":
        rec = db.query(PredictionRecord).filter(PredictionRecord.id == payload.recordId).first()
        if not rec:
            raise HTTPException(status_code=404, detail=f"Prediction record {payload.recordId} not found.")
        prev_label = SEVERITY_LABELS[rec.predicted_label] if 0 <= rec.predicted_label < 4 else str(rec.predicted_label)
        rec.moderator_action = payload.action
        rec.reviewed_at = datetime.datetime.utcnow()

    log = ModerationAuditLog(
        record_id=payload.recordId,
        record_type=payload.recordType,
        action=payload.action,
        previous_label=prev_label,
        new_label=payload.newLabel,
        comment=payload.comment,
        moderator_id=payload.moderatorId,
        created_at=datetime.datetime.utcnow(),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"status": "recorded", "auditLog": log.to_dict()}


@app.get("/api/v3/datasets/preview", tags=["Batch Analysis V3"])
def preview_builtin_datasets():
    """List verified local evaluation splits available for batch inspection."""
    return {"datasets": list_builtin_datasets()}


if __name__ == "__main__":
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=8000, reload=True)
