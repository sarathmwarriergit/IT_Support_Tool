# logging_utils.py
import json
from datetime import datetime
from typing import List, Dict, Any

class ActionLogger:
    def __init__(self):
        self.actions: List[Dict[str, Any]] = []

    def log(self, action: str, success: bool, details: str = "") -> None:
        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "action": action,
            "success": success,
            "details": details
        }
        self.actions.append(entry)

    def to_text(self) -> str:
        lines = []
        for a in self.actions:
            status = "SUCCESS" if a["success"] else "FAIL"
            lines.append(
                f'[{a["timestamp"]}] [{status}] {a["action"]}\n{a["details"]}\n'
            )
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps(self.actions, indent=2)

    def clear(self) -> None:
        self.actions.clear()
