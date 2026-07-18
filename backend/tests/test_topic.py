import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app.topic_detector import detect_topic_relevance

test_cases = [
    # Active topic: variables
    ("variables", "What is a variable?", "ON_TOPIC"),
    ("variables", "how do I assign a value to a name?", "ON_TOPIC"),
    ("variables", "Yes, I understand", "ON_TOPIC"),
    ("variables", "I choose option A", "ON_TOPIC"),
    ("variables", "How does a loop work?", "OFF_TOPIC_PROGRAMMING"),
    ("variables", "explain recursion please", "OFF_TOPIC_PROGRAMMING"),
    ("variables", "How do I query a SQL database?", "OFF_TOPIC_PROGRAMMING"),
    ("variables", "what is javascript?", "OFF_TOPIC_PROGRAMMING"),
    ("variables", "I love playing soccer on weekends", "OFF_TOPIC_OTHER"),
    ("variables", "who is the prime minister of Canada?", "OFF_TOPIC_OTHER"),
    ("variables", "pizza with cheese is tasty", "OFF_TOPIC_OTHER"),
    
    # Active topic: loops
    ("loops", "how do I write a while loop?", "ON_TOPIC"),
    ("loops", "what is range() in a loop?", "ON_TOPIC"),
    ("loops", "how does a class inheritance work?", "OFF_TOPIC_PROGRAMMING"),
    ("loops", "let's go watch a movie", "OFF_TOPIC_OTHER"),
]

passed = 0
for i, (topic, text, expected) in enumerate(test_cases):
    actual = detect_topic_relevance(text, topic)
    status = "PASS" if actual == expected else "FAIL"
    print(f"Case {i+1} (Topic: {topic}): '{text}' -> Expected: {expected}, Got: {actual} [{status}]")
    if actual == expected:
        passed += 1

print(f"\nPassed: {passed}/{len(test_cases)}")
if passed != len(test_cases):
    sys.exit(1)
else:
    sys.exit(0)
