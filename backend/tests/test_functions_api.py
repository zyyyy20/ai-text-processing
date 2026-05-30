from fastapi.testclient import TestClient

from app.main import app


def test_functions_api_returns_three_functions():
    response = TestClient(app).get("/api/functions")

    assert response.status_code == 200
    body = response.json()
    ids = [item["id"] for item in body["functions"]]
    assert ids == ["translate_zh_en", "translate_en_zh", "summarize"]
