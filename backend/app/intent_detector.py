import re

# Intent Categories
INTENT_MCQ_ANSWER = "MCQ Answer"
INTENT_CODE_SUBMISSION = "Code Submission"
INTENT_HINT_REQUEST = "Hint Request"
INTENT_DOUBT_QUESTION = "Doubt / Concept Question"
INTENT_PRACTICE_REQUEST = "Practice Request"
INTENT_GENERAL_PROGRAMMING_QUESTION = "General Programming Question"
INTENT_TOPIC_DETECTION = "Topic Detection"
INTENT_OFF_TOPIC_DETECTION = "Off-topic Detection"
INTENT_READY = "Ready"
INTENT_CONTINUE = "Continue"
INTENT_SHOW_CODE = "Show code"
INTENT_GIVE_EXAMPLE = "Give example"
INTENT_EXPLAIN_SIMPLY = "Explain more simply"
INTENT_ANOTHER_EXAMPLE = "Another example"
INTENT_DEFAULT_CONVERSATION = "Default_Conversation"

def detect_intent(student_response: str, code: str = "", active_topic: str = None) -> str:
    """
    Analyzes student message and code to categorize the query intent.
    Follows a strict priority:
      1. MCQ Answer
      2. Code Submission
      3. Hint Request
      4. Doubt / Concept Question
      5. Practice Request
      6. General Programming Question
      7. Topic Detection
      8. Off-topic Detection
      9. Default_Conversation
    """
    if student_response:
        text = student_response.lower().strip()
        text_clean = student_response.strip().lower().strip(".\"'()[]")
    else:
        text = ""
        text_clean = ""

    # 1. MCQ Answer (highest priority)
    # Check if text is a single option letter or follows MCQ patterns
    if text_clean in {"a", "b", "c", "d"}:
        return INTENT_MCQ_ANSWER

    mcq_patterns = [
        r"\boption\s*[a-d]\b",
        r"\bchoice\s*[a-d]\b",
        r"\bchoose\s*[a-d]\b",
        r"\bselect\s*[a-d]\b",
        r"\bselected\s*[a-d]\b",
        r"\bi\s+(?:choose|select|selected|picked|think|believe|guess)\s+(?:it\s+is\s+)?(?:option\s+)?([a-d])\b",
        r"^\s*([a-d])\s*[\.\)]?\s*$"
    ]
    if student_response and any(re.search(pat, text) for pat in mcq_patterns):
        return INTENT_MCQ_ANSWER

    # 2. Code Submission
    # If code is non-empty and there's no student text or the text is a confirmation/submission phrase
    code_stripped = code.strip()
    has_actual_code = code_stripped and not all(line.strip().startswith('#') or not line.strip() for line in code_stripped.split('\n'))

    wants_code_check = False
    if student_response:
        wants_code_check = any(re.search(pat, text) for pat in [
            r"\bsubmit(ted)?\b",
            r"\bcheck\s+my\s+code\b",
            r"\bis\s+this\s+(?:correct|right|fine|ok)\b",
            r"\blook\s+at\s+my\s+code\b",
            r"\bhere\s+is\s+my\s+(?:code|attempt|solution|try)\b",
            r"\bmy\s+code\s+is\b",
            r"\bhow\s+is\s+my\s+code\b"
        ])

    if has_actual_code and (not student_response or not student_response.strip() or wants_code_check):
        return INTENT_CODE_SUBMISSION

    # 3. Hint Request
    if student_response and any(re.search(pat, text) for pat in [
        r"\bhints?\b",
        r"\bclues?\b",
        r"\bstuck\b",
        r"\bhelp\b"
    ]):
        return INTENT_HINT_REQUEST

    # 4. Doubt / Concept Question
    # Matches requests for explanations, code reviews, clarifications, or doubts
    doubt_patterns = [
        # Concept Explanation
        r"\bexplain\b.*\b(loops?|variables?|if|else|elif|functions?|classes?|oop|recursion|arrays?|lists?|concepts?)\b",
        r"\bwhat (is|are)\b.*\b(loops?|variables?|if|else|elif|functions?|classes?|oop|recursion|arrays?|lists?|concepts?)\b",
        r"\bhow (do|does|to use|to write)\b.*\b(loops?|variables?|if|else|elif|functions?|classes?|oop|recursion|arrays?|lists?)\b",
        # Code Explanation
        r"\bexplain\b.*\b(code|line|snippet|program|script|function)\b",
        r"\bwhat does this\b.*\bdo\b",
        r"\bwalkthrough\b",
        # Clarification
        r"\bclarify\b",
        r"\bwhat do you mean\b",
        r"\brephrase\b",
        r"\bexplain that again\b",
        r"\bconfused\b",
        r"\bnot clear\b",
        r"\bdont understand\b",
        r"\bdo not understand\b",
        r"\bdoubts?\b",
        r"\bquestions?\b",
        r"\bwhy\b",
        r"\berrors?\b",
        r"\bbugs?\b",
        r"\bfix\b",
        r"\bissues?\b",
        r"\bwrong\b",
        r"\b(doesn't|does not) work\b"
    ]
    if student_response and any(re.search(pat, text) for pat in doubt_patterns):
        return INTENT_DOUBT_QUESTION

    # 5. Practice Request
    if student_response and any(re.search(pat, text) for pat in [
        r"\bexercises?\b",
        r"\bpractice\b",
        r"\btasks?\b",
        r"\bchallenges?\b",
        r"\bproblems?\b",
        r"\bquiz\s+me\b",
        r"\btest\s+me\b",
        r"\btest\s+(?:my|understanding)\b",
        r"\bcheck\s+my\s+understanding\b"
    ]):
        return INTENT_PRACTICE_REQUEST

    # 6. General Programming Question
    if student_response and any(re.search(pat, text) for pat in [
        r"\bprogramm(ing|er)\b",
        r"\bcoding\b",
        r"\bpython\b",
        r"\bjava\b",
        r"\bcompiled\b",
        r"\binterpreted\b",
        r"\bscripting\b",
        r"\blanguages?\b"
    ]):
        return INTENT_GENERAL_PROGRAMMING_QUESTION

    # 7. Topic Detection (Topic Change/Switch/Progression)
    if student_response and any(re.search(pat, text) for pat in [
        r"\bchange topic\b",
        r"\bswitch topic\b",
        r"\bmove to\b",
        r"\bnext topic\b",
        r"\bdifferent topic\b",
        r"\blearn something else\b"
    ]):
        return INTENT_TOPIC_DETECTION

    # 8. Off-topic Detection
    if student_response and active_topic:
        from app.topic_detector import detect_topic_relevance, RELEVANCE_OFF_TOPIC_OTHER, RELEVANCE_OFF_TOPIC_PROGRAMMING
        relevance = detect_topic_relevance(student_response, active_topic)
        if relevance in (RELEVANCE_OFF_TOPIC_OTHER, RELEVANCE_OFF_TOPIC_PROGRAMMING):
            return INTENT_OFF_TOPIC_DETECTION

    # 9. Ready
    if student_response and any(re.search(pat, text) for pat in [
        r"\b(?:i\s*m\s+|i\s*am\s+)?ready\b",
        r"\blet\s*s\s+(?:start|go)\b",
        r"\bstart\b"
    ]):
        return INTENT_READY

    # 10. Continue
    if student_response and any(re.search(pat, text) for pat in [
        r"\bcontinue\b",
        r"\bnext\b",
        r"\bgo\s+on\b",
        r"\bproceed\b",
        r"\bkeep\s+going\b"
    ]):
        return INTENT_CONTINUE

    # 11. Show code
    if student_response and any(re.search(pat, text) for pat in [
        r"\bshow\s+(?:me\s+)?code\b",
        r"\bgive\s+(?:me\s+)?code\b",
        r"\bexample\s+code\b",
        r"\bcode\s+snippet\b",
        r"\bwrite\s+code\b",
        r"\bshow\s+python\b"
    ]):
        return INTENT_SHOW_CODE

    # 12. Give example
    if student_response and any(re.search(pat, text) for pat in [
        r"\bgive\s+(?:an?\s+)?example\b",
        r"\bshow\s+(?:an?\s+)?example\b",
        r"\bexample\s+please\b",
        r"\bfor\s+example\b"
    ]):
        return INTENT_GIVE_EXAMPLE

    # 13. Explain more simply
    if student_response and any(re.search(pat, text) for pat in [
        r"\bexplain\s+(?:more\s+)?simply\b",
        r"\bsimpl(y|ier)\b",
        r"\bsimple\s+terms\b",
        r"\beas(y|ier)\b",
        r"\bdumb\s+it\s+down\b",
        r"\bsimple\s+explanation\b"
    ]):
        return INTENT_EXPLAIN_SIMPLY

    # 14. Another example
    if student_response and any(re.search(pat, text) for pat in [
        r"\banother\s+example\b",
        r"\bmore\s+examples\b",
        r"\bdifferent\s+example\b",
        r"\bone\s+more\s+example\b"
    ]):
        return INTENT_ANOTHER_EXAMPLE

    # Default
    return INTENT_DEFAULT_CONVERSATION
