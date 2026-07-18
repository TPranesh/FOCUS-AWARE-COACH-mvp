def select_tutoring_action(
    intent: str,
    learning_state: dict,
    ast_valid: bool,
    scaffolding_level: int,
    student_response: str = ""
) -> str:
    """
    Selects exactly one tutoring goal based on student intent, learning state, syntax validity, and scaffolding level.
    The tutoring goals are:
      - Explain Concept
      - Explain Concept with code example
      - Answer Student Doubt
      - Generate MCQ
      - Evaluate MCQ
      - Generate Practice
      - Review Code
      - Summarise Lesson
    """
    learning_mode = learning_state.get("learning_mode", "concept_learning")
    stage = learning_state.get("current_lesson_stage", "INTRODUCTION")
    
    # Open Chat Mode logic
    if learning_mode == "open_chat":
        if not ast_valid or intent in ("Code Submission", "Hint Request", "Debugging Help"):
            return "Review Code"
        if intent == "Practice Request":
            return "Generate Practice"
        return "Answer Student Doubt"

    # Concept Learning Mode: Student intent has higher priority than lesson stage.
    
    # 1. Doubt & Hint requests
    if intent in ("Doubt / Concept Question", "General Programming Question", "Explain more simply", "Hint Request"):
        return "Answer Student Doubt"

    # 2. Requests for another explanation or general examples
    if intent in ("Another example", "Give example"):
        return "Explain Concept"

    # 3. Requests for code examples specifically
    if intent == "Show code" or learning_state.get("student_requested_code", False):
        return "Explain Concept with code example"

    # 4. Code submission or invalid code (requires review)
    if intent == "Code Submission" or not ast_valid:
        return "Review Code"

    # 5. MCQ Answer evaluation (prevent impossible transition if not waiting for MCQ)
    if intent == "MCQ Answer":
        if learning_state.get("waiting_for_mcq", False):
            return "Evaluate MCQ"
        else:
            return "Answer Student Doubt"

    # 6. Explicit quiz request
    if learning_state.get("student_requested_quiz", False):
        return "Generate MCQ"

    # 7. Practice / Quiz request from student text
    if intent == "Practice Request":
        resp_lower = student_response.lower()
        if any(w in resp_lower for w in ["quiz", "mcq", "test"]):
            return "Generate MCQ"
        return "Generate Practice"

    # 8. Fallback to Stage Defaults (ensuring we don't force them if not applicable)
    if stage == "INTRODUCTION":
        return "Explain Concept"
    elif stage == "ASSESSMENT":
        # Do not force Generate MCQ if student already understands
        if learning_state.get("student_understands", False):
            return "Answer Student Doubt"
        return "Generate MCQ"
    elif stage == "PRACTICE":
        # Do not force Generate Practice if student already understands
        if learning_state.get("student_understands", False):
            return "Answer Student Doubt"
        return "Generate Practice"
    elif stage == "COMPLETED":
        return "Summarise Lesson"

    return "Explain Concept"
