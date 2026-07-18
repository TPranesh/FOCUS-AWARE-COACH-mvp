import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app.schemas import CodeSubmissionRequest
from app.main import submit_code

async def run():
    payload = CodeSubmissionRequest(
        code="my name = 'John",
        problem_id="variables",
        blur_count=0,
        student_response="",
        learning_mode="concept_learning",
        active_topic="variables"
    )
    try:
        response = await submit_code(payload)
        print("Response:", response)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(run())
