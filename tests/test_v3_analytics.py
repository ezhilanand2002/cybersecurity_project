"""Integration tests for V3 cyber threat intelligence, batch, URL analysis, and dashboard analytics endpoints."""

from fastapi.testclient import TestClient
from src.api.main import app


def test_v3_full_analyze_and_dashboard_analytics():
    with TestClient(app) as client:
        res = client.post("/api/v3/full-analyze", json={
            "text": "Urgent ah OTP send pannu, account block aagum http://bit.ly/verify-now",
            "source": "WhatsApp",
            "category": "Financial Communication",
            "urls": ["http://bit.ly/verify-now"],
            "analysisMode": "Full Threat Intelligence Analysis",
            "enableExplainability": True,
        })
        assert res.status_code == 200
        data = res.json()
        assert data["overall"]["threatSeverity"] in {"LOW", "MEDIUM", "HIGH"}
        assert len(data["threatVectors"]) == 10
        assert len(data["urlSecurity"]) == 1
        assert data["urlSecurity"][0]["isShortener"] is True
        assert data["moderationRecommendation"]["humanReviewRequired"] is True
        assert data["moderationRecommendation"]["autoBlocked"] is False

        dash = client.get("/api/v3/dashboard-analytics?days=30")
        assert dash.status_code == 200
        dj = dash.json()
        assert len(dj["kpis"]) == 12
        assert dj["totalDbEvents"] >= 1
        assert "test_v1" in dj["modelBenchmarks"]["test_sets"]


def test_v3_batch_and_url_inspect():
    with TestClient(app) as client:
        u_res = client.post("/api/v3/analyze-urls", json={"urls": ["http://192.168.1.5/login", "https://example.org"]})
        assert u_res.status_code == 200
        assert u_res.json()["urls"][0]["isIpBased"] is True

        b_res = client.post("/api/v3/batch-analyze", json={
            "records": [
                {"id": "1", "text": "Good morning team, let us review the slides."},
                {"id": "2", "text": "Shut up loser, kill yourself tomorrow!"},
            ]
        })
        assert b_res.status_code == 200
        bj = b_res.json()
        assert bj["summary"]["totalProcessed"] == 2
        assert len(bj["results"]) == 2
