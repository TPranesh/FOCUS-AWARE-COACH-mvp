import urllib.request
import urllib.error
import json

url = "http://127.0.0.1:8000/api/submit"
payload = {
    "code": "print('hello')",
    "problem_id": "test_problem",
    "blur_count": 0,
    "student_response": "I need help"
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
        print("Success:", res)
except urllib.error.HTTPError as e:
    print("HTTP Error:", e.code, e.read().decode())
except Exception as e:
    print("Error:", e)
