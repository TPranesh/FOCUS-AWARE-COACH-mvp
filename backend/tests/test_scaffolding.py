import urllib.request
import urllib.error
import json
import time
import sys

url = "http://127.0.0.1:8000/api/submit"

def test_request(code, description):
    payload = {
        "code": code,
        "problem_id": "variables",
        "blur_count": 0,
        "student_response": "",
        "learning_mode": "concept_learning",
        "active_topic": "variables"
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
            print(f"STEP: {description}")
            print(f"Code submitted: '{code.strip()}'")
            print(f"AST Valid: {res.get('ast_valid')} | Guidance Type: {res.get('guidance_type')}")
            print(f"------------------------------------------")
            print("Coach Response:\n", res.get("guidance"))
            print(f"==========================================")
    except urllib.error.HTTPError as e:
        print("HTTP Error:", e.code, e.read().decode())
    except Exception as e:
        print("Error:", e)

# 1. Clear session first
try:
    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/clear_all", data=b"", method="POST"))
    print("Session cleared.")
except Exception as e:
    print("Failed to clear session:", e)

# Invalid syntax code: name has a space and quote mismatch
invalid_code = "my name = 'John"

print("Starting consecutive syntax error submissions to test Scaffolding Levels...")

# Submission 1: Should trigger Level 1 (High-level nudge)
test_request(invalid_code, "Submission 1 (Expected: Scaffolding Level 1 - Conceptual Nudge)")
time.sleep(2)  # brief pause

# Submission 2: Should trigger Level 2 (Direct pointer)
test_request(invalid_code, "Submission 2 (Expected: Scaffolding Level 2 - Guided Pointer)")
time.sleep(2)  # brief pause

# Submission 3: Should trigger Level 3 (Generic code example)
test_request(invalid_code, "Submission 3 (Expected: Scaffolding Level 3 - Conceptual Example)")
