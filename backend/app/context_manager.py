from typing import List, Dict

# In-memory storage mapping session key to list of message dicts
# Structure: { key: [{"sender": str, "text": str}] }
_history_cache: Dict[str, List[Dict[str, str]]] = {}

def _get_session_key(learning_mode: str, active_topic: str) -> str:
    if learning_mode == "open_chat":
        return "open_chat"
    return f"concept_{active_topic}"

def get_history(learning_mode: str, active_topic: str) -> List[Dict[str, str]]:
    key = _get_session_key(learning_mode, active_topic)
    if key not in _history_cache:
        _history_cache[key] = []
    return _history_cache[key]

def add_message(learning_mode: str, active_topic: str, sender: str, text: str):
    if not text or not text.strip():
        return
    history = get_history(learning_mode, active_topic)
    # Avoid duplicate messages in case of re-transmissions
    if history and history[-1]["sender"] == sender and history[-1]["text"] == text:
        return
    history.append({"sender": sender, "text": text})

def get_formatted_history(learning_mode: str, active_topic: str, max_turns: int = 6) -> str:
    """
    Formats the recent turns of chat history for injection into the LLM prompt.
    Cleans raw MCQ structures to avoid model distraction.
    """
    import re
    history = get_history(learning_mode, active_topic)
    if not history:
        return "No conversation history yet."
        
    recent_history = history[-max_turns:]
    formatted_lines = []
    for msg in recent_history:
        sender = msg["sender"]
        text = msg["text"].strip()
        
        # Clean raw MCQ option structures to prevent LLM distraction/resurrection
        text = re.sub(r'\[MCQ\].*?\[/MCQ\]', '[Multiple Choice Question presented]', text, flags=re.DOTALL)
        
        formatted_lines.append(f"[{sender}]: {text}")
        
    return "\n".join(formatted_lines)

def clear_history(learning_mode: str, active_topic: str):
    key = _get_session_key(learning_mode, active_topic)
    if key in _history_cache:
        _history_cache[key] = []

def clear_all_histories():
    global _history_cache, _session_metadata, _learning_state_cache
    _history_cache.clear()
    _session_metadata.clear()
    _learning_state_cache.clear()

# Session metadata for tracking Socratic states (like consecutive syntax errors)
# Structure: { key: { "scaffolding_level": int } }
_session_metadata: Dict[str, dict] = {}

# Learning state cache mapping session key to learning state dict
_learning_state_cache: Dict[str, dict] = {}

def get_learning_state(learning_mode: str, active_topic: str) -> dict:
    key = _get_session_key(learning_mode, active_topic)
    if key not in _learning_state_cache:
        _learning_state_cache[key] = {
            "learning_mode": learning_mode,
            "active_topic": active_topic,
            "current_lesson_stage": "INTRODUCTION",  # INTRODUCTION, PRACTICE, ASSESSMENT, COMPLETED
            "completed_sub_concepts": [],  # tracks e.g., ['basic_if', 'elif', 'nested_if']
            "current_exercise": "Exercise 1: Basic Concept Practice",
            "completed_exercises": [],
            "questions_answered": 0,
            "hints_used": 0,
            "common_mistakes": [],
            "last_tutoring_action": "EXPLAIN_CONCEPT",
            "waiting_for_mcq": False,
            "waiting_for_code": False,
            "current_mcq": None,
            "student_requested_quiz": False,
            "student_requested_code": False,
            "student_understands": False
        }
    return _learning_state_cache[key]

def update_learning_state(learning_mode: str, active_topic: str, updates: dict):
    state = get_learning_state(learning_mode, active_topic)
    for k, v in updates.items():
        if k in state:
            state[k] = v

def reset_learning_state(learning_mode: str, active_topic: str):
    key = _get_session_key(learning_mode, active_topic)
    if key in _learning_state_cache:
        del _learning_state_cache[key]

def get_scaffolding_level(learning_mode: str, active_topic: str) -> int:
    key = _get_session_key(learning_mode, active_topic)
    if key not in _session_metadata:
        _session_metadata[key] = {"scaffolding_level": 1}
    return _session_metadata[key]["scaffolding_level"]

def increment_scaffolding_level(learning_mode: str, active_topic: str) -> int:
    key = _get_session_key(learning_mode, active_topic)
    if key not in _session_metadata:
        _session_metadata[key] = {"scaffolding_level": 1}
    else:
        current = _session_metadata[key]["scaffolding_level"]
        _session_metadata[key]["scaffolding_level"] = min(current + 1, 3)
    return _session_metadata[key]["scaffolding_level"]

def reset_scaffolding_level(learning_mode: str, active_topic: str):
    key = _get_session_key(learning_mode, active_topic)
    if key in _session_metadata:
        _session_metadata[key]["scaffolding_level"] = 1


