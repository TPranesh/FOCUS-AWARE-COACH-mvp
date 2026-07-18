from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

response = client.post(
    "/api/submit",
    json={
        "code": "print('hello')",
        "problem_id": "P1",
        "blur_count": 0,
        "student_response": "What is next?"
    }
)
print("Status Code:", response.status_code)
print("Response JSON:", response.json())
