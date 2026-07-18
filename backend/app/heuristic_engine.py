from typing import Dict, Any

def determine_guidance(blur_count: int, ast_valid: bool, blur_threshold: int = 3) -> Dict[str, Any]:
    """
    Applies deterministic rules to decide which coaching mode to trigger.
    
    Rules:
      1. If blur_count > threshold: trigger FOCUS_NUDGE.
      2. Else if AST parsing fails (ast_valid is False): trigger DEBUGGING_GUIDANCE.
      3. Else: trigger normal SOCRATIC_TUTORING.
      
    Returns a dictionary containing:
      - "guidance_type": The selected guidance category ("FOCUS_NUDGE", "DEBUGGING_GUIDANCE", "SOCRATIC_TUTORING").
      - "message": A human-readable coaching hint or prompt matching the triggered mode.
    """
    if blur_count > blur_threshold:
        return {
            "guidance_type": "FOCUS_NUDGE",
            "message": (
                f"I noticed you've switched windows or tabs {blur_count} times. "
                "Writing code requires a lot of working memory! Let's pause, take a breath, "
                "and refocus. What is the very next line of code you're trying to write?"
            )
        }
    elif not ast_valid:
        return {
            "guidance_type": "DEBUGGING_GUIDANCE",
            "message": "It looks like there's a syntax issue. Let's analyze the compiler message and check that line of code together. What syntax rules might apply here?"
        }
    else:
        return {
            "guidance_type": "SOCRATIC_TUTORING",
            "message": "Your code format is valid! Let's walk through your logic. What do you think the next logical step should be?"
        }
