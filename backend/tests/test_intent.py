import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app.intent_detector import detect_intent

test_cases = [
    ("Give me the answer for sum_list", "Default_Conversation"),
    ("what is the solution for this exercise?", "Practice Request"),
    ("Can you give me another practice problem?", "Practice Request"),
    ("Give me a hint please", "Hint Request"),
    ("I am stuck on this line", "Hint Request"),
    ("Explain my code and what it does", "Doubt / Concept Question"),
    ("What does this code do?", "Doubt / Concept Question"),
    ("My script has an error, please fix it", "Doubt / Concept Question"),
    ("It doesn't work, why?", "Doubt / Concept Question"),
    ("What is recursion?", "Doubt / Concept Question"),
    ("How does an if-else statement work in python?", "Doubt / Concept Question"),
    ("Hello coach!", "Default_Conversation"),
    ("Ok thanks", "Default_Conversation")
]

passed = 0
for i, (text, expected) in enumerate(test_cases):
    actual = detect_intent(text)
    status = "PASS" if actual == expected else "FAIL"
    print(f"Case {i+1}: '{text}' -> Expected: {expected}, Got: {actual} [{status}]")
    if actual == expected:
        passed += 1

print(f"\nPassed: {passed}/{len(test_cases)}")
assert passed == len(test_cases), "Not all intent tests passed!"
