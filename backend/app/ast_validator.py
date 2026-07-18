import ast
from typing import Dict, Any

def validate_python_code(code: str) -> Dict[str, Any]:
    """
    Validates Python code syntax using the built-in Abstract Syntax Tree (AST) module.
    
    Returns a dictionary containing:
        - "is_valid": boolean indicating if parsing succeeded.
        - "error": string containing the formatted syntax error description, if any.
    """
    # Normalize line endings to avoid line offset errors
    normalized_code = code.replace("\r\n", "\n").replace("\r", "\n")
    
    try:
        ast.parse(normalized_code)
        return {
            "is_valid": True,
            "error": None
        }
    except SyntaxError as e:
        # Extract offset safely
        offset = e.offset if e.offset is not None else 0
        error_msg = f"Syntax Error: {e.msg} at line {e.lineno}, column {offset}"
        return {
            "is_valid": False,
            "error": error_msg
        }
    except Exception as e:
        # Handle fallback errors gracefully
        return {
            "is_valid": False,
            "error": f"AST Analysis Error: {str(e)}"
        }
