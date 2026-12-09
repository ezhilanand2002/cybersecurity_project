"""Pydantic schemas for request validation and API response formatting."""

import datetime
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field


# Existing Cyberbullying Schemas
class PredictionRequest(BaseModel):
    """Schema for single text prediction request."""
    text: str = Field(..., min_length=1)


class BatchPredictionRequest(BaseModel):
    """Schema for batch text prediction request."""
    texts: List[str] = Field(..., min_length=1)


class PredictionResponse(BaseModel):
    """Schema for prediction response payload."""
    id: Optional[int] = None
    input_text: str
    clean_text: Optional[str] = None
    label: int
    severity: Optional[str] = None
    risk_score: Optional[float] = None
    confidence: float
    is_bullying: bool
    all_scores: Dict[str, float]
    explanation_html: Optional[str] = None
    created_at: Optional[str] = None
    moderator_action: Optional[str] = None
    reviewed_at: Optional[str] = None


class BatchPredictionResponse(BaseModel):
    """Schema for batch predictions response payload."""
    predictions: List[PredictionResponse]


class ModeratorActionRequest(BaseModel):
    """Schema for updating moderator action on a prediction record."""
    moderator_action: str


class HealthResponse(BaseModel):
    """Schema for system health check endpoint."""
    status: str = "ok"
    model_loaded: bool = True
    database: str = "connected"
    timestamp: str = Field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


# Upgrade: English + Tanglish Threat Detection Schemas
class ThreatDetectRequest(BaseModel):
    """Schema for threat detection request payload."""
    text: str = Field(..., min_length=1)


class BatchThreatDetectRequest(BaseModel):
    """Schema for batch threat detection request payload."""
    texts: List[str] = Field(..., min_length=1)


class ThreatDetectResponse(BaseModel):
    """Schema for threat detection response payload matching specification format."""
    id: Optional[int] = None
    originalText: str
    normalizedText: str
    language: str
    riskScore: int
    severity: str
    classification: List[str]
    detectedIndicators: List[str]
    urlRisk: str
    confidence: float
    recommendation: str
    createdAt: Optional[str] = None


class BatchThreatDetectResponse(BaseModel):
    """Schema for batch threat detection response payload."""
    predictions: List[ThreatDetectResponse]


class RuleCreateRequest(BaseModel):
    """Schema for creating a new dynamic threat detection rule."""
    name: str
    language: str = "All" # 'All', 'English', 'Tanglish', 'Mixed (English+Tanglish)'
    patternCondition: str
    category: str
    severity: str
    riskScore: int = 80
    recommendation: Optional[str] = None
    isActive: bool = True


class RulePatchRequest(BaseModel):
    """Schema for updating/deactivating a threat detection rule."""
    isActive: Optional[bool] = None
    riskScore: Optional[int] = None
    severity: Optional[str] = None
    language: Optional[str] = None
    recommendation: Optional[str] = None


class RuleResponse(BaseModel):
    """Schema for dynamic threat rule representation."""
    id: int
    name: str
    language: str = "All"
    patternCondition: str
    category: str
    severity: str
    riskScore: int
    recommendation: Optional[str] = None
    isActive: bool
    createdAt: Optional[str] = None

