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
        assert response.get_json()["message"] == "Flask backend is healthy"


def test_hello():
    with app.test_client() as client:
        response = client.get("/api/hello")
        assert response.status_code == 200
        assert response.get_json()["message"] == "Hello from Flask Backend!"
