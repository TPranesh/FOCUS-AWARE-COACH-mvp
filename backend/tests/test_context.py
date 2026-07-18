import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app.context_manager import add_message, get_formatted_history, get_history, clear_history, clear_all_histories

def run_tests():
    print("--- Running Context Manager Tests ---")
    
    # 1. Clear all initially
    clear_all_histories()
    
    # 2. Add some messages for Concept mode "variables"
    add_message("concept_learning", "variables", "Coach", "Hello! Let's learn about variables.")
    add_message("concept_learning", "variables", "Student", "What are they?")
    add_message("concept_learning", "variables", "Coach", "Think of variables as labeled boxes.")
    
    history = get_history("concept_learning", "variables")
    assert len(history) == 3, f"Expected 3 messages, got {len(history)}"
    assert history[0]["sender"] == "Coach"
    assert history[1]["sender"] == "Student"
    
    # 3. Test duplicates prevention
    add_message("concept_learning", "variables", "Coach", "Think of variables as labeled boxes.")
    history = get_history("concept_learning", "variables")
    assert len(history) == 3, "Duplicate message should not be added sequentially"
    
    # 4. Add message for Open Chat and verify isolation
    add_message("open_chat", "variables", "Student", "How does recursion work?")
    assert len(get_history("open_chat", "variables")) == 1
    assert len(get_history("concept_learning", "variables")) == 3
    
    # 5. Format testing
    formatted = get_formatted_history("concept_learning", "variables", max_turns=2)
    expected_format = "[Student]: What are they?\n[Coach]: Think of variables as labeled boxes."
    assert formatted.strip() == expected_format.strip(), f"Format mismatch: {formatted}"
    
    # 6. Clear history test
    clear_history("concept_learning", "variables")
    assert len(get_history("concept_learning", "variables")) == 0
    assert len(get_history("open_chat", "variables")) == 1
    
    # 7. Clear all test
    clear_all_histories()
    assert len(get_history("open_chat", "variables")) == 0
    
    # 8. Scaffolding Level tests
    from app.context_manager import get_scaffolding_level, increment_scaffolding_level, reset_scaffolding_level
    lvl = get_scaffolding_level("concept_learning", "variables")
    assert lvl == 1, f"Expected 1, got {lvl}"
    
    lvl = increment_scaffolding_level("concept_learning", "variables")
    assert lvl == 2, f"Expected 2, got {lvl}"
    
    lvl = increment_scaffolding_level("concept_learning", "variables")
    assert lvl == 3, f"Expected 3, got {lvl}"
    
    lvl = increment_scaffolding_level("concept_learning", "variables")
    assert lvl == 3, f"Max limit is 3, got {lvl}"
    
    reset_scaffolding_level("concept_learning", "variables")
    lvl = get_scaffolding_level("concept_learning", "variables")
    assert lvl == 1, f"Reset failed, got {lvl}"
    
    print("All Context Manager unit tests PASSED successfully!")

if __name__ == "__main__":
    run_tests()
