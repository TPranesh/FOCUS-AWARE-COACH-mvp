import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app.gemini_client import query_socratic_coach

result = query_socratic_coach(
    code="print('Hello world')",
    problem_id="test_problem",
    student_response="Hello!"
)
print("RESULT:", result)
