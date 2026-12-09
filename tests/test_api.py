"""Integration test suite for FastAPI real-time cyberbullying detection endpoints."""

import time
import numpy as np
import pytest
from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_health_endpoint():
    """Verify /health returns HTTP 200 with status ok."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["model_loaded"] is True


def test_predict_single_bullying_and_neutral():
    """Verify /predict on bullying and neutral text samples."""
    # Bullying sample
    res_b = client.post("/predict?explain=true", json={"text": "Shut up you pathetic loser, kill yourself!"})
    assert res_b.status_code == 200
    data_b = res_b.json()
    assert "id" in data_b
    assert data_b["is_bullying"] is True
    assert data_b["explanation_html"] is not None

    # Neutral sample
    res_n = client.post("/predict?explain=false", json={"text": "Good morning my friend, have a wonderful day!"})
    assert res_n.status_code == 200
    data_n = res_n.json()
    assert "id" in data_n
    assert data_n["is_bullying"] is False


def test_history_and_patch_moderator_action():
    """Verify /history retrieves records and PATCH /history/{id} updates moderator action."""
    # Post a test record first
    res_post = client.post("/predict", json={"text": "You are complete trash get out of here!"})
    record_id = res_post.json()["id"]

    # Retrieve history
    res_hist = client.get("/history?limit=50")
    assert res_hist.status_code == 200
    history_list = res_hist.json()
    assert len(history_list) > 0
    target_item = next((item for item in history_list if item["id"] == record_id), None)
    assert target_item is not None

    # Patch moderator action
    res_patch = client.patch(f"/history/{record_id}", json={"moderator_action": "confirmed"})
    assert res_patch.status_code == 200
    patched_data = res_patch.json()
    assert patched_data["moderator_action"] == "confirmed"
    assert patched_data["reviewed_at"] is not None


def test_api_latency_benchmark():
    """Benchmark 10 consecutive /predict API requests and print average + p95 latency."""
    latencies = []
    sample_text = "Testing API inference latency performance."

    for _ in range(10):
        t0 = time.perf_counter()
        res = client.post("/predict", json={"text": sample_text})
        duration_ms = (time.perf_counter() - t0) * 1000
        assert res.status_code == 200
        latencies.append(duration_ms)

    avg_lat = float(np.mean(latencies))
    p95_lat = float(np.percentile(latencies, 95))

    print("\n=================== API LATENCY BENCHMARK (10 CALLS) ===================")
    print(f"Average Latency : {avg_lat:.2f} ms")
    print(f"P95 Latency     : {p95_lat:.2f} ms")
    print("=======================================================================")
