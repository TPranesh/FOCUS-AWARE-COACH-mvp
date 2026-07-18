import urllib.request
import urllib.error
import json

url = "http://127.0.0.1:8000/api/submit"

def test_request(learning_mode, active_topic, code, student_response):
    payload = {
        "code": code,
        "problem_id": active_topic,
        "blur_count": 0,
        "student_response": student_response,
        "learning_mode": learning_mode,
        "active_topic": active_topic
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req) as response:
            res = json.loads(response.read().decode("utf-8"))
            print(f"\n--- Test Mode: {learning_mode} | Topic: {active_topic} ---")
            print("Response:", res)
    except urllib.error.HTTPError as e:
        print("HTTP Error:", e.code, e.read().decode())
    except Exception as e:
        print("Error:", e)

# Test Concept Learning Mode
test_request(
    learning_mode="concept_learning",
    active_topic="if_else",
    code="score = 85\nif score >= 90:\n    print('A')\nelif score >= 80:\n    print('B')",
    student_response="is my if condition correct?"
)

# Test Open Programming Chat Mode
test_request(
    learning_mode="open_chat",
    active_topic="recursion",
    code="def greet():\n    print('hello')",
    student_response="how do I call a function in Python?"
)
