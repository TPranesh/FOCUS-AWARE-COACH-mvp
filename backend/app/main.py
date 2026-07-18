import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.schemas import CodeSubmissionRequest, CodeSubmissionResponse
from app.ast_validator import validate_python_code
from app.heuristic_engine import determine_guidance
from app.gemini_client import query_socratic_coach
from app.intent_detector import detect_intent
from app.topic_detector import detect_topic_relevance

app = FastAPI(
    title="Focus-Aware Socratic AI Coach API",
    description="MVP Backend for Focus-Aware Socratic AI Coach",
    version="0.1.0"
)

# Configure CORS Middleware to allow requests from frontend (even if opened locally as file or localhost)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For MVP, allow all origins.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """
    Health check endpoint to verify server is active.
    """
    return {
        "status": "healthy",
        "service": "Focus-Aware Socratic AI Coach API",
        "version": "0.1.0"
    }

import logging
logger = logging.getLogger(__name__)

from fastapi.staticfiles import StaticFiles

@app.post("/api/clear_all")
async def clear_all_sessions():
    from app.context_manager import clear_all_histories
    clear_all_histories()
    return {"status": "success", "message": "All session histories cleared"}

def extract_mcq_choice(response: str) -> str:
    if not response:
        return None
    import re
    choice = response.strip().upper()
    for char in ["A", "B", "C", "D"]:
        if re.search(r'\bOPTION\s*' + char + r'\b', choice) or \
           re.search(r'\bCHOICE\s*' + char + r'\b', choice) or \
           re.search(r'\bCHOOSE\s*' + char + r'\b', choice) or \
           re.search(r'\b' + char + r'\b', choice):
            return char
    return None

@app.post("/api/submit", response_model=CodeSubmissionResponse)
async def submit_code(payload: CodeSubmissionRequest):
    """
    Endpoint to process code submission along with blur telemetry and heuristic decisions.
    """
    try:
        from app.context_manager import add_message, get_learning_state, update_learning_state
        state = get_learning_state(payload.learning_mode, payload.active_topic)
        
        # Check if the code is empty or only comments (to avoid startup auto-completions)
        code_stripped = payload.code.strip()
        is_code_empty = not code_stripped or all(line.strip().startswith('#') or not line.strip() for line in code_stripped.split('\n'))
        
        # Conversational flag: if student typed a message, treat as conversational dialogue turn.
        is_chat_turn = bool(payload.student_response and payload.student_response.strip())
        is_startup_query = is_code_empty and not is_chat_turn
        
        # Cache student response or code submission action to memory history
        if is_chat_turn:
            add_message(payload.learning_mode, payload.active_topic, "Student", payload.student_response)
        elif payload.code.strip() and not is_startup_query:
            add_message(payload.learning_mode, payload.active_topic, "Student", "[Submitted Code for Review]")
            
        # Detect student intent
        if is_startup_query:
            detected_intent = "Doubt / Concept Question"
        else:
            detected_intent = detect_intent(payload.student_response, payload.code, payload.active_topic)
        
        # Detect topic relevance
        topic_relevance = "ON_TOPIC"
        if payload.learning_mode == "concept_learning":
            topic_relevance = detect_topic_relevance(payload.student_response, payload.active_topic)
            if detected_intent in ("MCQ Answer", "Code Submission"):
                topic_relevance = "ON_TOPIC"
        
        # 1. Run AST Validation
        if is_startup_query:
            ast_result = {"is_valid": True, "error": None}
        else:
            ast_result = validate_python_code(payload.code)

        # Correct answers mapping for MCQ checks
        CORRECT_ANSWERS = {
            "variables": "B",
            "if_else": "B",
            "loops": "A",
            "functions": "A",
            "arrays": "A",
            "oop": "A",
            "recursion": "A"
        }

        # Sub-concepts mapping for each topic
        ALL_SUB_CONCEPTS = {
            "variables": ["basic_variables", "reassignment"],
            "if_else": ["basic_if", "elif", "nested_if"],
            "loops": ["for_loops", "while_loops"],
            "functions": ["def_parameters", "return_values"],
            "arrays": ["list_creation", "list_indexing"],
            "oop": ["classes_objects", "attributes_methods"],
            "recursion": ["base_case", "recursive_call"]
        }

        # Update learning state based on incoming telemetry/events
        state_updates = {}
        
        # Parse common student intents/chat turns to update flags
        if is_chat_turn:
            resp_lower = payload.student_response.lower().strip()
            # Detect requests for quiz/assessment
            if detected_intent == "Practice Request" and any(w in resp_lower for w in ["quiz", "mcq", "test", "question"]):
                state_updates["student_requested_quiz"] = True
                state_updates["student_requested_code"] = False
                state_updates["student_understands"] = False
            # Detect requests for coding/practice
            elif detected_intent == "Practice Request" or any(w in resp_lower for w in ["try coding", "write code", "code exercise", "coding practice", "ready to code", "practice coding", "let's code"]):
                state_updates["student_requested_code"] = True
                state_updates["student_requested_quiz"] = False
                state_updates["student_understands"] = False
            # Detect expressions of understanding
            elif any(w in resp_lower for w in ["understand", "clear", "got it", "makes sense", "i get it"]):
                state_updates["student_understands"] = True
            
        if detected_intent == "Hint Request" and not is_startup_query:
            state_updates["hints_used"] = state["hints_used"] + 1

        if payload.learning_mode == "concept_learning":
            current_stage = state.get("current_lesson_stage", "INTRODUCTION")
            
            if current_stage == "INTRODUCTION":
                # Move to practice if they submit code or request coding
                should_move_to_practice = (detected_intent == "Code Submission" or state_updates.get("student_requested_code", False) or state.get("student_requested_code", False))
                if should_move_to_practice:
                    state_updates["current_lesson_stage"] = "PRACTICE"
                    state_updates["waiting_for_code"] = True
                    state_updates["student_requested_code"] = False
                    
                    active_sub_concepts = ALL_SUB_CONCEPTS.get(payload.active_topic, ["basic_" + payload.active_topic])
                    completed_sc = state.get("completed_sub_concepts", [])
                    next_concept = None
                    for sc in active_sub_concepts:
                        if sc not in completed_sc:
                            next_concept = sc
                            break
                    if not next_concept:
                        next_concept = active_sub_concepts[-1]
                    state_updates["current_exercise"] = f"Practice Exercise: {next_concept.replace('_', ' ').title()}"
                
                # Move to assessment if they request quiz
                elif state_updates.get("student_requested_quiz", False) or state.get("student_requested_quiz", False):
                    state_updates["current_lesson_stage"] = "ASSESSMENT"
                    state_updates["waiting_for_mcq"] = True
                    state_updates["student_requested_quiz"] = False
            
            elif current_stage == "ASSESSMENT":
                if detected_intent == "MCQ Answer" and (state_updates.get("waiting_for_mcq", False) or state.get("waiting_for_mcq", False)):
                    choice = extract_mcq_choice(payload.student_response)
                    if choice:
                        state_updates["questions_answered"] = state["questions_answered"] + 1
                        correct_ans = CORRECT_ANSWERS.get(payload.active_topic, "B")
                        if choice == correct_ans:
                            state_updates["student_understands"] = True
                            state_updates["waiting_for_mcq"] = False
                        else:
                            state_updates["student_understands"] = False
                            # Student answered incorrectly; keep waiting_for_mcq True so they can try again
                
                elif state.get("student_understands", False):
                    # They got the MCQ right, wait for their choice to proceed
                    if is_chat_turn:
                        resp_lower = payload.student_response.lower().strip()
                        if any(w in resp_lower for w in ["code", "practice", "exercise"]):
                            state_updates["current_lesson_stage"] = "PRACTICE"
                            state_updates["student_understands"] = False
                            state_updates["waiting_for_code"] = True
                            
                            active_sub_concepts = ALL_SUB_CONCEPTS.get(payload.active_topic, ["basic_" + payload.active_topic])
                            completed_sc = state.get("completed_sub_concepts", [])
                            next_concept = None
                            for sc in active_sub_concepts:
                                if sc not in completed_sc:
                                    next_concept = sc
                                    break
                            if not next_concept:
                                next_concept = active_sub_concepts[-1]
                            state_updates["current_exercise"] = f"Practice Exercise: {next_concept.replace('_', ' ').title()}"
                        elif any(w in resp_lower for w in ["another question", "quiz", "mcq", "test", "different", "more question"]):
                            state_updates["student_understands"] = False
                            state_updates["student_requested_quiz"] = True
                            state_updates["waiting_for_mcq"] = True
                        elif any(w in resp_lower for w in ["explain", "explanation", "concept"]):
                            state_updates["current_lesson_stage"] = "INTRODUCTION"
                            state_updates["student_understands"] = False
            
            elif current_stage == "PRACTICE":
                if detected_intent == "Code Submission":
                    if not is_startup_query:
                        if not ast_result["is_valid"]:
                            err = ast_result["error"]
                            cur_mistakes = list(state["common_mistakes"])
                            if err not in cur_mistakes:
                                cur_mistakes.append(err)
                            state_updates["common_mistakes"] = cur_mistakes
                        else:
                            completed = list(state["completed_exercises"])
                            if state["current_exercise"] not in completed:
                                completed.append(state["current_exercise"])
                            state_updates["completed_exercises"] = completed
                            
                            sub_concepts = list(state.get("completed_sub_concepts", []))
                            active_sub_concepts = ALL_SUB_CONCEPTS.get(payload.active_topic, ["basic_" + payload.active_topic])
                            
                            active_sc = None
                            for sc in active_sub_concepts:
                                if sc.replace('_', ' ') in state["current_exercise"].lower():
                                    active_sc = sc
                                    break
                            if not active_sc:
                                for sc in active_sub_concepts:
                                    if sc not in sub_concepts:
                                        active_sc = sc
                                        break
                            if not active_sc:
                                active_sc = active_sub_concepts[-1]
                                
                            if active_sc not in sub_concepts:
                                sub_concepts.append(active_sc)
                            state_updates["completed_sub_concepts"] = sub_concepts
                            
                            # Practice is solved correctly!
                            state_updates["student_understands"] = True
                            state_updates["waiting_for_code"] = False
                
                elif state.get("student_understands", False):
                    if is_chat_turn:
                        resp_lower = payload.student_response.lower().strip()
                        if any(w in resp_lower for w in ["summarize", "summary", "wrap up", "finish", "done", "completed"]):
                            state_updates["current_lesson_stage"] = "COMPLETED"
                            state_updates["student_understands"] = False
                        elif any(w in resp_lower for w in ["practice", "more", "another", "exercise", "task"]):
                            state_updates["student_understands"] = False
                            state_updates["waiting_for_code"] = True
                            # Prepare next exercise if any
                            active_sub_concepts = ALL_SUB_CONCEPTS.get(payload.active_topic, ["basic_" + payload.active_topic])
                            completed_sc = state.get("completed_sub_concepts", [])
                            next_concept = None
                            for sc in active_sub_concepts:
                                if sc not in completed_sc:
                                    next_concept = sc
                                    break
                            if next_concept:
                                state_updates["current_exercise"] = f"Practice Exercise: {next_concept.replace('_', ' ').title()}"
                        elif any(w in resp_lower for w in ["topic", "next topic", "different"]):
                            state_updates["current_lesson_stage"] = "INTRODUCTION"
                            state_updates["student_understands"] = False
            
            elif current_stage == "COMPLETED":
                if is_chat_turn:
                    resp_lower = payload.student_response.lower().strip()
                    choice = None
                    if "option a" in resp_lower or resp_lower == "a" or "practice more" in resp_lower:
                        choice = "A"
                    elif "option b" in resp_lower or resp_lower == "b" or "level up" in resp_lower or "next" in resp_lower:
                        choice = "B"
                    elif "option c" in resp_lower or resp_lower == "c" or "graduate" in resp_lower or "finish" in resp_lower:
                        choice = "C"

                    active_sub_concepts = ALL_SUB_CONCEPTS.get(payload.active_topic, ["basic_" + payload.active_topic])
                    completed_sc = state.get("completed_sub_concepts", [])
                    is_topic_mastered = all(sc in completed_sc for sc in active_sub_concepts)

                    if choice == "A":
                        state_updates["current_lesson_stage"] = "PRACTICE"
                        state_updates["waiting_for_code"] = True
                    elif choice == "B" and not is_topic_mastered:
                        next_concept = None
                        for sc in active_sub_concepts:
                            if sc not in completed_sc:
                                next_concept = sc
                                break
                        if next_concept:
                            state_updates["current_exercise"] = f"Practice Exercise: {next_concept.replace('_', ' ').title()}"
                        state_updates["current_lesson_stage"] = "PRACTICE"
                        state_updates["waiting_for_code"] = True
                    elif choice == "B" and is_topic_mastered:
                        state_updates["current_lesson_stage"] = "INTRODUCTION"
                    elif choice == "C":
                        pass

        if state_updates:
            update_learning_state(payload.learning_mode, payload.active_topic, state_updates)
            state = get_learning_state(payload.learning_mode, payload.active_topic) # Refresh local ref

        print(
            f"[API] Request: problem_id={payload.problem_id}, learning_mode={payload.learning_mode}, active_topic={payload.active_topic}, "
            f"blur_count={payload.blur_count}, is_chat_turn={is_chat_turn}, intent={detected_intent}, relevance={topic_relevance}, "
            f"student_response='{payload.student_response}', code_snippet='{payload.code[:40]}'",
            flush=True
        )
        
        # Scaffolding Level Management
        from app.context_manager import get_scaffolding_level, increment_scaffolding_level, reset_scaffolding_level
        scaffolding_level = 1
        if not ast_result["is_valid"] and not is_chat_turn and not is_startup_query:
            scaffolding_level = get_scaffolding_level(payload.learning_mode, payload.active_topic)
            increment_scaffolding_level(payload.learning_mode, payload.active_topic)
        elif ast_result["is_valid"] and not is_chat_turn:
            reset_scaffolding_level(payload.learning_mode, payload.active_topic)

        
        # 2. Apply Heuristics
        # If it is a chat turn, bypass syntax checks so that compiler warnings don't interrupt the conversation.
        heuristic_decision = determine_guidance(
            blur_count=payload.blur_count,
            ast_valid=True if (is_chat_turn or is_startup_query) else ast_result["is_valid"],
            blur_threshold=settings.BLUR_THRESHOLD
        )
        
        # 3. Resolve Socratic Response via Gemini or fallback static messages
        if heuristic_decision["guidance_type"] == "SOCRATIC_TUTORING" or heuristic_decision["guidance_type"] == "DEBUGGING_GUIDANCE":
            current_intent = "Debugging Help" if heuristic_decision["guidance_type"] == "DEBUGGING_GUIDANCE" else detected_intent
            
            from app.scaffolding_controller import select_tutoring_action
            tutoring_action = select_tutoring_action(
                intent=current_intent,
                learning_state=state,
                ast_valid=ast_result["is_valid"] if (not is_chat_turn and not is_startup_query) else True,
                scaffolding_level=scaffolding_level,
                student_response=payload.student_response
            )
            
            # Call Gemini client for dynamic Socratic coaching response
            final_message = query_socratic_coach(
                code=payload.code,
                problem_id=payload.problem_id,
                student_response=payload.student_response,
                learning_mode=payload.learning_mode,
                active_topic=payload.active_topic,
                intent=current_intent,
                ast_error=ast_result["error"] if (not is_chat_turn and not is_startup_query) else None,
                topic_relevance=topic_relevance,
                scaffolding_level=scaffolding_level,
                tutoring_action=tutoring_action
            )
        else:
            # Use deterministic heuristics messages for focus alerts
            final_message = heuristic_decision["message"]
            tutoring_action = "Nudge Focus"
            
        # Save Coach response in history
        add_message(payload.learning_mode, payload.active_topic, "Coach", final_message)

        # Post-response state update
        post_updates = {
            "last_tutoring_action": tutoring_action
        }
        update_learning_state(payload.learning_mode, payload.active_topic, post_updates)
            
        return CodeSubmissionResponse(
            status="success",
            ast_valid=ast_result["is_valid"],
            guidance_type=heuristic_decision["guidance_type"],
            guidance=final_message
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise e

# Serve the frontend static files at root
# BASE_DIR is c:/Users/ASUS/Desktop/FYP/FOCUS AWARE COACH/backend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# FRONTEND_DIR points up one level to workspace root, then down to frontend
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))

if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
else:
    print(f"[ERROR] Frontend directory not found at: {FRONTEND_DIR}", flush=True)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
