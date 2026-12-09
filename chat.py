"""Terminal chat with the WiFi support agents:  python chat.py"""
import sys

from src import config
from src.graph import Session

BANNER = f"""WiFi & Network Support Assistant  ({'LLM mode' if config.use_llm() else 'offline rule-based mode'}, tickets: {config.TICKET_BACKEND})
Describe your WiFi problem. Type 'quit' to exit.
If you can't reach this chat from your device, use another connection (e.g. phone on cellular).
{config.HELPDESK_CONTACT}
"""


def main():
    print(BANNER)
    s = Session()
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit"}:
            break
        if not text:
            continue
        print(f"\nAssistant: {s.send(text)}\n")
        if s.state.get("phase") == "done":
            break


if __name__ == "__main__":
    sys.exit(main())
