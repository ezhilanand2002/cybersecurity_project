"""SQLAlchemy database models for cyberbullying prediction history and moderator actions."""

import datetime
from typing import Any, Dict, Optional
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, JSON
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class PredictionRecord(Base):
    """Database model storing historical predictions and moderator review actions."""

    __tablename__ = "prediction_records"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    input_text: str = Column(Text, nullable=False)
    clean_text: Optional[str] = Column(Text, nullable=True)
    predicted_label: int = Column(Integer, nullable=False)
    confidence: float = Column(Float, nullable=False)
    is_bullying: bool = Column(Boolean, nullable=False)
    all_scores: Dict[str, float] = Column(JSON, nullable=True)
    created_at: datetime.datetime = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    
    # Moderator review fields
    moderator_action: Optional[str] = Column(String(50), nullable=True) # e.g., 'confirmed', 'overturned'
    reviewed_at: Optional[datetime.datetime] = Column(DateTime, nullable=True)

    def to_dict(self) -> Dict[str, Any]:
        """Convert model record instance to dictionary representation."""
        return {
            "id": self.id,
            "input_text": self.input_text,
            "clean_text": self.clean_text,
            "predicted_label": self.predicted_label,
            "confidence": round(float(self.confidence), 4),
            "is_bullying": bool(self.is_bullying),
            "all_scores": self.all_scores or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "moderator_action": self.moderator_action,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None
        }


class ThreatDetectionRecord(Base):
    """Database model for storing real-time English and Tanglish cybersecurity threat detection results."""

    __tablename__ = "threat_detection_records"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    original_text: str = Column(Text, nullable=False)
    normalized_text: str = Column(Text, nullable=False)
    language: str = Column(String(50), nullable=False) # 'English', 'Tanglish', 'Mixed (English+Tanglish)'
    risk_score: int = Column(Integer, nullable=False)
    severity: str = Column(String(20), nullable=False) # 'SAFE', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    categories: Dict[str, Any] = Column(JSON, nullable=False) # List of categories e.g. ["PHISHING", "CREDENTIAL_THEFT"]
    detected_indicators: Dict[str, Any] = Column(JSON, nullable=False)
    url_risk: str = Column(String(20), nullable=False) # 'NONE', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    confidence: float = Column(Float, nullable=False)
    recommendation: str = Column(Text, nullable=False)
    created_at: datetime.datetime = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "originalText": self.original_text,
            "normalizedText": self.normalized_text,
            "language": self.language,
            "riskScore": self.risk_score,
            "severity": self.severity,
            "classification": self.categories or [],
            "detectedIndicators": self.detected_indicators or [],
            "urlRisk": self.url_risk,
            "confidence": round(float(self.confidence), 4),
            "recommendation": self.recommendation,
            "createdAt": self.created_at.isoformat() if self.created_at else None
        }


class ThreatRule(Base):
    """Database model for dynamic threat detection rules."""

    __tablename__ = "threat_rules"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name: str = Column(String(100), nullable=False)
    language: str = Column(String(50), default="All", nullable=False) # 'All', 'English', 'Tanglish', 'Mixed (English+Tanglish)'
    pattern_condition: str = Column(String(255), nullable=False) # e.g. "OTP + (send/share/sollu)"
    category: str = Column(String(50), nullable=False)
    severity: str = Column(String(20), nullable=False)
    risk_score: int = Column(Integer, nullable=False)
    recommendation: Optional[str] = Column(Text, nullable=True)
    is_active: bool = Column(Boolean, default=True, nullable=False)
    created_at: datetime.datetime = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "language": self.language or "All",
            "patternCondition": self.pattern_condition,
            "category": self.category,
            "severity": self.severity,
            "riskScore": self.risk_score,
            "recommendation": self.recommendation or "",
            "isActive": self.is_active,
            "createdAt": self.created_at.isoformat() if self.created_at else None
        }



class ThreatLexicon(Base):
    """Database model for configurable English and Tanglish threat terms."""

    __tablename__ = "threat_lexicons"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    language: str = Column(String(20), nullable=False) # 'English' or 'Tanglish'
    category: str = Column(String(50), nullable=False)
    term: str = Column(String(100), nullable=False)
    is_active: bool = Column(Boolean, default=True, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "language": self.language,
            "category": self.category,
            "term": self.term,
            "isActive": self.is_active
        }


class AuditAssessmentRecord(Base):
    """Stores privacy-safe metadata and AI scores for full threat intelligence submissions."""

    __tablename__ = "audit_assessments"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    message_preview: str = Column(String(220), nullable=False)
    source: str = Column(String(60), default="Other", nullable=False)
    category: str = Column(String(60), default="General Conversation", nullable=False)
    language: str = Column(String(60), nullable=False)
    severity: str = Column(String(20), nullable=False)
    risk_score: float = Column(Float, nullable=False)
    confidence: float = Column(Float, nullable=False)
    threat_probability: float = Column(Float, nullable=False)
    is_bullying: bool = Column(Boolean, nullable=False)
    urls_count: int = Column(Integer, default=0, nullable=False)
    suspicious_urls_count: int = Column(Integer, default=0, nullable=False)
    duration_ms: float = Column(Float, default=0.0, nullable=False)
    model_used: str = Column(String(80), nullable=False)
    detected_categories: Dict[str, Any] = Column(JSON, nullable=False)
    vector_scores: Dict[str, Any] = Column(JSON, nullable=False)
    url_findings: Dict[str, Any] = Column(JSON, nullable=True)
    created_at: datetime.datetime = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "messagePreview": self.message_preview,
            "source": self.source,
            "category": self.category,
            "language": self.language,
            "severity": self.severity,
            "riskScore": round(float(self.risk_score), 2),
            "confidence": round(float(self.confidence), 4),
            "threatProbability": round(float(self.threat_probability), 4),
            "isBullying": bool(self.is_bullying),
            "urlsCount": int(self.urls_count),
            "suspiciousUrlsCount": int(self.suspicious_urls_count),
            "durationMs": round(float(self.duration_ms), 2),
            "modelUsed": self.model_used,
            "detectedCategories": self.detected_categories or [],
            "vectorScores": self.vector_scores or {},
            "urlFindings": self.url_findings or [],
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class ModerationAuditLog(Base):
    """Audit trail of human moderator review decisions."""

    __tablename__ = "moderation_audit_logs"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    record_id: int = Column(Integer, nullable=False, index=True)
    record_type: str = Column(String(30), default="prediction", nullable=False)
    action: str = Column(String(40), nullable=False)
    previous_label: Optional[str] = Column(String(40), nullable=True)
    new_label: Optional[str] = Column(String(40), nullable=True)
    comment: Optional[str] = Column(Text, nullable=True)
    moderator_id: str = Column(String(60), default="Moderator-01", nullable=False)
    created_at: datetime.datetime = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "recordId": self.record_id,
            "recordType": self.record_type,
            "action": self.action,
            "previousLabel": self.previous_label,
            "newLabel": self.new_label,
            "comment": self.comment or "",
            "moderatorId": self.moderator_id,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }

