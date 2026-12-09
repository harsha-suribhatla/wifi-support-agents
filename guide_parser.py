"""Split the approved guide into sections (the retrieval unit) with structured steps."""
import re
from dataclasses import dataclass, field
from pathlib import Path

SECTION_RE = re.compile(r"^##\s+\[(?P<id>[A-Z_]+)\]\s+(?P<title>.+)$")
STEP_RE = re.compile(r"^\d+\.\s+\*\*(?P<id>[A-Z_]+-\d+)\*\*:\s+(?P<text>.+)$")


@dataclass
class Section:
    id: str
    title: str
    symptoms: str = ""
    escalate_if: str = ""
    steps: list = field(default_factory=list)  # [{"id", "text"}]

    @property
    def retrieval_text(self) -> str:
        """Text that gets embedded: title + symptoms + steps."""
        steps = " ".join(s["text"] for s in self.steps)
        return f"{self.title}. {self.symptoms} {steps}"


def parse_guide(path: Path) -> list:
    sections: list[Section] = []
    current = None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = SECTION_RE.match(line.strip())
        if m:
            current = Section(id=m["id"], title=m["title"].strip())
            sections.append(current)
            continue
        if current is None:
            continue
        s = line.strip()
        if s.startswith("Symptoms:"):
            current.symptoms = s[len("Symptoms:"):].strip()
        elif s.startswith("Escalate if:") or s.startswith("Escalate immediately:"):
            current.escalate_if = s.split(":", 1)[1].strip()
        else:
            sm = STEP_RE.match(s)
            if sm:
                current.steps.append({"id": sm["id"], "text": sm["text"].strip()})
    return sections
