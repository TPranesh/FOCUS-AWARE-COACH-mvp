import urllib.request
import urllib.error
import json
import sys
import time

url = "http://127.0.0.1:8001/api/submit"

def test_request(learning_mode, active_topic, code, student_response, scenario_name):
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
        with urllib.request.urlopen(req, timeout=45) as response:
            res = json.loads(response.read().decode("utf-8"))
            print(f"\n==========================================")
            print(f"VERIFICATION SCENARIO: {scenario_name}")
            print(f"Student sent: '{student_response}'")
            print(f"------------------------------------------")
            guidance = res.get("guidance", "")
            encoded_guidance = guidance.encode(sys.stdout.encoding or 'utf-8', errors='replace').decode(sys.stdout.encoding or 'utf-8')
            print("Coach Response:\n", encoded_guidance)
            print(f"==========================================")
    except urllib.error.HTTPError as e:
        print(f"HTTP Error for {scenario_name}:", e.code, e.read().decode())
    except Exception as e:
        print(f"Error for {scenario_name}:", e)

# Scenario 1: Show me code
test_request(
    learning_mode="concept_learning",
    active_topic="variables",
    code="",
    student_response="Show me code.",
    scenario_name="Scenario 1 (Show me code -> Expect Theory, Code, Explanation, 1 Question)"
)
time.sleep(2)

# Scenario 2: Teach me
test_request(
    learning_mode="concept_learning",
    active_topic="variables",
    code="",
    student_response="I don't know. Teach me.",
    scenario_name="Scenario 2 (Confusion/Teach -> Expect Socratic override: Teach first, 1 Question)"
)
time.sleep(2)

# Scenario 3: Another example
test_request(
    learning_mode="concept_learning",
    active_topic="variables",
    code="",
    student_response="Show another example.",
    scenario_name="Scenario 3 (Another example -> Expect analogy replacement, no mixing)"
)
time.sleep(2)

# Scenario 4: Explain loops
test_request(
    learning_mode="concept_learning",
    active_topic="loops",
    code="",
    student_response="Explain loops.",
    scenario_name="Scenario 4 (Explain Concept -> Expect full 7-step sequence)"
)
time.sleep(2)

# Scenario 5: I answered correctly
test_request(
    learning_mode="concept_learning",
    active_topic="variables",
    code="",
    student_response="I answered correctly.",
    scenario_name="Scenario 5 (Correct answer -> Stay on concept, do not advance too quickly)"
)
