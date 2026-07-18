import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve paths to locate the .env file in the backend root
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

# Load the environment variables
load_dotenv(dotenv_path=ENV_PATH, override=True)

class Settings:
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    BLUR_THRESHOLD: int = int(os.getenv("BLUR_THRESHOLD", "3"))

settings = Settings()

