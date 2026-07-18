import re

# Relevance categories
RELEVANCE_ON_TOPIC = "ON_TOPIC"
RELEVANCE_OFF_TOPIC_PROGRAMMING = "OFF_TOPIC_PROGRAMMING"
RELEVANCE_OFF_TOPIC_OTHER = "OFF_TOPIC_OTHER"

# Map of topics to their specific keywords
TOPIC_KEYWORDS = {
    "variables": {
        "variable", "variables", "assign", "assignment", "store", "storage", "value", 
        "values", "name", "naming", "declare", "declaring", "type", "types", "box", "boxes",
        "label", "labels", "integer", "float", "string", "str", "int", "boolean", "bool"
    },
    "if_else": {
        "if", "else", "elif", "condition", "conditional", "conditions", "compare", 
        "comparison", "equal", "greater", "less", "boolean", "bool", "true", "false", 
        "branch", "branching", "logic", "logical", "operator", "operators", "==", "!=", 
        ">", "<", ">=", "<=", "and", "or", "not"
    },
    "loops": {
        "loop", "loops", "for", "while", "iterate", "iteration", "iterating", "repeat", 
        "repeating", "infinite", "counter", "range", "break", "continue", "nested"
    },
    "functions": {
        "function", "functions", "def", "parameter", "parameters", "argument", "arguments", 
        "return", "call", "calling", "signature", "scope", "local", "global", "define", "defining"
    },
    "arrays": {
        "array", "arrays", "list", "lists", "element", "elements", "index", "indexing", 
        "indices", "slice", "slicing", "append", "pop", "insert", "remove", "len", "length"
    },
    "oop": {
        "class", "classes", "object", "objects", "instance", "instances", "method", "methods", 
        "self", "inheritance", "polymorphism", "encapsulation", "constructor", "init", "property",
        "attribute", "attributes", "object-oriented"
    },
    "recursion": {
        "recursion", "recursive", "base case", "recursive step", "stack overflow", "call stack", 
        "factorial", "fibonacci", "recurse", "self-calling"
    }
}

# Conversational words that are always ON_TOPIC
CONVERSATIONAL_KEYWORDS = {
    "hi", "hello", "hey", "yo", "greetings", "yes", "no", "ok", "okay", "sure", "ready", 
    "yep", "yeah", "thanks", "thank you", "perfect", "good", "bad", "great", "awesome", 
    "cool", "next", "now", "please", "go", "start", "begin", "help", "stuck", "hint", 
    "clue", "explain", "explanation", "understand", "understood", "clear", 
    "doubt", "doubts", "mcq", "quiz", "option", "choice", "choose", "answer", "selected",
    "solution", "correct", "wrong", "right", "what", "how", "why", "tell", "show", "give", 
    "try", "again", "sorry", "maybe"
}

# Stop words to ignore during off-topic analysis
STOP_WORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", "yours", 
    "yourself", "yourselves", "he", "him", "his", "himself", "she", "her", "hers", 
    "herself", "it", "its", "itself", "they", "them", "their", "theirs", "themselves", 
    "which", "who", "whom", "this", "that", "these", "those", "am", "is", "are", "was", 
    "were", "be", "been", "being", "have", "has", "had", "having", "do", "does", "did", 
    "doing", "a", "an", "the", "and", "but", "or", "because", "as", "until", "while", 
    "of", "at", "by", "for", "with", "about", "against", "between", "into", "through", 
    "during", "before", "after", "above", "below", "to", "from", "up", "down", "in", 
    "out", "on", "off", "over", "under", "further", "then", "once", "here", "there", 
    "when", "where", "all", "any", "both", "each", "few", "more", "most", "other", 
    "some", "such", "nor", "only", "own", "same", "so", "than", "too", "very", "s", 
    "t", "can", "will", "just", "don", "should", "would", "could", "shouldn't", "couldn't"
}

# General programming keywords that are ON_TOPIC for any active topic
GENERAL_PROGRAMMING_KEYWORDS = {
    "python", "code", "program", "programming", "coder", "syntax", "error", "bug", 
    "run", "print", "input", "compile", "compiler", "line", "lines", "editor", 
    "execute", "executing", "file", "script", "exercise", "task", "problem", 
    "challenge", "question", "practice", "indent", "indentation", "spaces", "colon"
}

# Other technology/programming keywords that are OFF_TOPIC_PROGRAMMING if they don't match the current topic
OTHER_TECH_KEYWORDS = {
    "javascript", "js", "html", "css", "sql", "database", "databases", "query", "queries",
    "react", "vue", "node", "nodejs", "java", "c++", "c#", "rust", "swift", "kotlin", 
    "php", "ruby", "git", "github", "docker", "kubernetes", "aws", "cloud", "api", 
    "server", "client", "json", "xml", "postgres", "mysql", "sqlite", "mongodb", "nosql",
    "network", "web", "website", "framework", "css-grid", "flexbox", "bootstrap", "tailwind"
}

def detect_topic_relevance(student_response: str, active_topic: str) -> str:
    """
    Classifies the student response relevance to the active topic.
    Returns:
        ON_TOPIC
        OFF_TOPIC_PROGRAMMING
        OFF_TOPIC_OTHER
    """
    if not student_response:
        return RELEVANCE_ON_TOPIC
        
    # Standardize string: lowercase, remove non-alphanumeric (keep spaces and basic symbols)
    text = student_response.lower().strip()
    words = set(re.findall(r"\b\w+\b", text))
    
    # 1. Check if empty or very short and conversational/options
    if not words:
        return RELEVANCE_ON_TOPIC
        
    # Check if they are just replying with an MCQ answer (e.g. "a", "b", "c", "d", "yes", "no", "ok", "okay", "sure", "ready")
    if len(words) == 1:
        w = list(words)[0]
        if w in {"a", "b", "c", "d", "yes", "no", "ok", "okay", "sure", "ready", "yep", "yeah"}:
            return RELEVANCE_ON_TOPIC
            
    # Check if the response contains options and seems like an answer (e.g. "option a", "choice b")
    if any(re.search(pat, text) for pat in [r"\boption\s+[a-d]\b", r"\bchoice\s+[a-d]\b", r"\bchoose\s+[a-d]\b"]):
        return RELEVANCE_ON_TOPIC

    # 2. Check if the active topic is valid
    if active_topic not in TOPIC_KEYWORDS:
        return RELEVANCE_ON_TOPIC

    # 3. Check if there are active topic keywords
    active_keywords = TOPIC_KEYWORDS[active_topic]
    has_active_kw = False
    for kw in active_keywords:
        if kw in words:
            has_active_kw = True
            break
        if " " in kw and kw in text:
            has_active_kw = True
            break
            
    if has_active_kw:
        return RELEVANCE_ON_TOPIC

    # 4. Check if the message is general conversational / programming context
    # If the words in the message are primarily conversational, stop words, or general programming
    non_conv_words = words - CONVERSATIONAL_KEYWORDS - GENERAL_PROGRAMMING_KEYWORDS - STOP_WORDS
    if not non_conv_words:
        return RELEVANCE_ON_TOPIC


    # 5. Check if it matches other specific topic keywords
    for other_topic, other_kws in TOPIC_KEYWORDS.items():
        if other_topic == active_topic:
            continue
        for kw in other_kws:
            if kw in words or (" " in kw and kw in text):
                return RELEVANCE_OFF_TOPIC_PROGRAMMING

    # 6. Check if it matches other tech keywords (SQL, HTML, JS, etc.)
    for kw in OTHER_TECH_KEYWORDS:
        if kw in words or (" " in kw and kw in text):
            return RELEVANCE_OFF_TOPIC_PROGRAMMING

    # 7. Check if there are any programming keywords at all
    all_prog_keywords = set()
    for topic, kws in TOPIC_KEYWORDS.items():
        all_prog_keywords.update(kws)
    all_prog_keywords.update(GENERAL_PROGRAMMING_KEYWORDS)
    all_prog_keywords.update(OTHER_TECH_KEYWORDS)
    
    has_prog_term = False
    for word in words:
        if word in all_prog_keywords:
            has_prog_term = True
            break
        for kw in all_prog_keywords:
            if len(kw) > 3 and kw in word:
                has_prog_term = True
                break
                
    if not has_prog_term:
        return RELEVANCE_OFF_TOPIC_OTHER
        
    return RELEVANCE_ON_TOPIC
