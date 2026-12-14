from pathlib import Path

# ==========================
# Project Paths
# ==========================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"

FACTS_FILE = DATA_DIR / "facts.json"

# ==========================
# LLM Configuration
# ==========================

MODEL_NAME = "qwen3:8b"

# ==========================
# Conversation
# ==========================

MAX_HISTORY = 20

# ==========================
# Personality
# ==========================

ASSISTANT_NAME = "FRIDAY"

USER_TITLE = "Sir"

# ==========================
# Browser
# ==========================

BROWSER_PROFILE_DIR = PROJECT_ROOT / "browser_profile"
