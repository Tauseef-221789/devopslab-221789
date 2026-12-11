from app import app


def test_home():
    with app.test_client() as client:
        response = client.get("/")
        assert response.status_code == 200
        assert response.get_json()["status"] == "success"


def test_health():
    with app.test_client() as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.get_json()["source"] == "CSV benchmark results"


def test_hello():
    with app.test_client() as client:
        response = client.get("/api/hello")
        assert response.status_code == 200
        assert response.get_json()["message"] == "Hello from Flask Backend!"


def test_results_endpoint():
    with app.test_client() as client:
        response = client.get("/api/results?setting=paper_style")
        payload = response.get_json()
        assert response.status_code == 200
        assert payload["status"] == "success"
        assert payload["count"] == 18
        assert payload["best"]["test_accuracy"] >= 0.9


def test_summary_endpoint():
    with app.test_client() as client:
        response = client.get("/api/summary")
        payload = response.get_json()
        assert response.status_code == 200
        assert payload["experiment_count"] == 36
        assert payload["best_paper"]["Model"] == "Random Forest"


def test_unknown_model_is_rejected():
    with app.test_client() as client:
        response = client.get("/api/results?setting=paper_style&model=unknown")
        assert response.status_code == 404


def test_staged_model_status():
    with app.test_client() as client:
        response = client.get("/api/model-status")
        payload = response.get_json()
        assert response.status_code == 200
        assert payload["stage_1_delay_classifier"] == "not_available"
        assert payload["stage_2_duration_regressor"] == "not_available"


def test_staged_prediction_rejects_missing_fields():
    with app.test_client() as client:
        response = client.post("/api/predict/staged", json={"scheduled_hour": 10})
        payload = response.get_json()
        assert response.status_code == 400
        assert "distance_miles" in payload["missing_fields"]


def test_staged_prediction_returns_unavailable_without_model():
    with app.test_client() as client:
        response = client.post("/api/predict/staged", json={
            "scheduled_hour": 10,
            "distance_miles": 800,
            "carrier": "AA",
            "origin": "DFW",
            "destination": "LAX"
        })
        payload = response.get_json()
        assert response.status_code == 503
        assert payload["status"] == "unavailable"
