import urllib.request
import urllib.error
import json
import sys

url = "http://127.0.0.1:8000/api/submit"

def test_request(learning_mode, active_topic, code, student_response, description):
    payload = {
        "code": code,
        "problem_id": active_topic if learning_mode == "concept_learning" else "open_chat",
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
        with urllib.request.urlopen(req, timeout=40) as response:
            res = json.loads(response.read().decode("utf-8"))
            print(f"\n==========================================")
            print(f"TEST: {description}")
            print(f"Mode: {learning_mode} | Topic: {active_topic}")
            print(f"Student: '{student_response}'")
            print(f"------------------------------------------")
            print("Coach Response:\n", res.get("guidance"))
            print(f"==========================================")
    except urllib.error.HTTPError as e:
        print("HTTP Error:", e.code, e.read().decode())
    except Exception as e:
        print("Error:", e)

# Test case 1: Off-topic programming
test_request(
    learning_mode="concept_learning",
    active_topic="variables",
    code="",
    student_response="can you explain recursion to me?",
    description="Off-Topic Programming (Student asks about recursion while topic is variables)"
)

# Test case 2: Off-topic other
test_request(
    learning_mode="concept_learning",
    active_topic="variables",
    code="",
    student_response="I'm eating pizza and it is really good",
    description="Off-Topic Other (Student talks about eating pizza)"
)
