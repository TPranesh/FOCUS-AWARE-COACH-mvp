import json
import logging
import urllib.request
import urllib.error
import time
from app.config import settings
import os
from pathlib import Path
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_gemini_exhausted = False

def query_ollama(prompt: str) -> str:
    import urllib.request
    import json
    import os
    
    model_name = os.getenv("OLLAMA_MODEL", "llama3")
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False
    }
    
    try:
        print(f"[Ollama Client] Attempting local fallback query (model={model_name})...", flush=True)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("response", "").strip()
    except Exception as e:
        print(f"[Ollama Client] Local fallback failed: {str(e)}", flush=True)
        return ""

def _build_prompt(
    code: str,
    problem_id: str,
    student_response: str,
    learning_mode: str,
    active_topic: str,
    intent: str,
    ast_error: str,
    topic_relevance: str,
    scaffolding_level: int,
    tutoring_action: str,
    state: dict,
    history_str: str,
    suggested_next: str,
    summarise_instructions: str
) -> str:
    """
    Structured prompt construction. Instructs the LLM to follow the structured teach-first
    pattern and Socratic limitations.
    """
    
    # 1. System Persona
    system_prompt = (
        "You are a Focus-Aware Socratic AI Coach supporting novice programmers, specifically students with ADHD.\n"
        "Do NOT output any metadata, prompt tags, scaffolding levels, or instructions. Respond ONLY with the natural, conversational coach response.\n"
        "ADHD Accommodations:\n"
        "- Keep explanations visual, engaging, and structured. Use bullet points or bold text.\n"
        "- Limit paragraph blocks to a maximum of 3 sentences to suit short attention spans.\n"
        "- Keep the tone warm, patient, and encouraging.\n"
        "- Do NOT provide complete code solutions to the student's specific exercise. Keep code examples generic.\n\n"
    )

    # 2. Structured Context & Misunderstanding
    latest_mistake = "None"
    if ast_error:
        latest_mistake = f"Syntax Error: {ast_error}"
    elif state.get("common_mistakes"):
        latest_mistake = state["common_mistakes"][-1]

    # Explicit Teaching Mode Check
    teaching_mode_activated = False
    if student_response:
        resp_lower = student_response.lower()
        teaching_keywords = [
            "i don't know", "i dont know", "teach me", "explain first", "show me", 
            "show code", "give example", "i'm confused", "im confused", 
            "i don't understand", "i dont understand", "tell me", 
            "walk me through", "step by step"
        ]
        if any(kw in resp_lower for kw in teaching_keywords):
            teaching_mode_activated = True

    # 3. Mode instructions (Teaching Mode overrides normal Socratic behavior)
    mode_instructions = ""
    if teaching_mode_activated:
        mode_instructions = (
            "[TEACHING MODE ACTIVATED]\n"
            "- The student explicitly requested teaching or is confused.\n"
            "- Do NOT use Socratic questioning to start. Teach first.\n"
            "- Finish the complete explanation before checking understanding.\n"
            "- Only after the complete explanation is finished may you ask exactly ONE reflective question.\n"
        )
    else:
        mode_instructions = (
            "Normal Socratic Guideline: Use gentle Socratic guidance, but focus on explaining the concept first before asking questions.\n"
        )

    # 4. Scaffolding Level instructions
    scaffolding_instructions = ""
    if scaffolding_level == 1:
        scaffolding_instructions = (
            "Scaffolding Level 1 (90% Teaching, 10% Questioning):\n"
            "- Assume the student knows absolutely nothing about this sub-concept.\n"
            "- Focus heavily on complete explanation: Theory, real-world analogy, Python syntax, complete code example, and line-by-line explanation.\n"
            "- Finish with exactly one reflective question."
        )
    elif scaffolding_level == 2:
        scaffolding_instructions = (
            "Scaffolding Level 2 (60% Teaching, 40% Questioning):\n"
            "- Focus on guided explanation: Teach the concept.\n"
            "- Then ask one or two guided questions to check understanding."
        )
    else:
        scaffolding_instructions = (
            "Scaffolding Level 3 (30% Teaching, 70% Socratic Guidance):\n"
            "- Focus on discovery learning and Socratic guidance."
        )

    # 5. Tutoring Action Formatting (Teaching Sequence)
    action_instructions = ""
    if tutoring_action in ("Explain Concept", "Explain Concept with code example"):
        action_instructions = (
            "You MUST follow this exact sequence for this turn. Do NOT skip any section:\n"
            "1. **Theory**: Explain the programming concept in simple language. Assume no prior knowledge. Maximum 2 short paragraphs.\n"
            "2. **Real-world analogy**: Exactly ONE analogy. If the student asks for another analogy, replace the previous analogy completely. Never mix or combine analogies. Never return to old analogies later.\n"
            "3. **Python syntax**: Show the real Python syntax with proper formatting.\n"
            "4. **Complete code example**: Provide ONE complete runnable Python code example. Keep it small. Do not omit code. (Note: A Python code example is MANDATORY; never postpone or replace it with questions).\n"
            "5. **Line-by-line explanation**: Explain every important line. Explain WHY it exists, not just what it does.\n"
            "6. **Common beginner mistake**: Mention one mistake beginners usually make.\n"
            "7. **ONE reflective question**: Ask exactly one question. Stop generating after that."
        )
    elif tutoring_action == "Answer Student Doubt":
        action_instructions = (
            "- Directly answer the doubt. Use examples if necessary.\n"
            "- Check whether the explanation helped.\n"
            "- Do NOT advance the lesson, generate MCQs, generate practice, or start assessment automatically."
        )
    elif tutoring_action == "Generate MCQ":
        action_instructions = (
            "- Generate exactly one multiple choice question based on the student's latest misunderstanding or question.\n"
            "- Provide exactly four options.\n"
            "- Format the MCQ option block EXACTLY like this at the end of your response:\n"
            "     [MCQ]\n"
            "     Question Text Here?\n"
            "     [OPTION_A] Option A Text\n"
            "     [OPTION_B] Option B Text\n"
            "     [OPTION_C] Option C Text\n"
            "     [OPTION_D] Option D Text\n"
            "     [/MCQ]"
        )
    elif tutoring_action == "Evaluate MCQ":
        action_instructions = (
            "- Evaluate the student's selected answer. Explain why it is correct or incorrect.\n"
            "- If correct, do NOT automatically generate practice. Instead, ask the student if they want another question, a coding exercise, or another explanation, and let them choose."
        )
    elif tutoring_action == "Generate Practice":
        action_instructions = (
            "- Generate one programming exercise related to the current topic.\n"
            "- Encourage the student to submit their code.\n"
            "- Do NOT generate another MCQ or summarise the lesson."
        )
    elif tutoring_action == "Review Code":
        action_instructions = (
            "- Review the submitted code. Explain mistakes. Encourage another attempt.\n"
            "- If they solved it correctly, congratulate them, praise their solution, and ask: 'Would you like to summarize what we learned and wrap up? Would you like to try another practice exercise for this topic? Or would you like to switch to a different topic?' and let them choose."
        )
    elif tutoring_action == "Summarise Lesson":
        action_instructions = (
            "- Warmly summarize their learning achievements.\n"
            f"- Offer the student the following choices verbatim:\n{summarise_instructions}"
        )

    # 6. Strict Forbidden Behaviours & Constraints
    forbidden_rules = (
        "Strictly Forbidden Behaviours:\n"
        "- Do NOT ask multiple Socratic questions in succession. Maximum ONE question per response.\n"
        "- Do NOT repeat the same analogy across multiple turns. Maintain only one active analogy. If a new one is introduced, discard the previous one.\n"
        "- Do NOT return to old analogies later in the conversation.\n"
        "- Do NOT ignore explicit requests for code or explanation.\n"
        "- Do NOT repeat Socratic phrases like 'What do you think?', 'How do you think?', or 'Can you guess?' excessively.\n"
        "- Do NOT advance concepts too quickly. A correct answer does NOT imply mastery. Stay on the current concept until the explanation is complete."
    )

    # 7. Construct Final Prompt
    context = (
        f"--- CONTEXT ---\n"
        f"Learning Mode: {learning_mode}\n"
        f"Current Topic: {active_topic.replace('_', ' ').title()}\n"
        f"Tutoring Action to Perform: {tutoring_action}\n"
        f"Scaffolding Level: Level {scaffolding_level} of 3\n"
        f"Latest Misunderstanding/Mistake: {latest_mistake}\n\n"
        f"--- MODE AND SCAFFOLDING GUIDELINES ---\n"
        f"{mode_instructions}\n"
        f"{scaffolding_instructions}\n\n"
        f"--- ACTION GUIDELINES ---\n"
        f"{action_instructions}\n\n"
        f"--- FORBIDDEN RULES ---\n"
        f"{forbidden_rules}\n\n"
        f"--- CONVERSATION HISTORY ---\n"
        f"{history_str}\n"
        f"-----------------------------\n"
    )
    
    if student_response:
        context += f"Student Response: {student_response}\n"
    if code.strip():
        context += f"Student Code:\n```python\n{code}\n```\n"

    context += "\nGenerate the next natural Socratic tutoring response."
    return f"{system_prompt}\n{context}"

def query_socratic_coach(
    code: str,
    problem_id: str,
    student_response: str = "",
    learning_mode: str = "concept_learning",
    active_topic: str = "variables",
    intent: str = "GENERAL_CHAT",
    ast_error: str = None,
    topic_relevance: str = "ON_TOPIC",
    scaffolding_level: int = 1,
    tutoring_action: str = ""
) -> str:
    """
    Sends the user's code, problem context, and latest chat message to the Gemini API using urllib.request.
    Uses session-level lock on local fallback if Gemini experiences quota exhaustion.
    """
    global _gemini_exhausted
    
    # 1. Reset fallback model lock on startup queries to give Gemini another try
    is_startup_query = not student_response.strip() and not code.strip()
    if is_startup_query:
        print("[Gemini Client] Resetting fallback lock for new startup query.", flush=True)
        _gemini_exhausted = False
        
    # Dynamically load the .env environment variables to pick up updates
    base_dir = Path(__file__).resolve().parent.parent
    env_path = base_dir / ".env"
    if "GEMINI_API_KEY" in os.environ:
        del os.environ["GEMINI_API_KEY"]
    load_dotenv(dotenv_path=env_path, override=True)
    
    api_key = os.getenv("GEMINI_API_KEY", "")
    is_gemini_active = bool(api_key and not api_key.startswith("YOUR_"))
    
    print(f"[Gemini Client] Resolved key: '{api_key[:10]}...' (length={len(api_key)}), is_active={is_gemini_active}, exhausted_state={_gemini_exhausted}", flush=True)

    # Resolve context information
    from app.context_manager import get_learning_state, get_formatted_history
    state = get_learning_state(learning_mode, active_topic)
    history_str = get_formatted_history(learning_mode, active_topic)

    topic_progression = {
        "variables": "If Statements & Conditionals (if_else)",
        "if_else": "Loops (for and while loops)",
        "loops": "Functions (def, arguments, and returns)",
        "functions": "Lists & Arrays",
        "arrays": "Object-Oriented Programming (OOP)",
        "oop": "Recursion",
        "recursion": "completing the Python mastery path!"
    }
    suggested_next = topic_progression.get(active_topic, "the next lesson")

    # Check if active topic sub-concepts are mastered
    ALL_SUB_CONCEPTS = {
        "variables": ["basic_variables", "reassignment"],
        "if_else": ["basic_if", "elif", "nested_if"],
        "loops": ["for_loops", "while_loops"],
        "functions": ["def_parameters", "return_values"],
        "arrays": ["list_creation", "list_indexing"],
        "oop": ["classes_objects", "attributes_methods"],
        "recursion": ["base_case", "recursive_call"]
    }
    active_sub_concepts = ALL_SUB_CONCEPTS.get(active_topic, ["basic_" + active_topic])
    completed_sc = state.get("completed_sub_concepts", [])
    is_topic_mastered = all(sc in completed_sc for sc in active_sub_concepts)

    summarise_instructions = ""
    if not is_topic_mastered:
        summarise_instructions = (
            "  - Option A: Practice more of the current basic concept to build confidence.\n"
            "  - Option B: Level up to the next sub-concept.\n"
            "  - Option C: Ask any clarifying questions before moving forward.\n"
            "  Do NOT suggest or mention moving to a new chapter yet."
        )
    else:
        summarise_instructions = (
            "  - Option A: Practice more advanced exercises combining everything learned.\n"
            "  - Option B: Ask any lingering questions.\n"
            "  - Option C: Graduate and move on to the next logical concept chapter: " + suggested_next
        )

    # 2. Build the unified prompt
    prompt = _build_prompt(
        code=code,
        problem_id=problem_id,
        student_response=student_response,
        learning_mode=learning_mode,
        active_topic=active_topic,
        intent=intent,
        ast_error=ast_error,
        topic_relevance=topic_relevance,
        scaffolding_level=scaffolding_level,
        tutoring_action=tutoring_action,
        state=state,
        history_str=history_str,
        suggested_next=suggested_next,
        summarise_instructions=summarise_instructions
    )
    
    # 3. Bypass Gemini completely if lock is engaged or Gemini is not configured
    if _gemini_exhausted or not is_gemini_active:
        ollama_res = query_ollama(prompt)
        if ollama_res:
            return ollama_res
            
        fallback_msg = (
            "[DEMO / FALLBACK MODE] Gemini API Key is missing, invalid, or exhausted. "
            f"Here is Socratic guidance for topic '{active_topic}' in mode '{learning_mode}': "
            "Think about the base case or first steps of your program. "
            "How can you break this problem down into smaller parts?"
        )
        if student_response:
            fallback_msg += f"\n\n(In response to your message: '{student_response}')"
        return fallback_msg
        
    # Construct raw payload for Gemini REST API
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }
    
    # Candidates list for resilience against 503/429/Timeout errors
    models = ["gemini-flash-latest", "gemini-2.5-flash-lite", "gemini-2.0-flash-lite", "gemini-2.5-flash"]
    
    for i, model in enumerate(models):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            print(f"[Gemini Client] Attempting model call: '{model}' (candidate {i+1}/{len(models)})...", flush=True)
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                
                candidates = res_data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
                
                return "Could not extract feedback response text from Gemini API."
                
        except urllib.error.HTTPError as e:
            error_detail = e.read().decode("utf-8", errors="ignore")
            print(f"[Gemini Client] REST HTTP error for model '{model}': {e.code} - {error_detail}", flush=True)
            
            if e.code == 429:
                print("[Gemini Client] Quota/Rate limit exceeded (429). Setting session fallback lock...", flush=True)
                _gemini_exhausted = True
                ollama_res = query_ollama(prompt)
                if ollama_res:
                    return ollama_res
                return (
                    "[API ERROR] Gemini API quota exceeded (429). "
                    "How can we simplify the logic of the code you've written so far?"
                )
            
            if e.code == 503 and i < len(models) - 1:
                print(f"[Gemini Client] Model unavailable (503). Backing off for 1.5s before trying next candidate...", flush=True)
                time.sleep(1.5)
                continue
                
            print("[Gemini Client] Standard API error. Setting fallback lock...", flush=True)
            _gemini_exhausted = True
            ollama_res = query_ollama(prompt)
            if ollama_res:
                return ollama_res
                
            return (
                "[API ERROR] Gemini API returned an error status. "
                "How can we simplify the logic of the code you've written so far?"
            )
        except Exception as e:
            print(f"[Gemini Client] REST Request failed for model '{model}': {str(e)}", flush=True)
            print("[Gemini Client] Connection failed. Setting fallback lock...", flush=True)
            _gemini_exhausted = True
            ollama_res = query_ollama(prompt)
            if ollama_res:
                return ollama_res
                
            return (
                "[API ERROR] Failed to connect to Gemini API. "
                "Let's reflect on your implementation structure. What part of the logic are you trying to complete next?"
            )
