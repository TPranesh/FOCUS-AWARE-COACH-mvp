from pydantic import BaseModel
from typing import Optional

class CodeSubmissionRequest(BaseModel):
    """
    Schema representing incoming user code submission and focus telemetry.
    """
    code: str
    problem_id: str
    blur_count: int
    student_response: Optional[str] = ""
    learning_mode: Optional[str] = "concept_learning"
    active_topic: Optional[str] = "variables"


class CodeSubmissionResponse(BaseModel):
    """
    Schema representing structured output for Socratic guidance and validation states.
    """
    status: str
    ast_valid: bool
    guidance_type: str
    guidance: str

