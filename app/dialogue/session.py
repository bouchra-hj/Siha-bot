from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid


def new_dossier_number(now: datetime | None = None) -> str:
    now = now or datetime.now()
    return f"DOS-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


@dataclass
class Session:
    id: str
    dossier_number: str
    speaker: dict
    mode: str = "text"
    lang: str = "darija"
    phase: str = "greeting"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    symptoms: list = field(default_factory=list)
    severity: str = "NORMAL"
    duration: dict | None = None
    urgency: str | None = None
    urgency_reasons: list = field(default_factory=list)
    emergency: dict | None = None
    mh_flags: list = field(default_factory=list)
    mh_done: bool = False
    tree_flag: str | None = None
    tree_node: str | None = None
    tree_pending: list = field(default_factory=list)
    tree_covered: list = field(default_factory=list)
    tree_await: str = "node"
    tree_next: dict | None = None
    advice_given: list = field(default_factory=list)
    followups: list = field(default_factory=list)
    transcript: list = field(default_factory=list)
    last_reply: str = ""

    def add_user_message(self, text: str):
        self.transcript.append({"role": "user", "text": text, "at": datetime.now(timezone.utc).isoformat()})

    def add_agent_message(self, text: str):
        self.transcript.append({"role": "agent", "text": text, "at": datetime.now(timezone.utc).isoformat()})

    def add_symptom(self, sid: str):
        if sid not in self.symptoms:
            self.symptoms.append(sid)
