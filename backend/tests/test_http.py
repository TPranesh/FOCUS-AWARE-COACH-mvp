import urllib.request
import json

url = "http://127.0.0.1:8000/api/submit"
payload = {
    "code": "print('hello')",
    "problem_id": "test_problem",
    "blur_count": 0,
    "student_response": "Hello!"
}
data = json.dumps(payload).encode("utf-8")
req = urllib.request.Request(
    url,
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=5) as response:
        res = json.loads(response.read().decode("utf-8"))
        print("Success:", res)
except urllib.error.HTTPError as e:
    print("Error:", e.code, e.read().decode("utf-8", errors="ignore"))
