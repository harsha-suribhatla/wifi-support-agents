"""Central configuration. All secrets come from environment variables / a git-ignored .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")  # no-op if the file does not exist

GUIDE_PATH = Path(os.getenv("GUIDE_PATH", ROOT / "data" / "wifi_guide.md"))
INDEX_DIR = ROOT / "data" / "index"
MOCK_TICKET_DIR = Path(os.getenv("MOCK_TICKET_DIR", ROOT / "tickets_mock"))

MODEL = os.getenv("WIFI_MODEL", "claude-haiku-5-5")
EMBEDDING_BACKEND = os.getenv("EMBEDDING_BACKEND", "tfidf")
MIN_RETRIEVAL_SCORE = float(os.getenv("MIN_RETRIEVAL_SCORE", "0.08"))
TICKET_BACKEND = os.getenv("TICKET_BACKEND", "mock")
HELPDESK_CONTACT = os.getenv("HELPDESK_CONTACT", "IT Helpdesk: helpdesk@example.com / ext. 5555")

# Names of secret env vars. Values are read only where needed and are never logged or printed.
SECRET_VARS = ("ANTHROPIC_API_KEY", "GITHUB_TOKEN")


def anthropic_key() -> str:
    return os.getenv("ANTHROPIC_API_KEY", "")


def use_llm() -> bool:
    """LLM mode only if a key is set and OFFLINE is not forced. Otherwise rule-based offline mode."""
    return bool(anthropic_key()) and os.getenv("WIFI_OFFLINE", "0") != "1"


def scrub(text: str) -> str:
    """Remove any secret values from text before it is shown, logged, or stored in a ticket."""
    for name in SECRET_VARS:
        val = os.getenv(name, "")
        if val and len(val) >= 6:
            text = text.replace(val, "***")
    return text
