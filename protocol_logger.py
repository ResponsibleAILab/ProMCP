# protocol_logger.py

import os
import json
import csv
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional
from datetime import datetime

from utils.token_utils import count_tokens  # we'll define this next


@dataclass
class ProtocolEvent:
    run_id: str
    task_id: str
    step_index: int
    phase: str                # "user_task", "llm_plan", "tool_call", "tool_result", "context_to_llm", "final_answer"
    direction: str            # "user->client", "client->llm", "client->server", "server->client", "llm->client"
    timestamp: str            # ISO time
    latency_ms: float
    model: Optional[str] = None
    server: Optional[str] = None
    tool: Optional[str] = None
    round_num: Optional[int] = None

    # token stats
    tokens_input: Optional[int] = None
    tokens_output: Optional[int] = None
    tokens_total: Optional[int] = None

    # payload snippets (truncated for sanity)
    request_preview: Optional[str] = None
    response_preview: Optional[str] = None


class ProtocolLogger:
    def __init__(self, base_dir: str = "protocol_logs", run_id: Optional[str] = None, model_name: str = ""):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)
        self.run_id = run_id or datetime.utcnow().strftime("%Y%m%dT%H%M%S") + "_" + uuid.uuid4().hex[:6]
        self.model_name = model_name
        self.events = []
        self._step_counter = 0

    def _next_index(self) -> int:
        self._step_counter += 1
        return self._step_counter

    def log_event(
        self,
        task_id: str,
        phase: str,
        direction: str,
        latency_ms: float,
        model: Optional[str] = None,
        server: Optional[str] = None,
        tool: Optional[str] = None,
        round_num: Optional[int] = None,
        tokens_input: Optional[int] = None,
        tokens_output: Optional[int] = None,
        tokens_total: Optional[int] = None,
        request_preview: Optional[str] = None,
        response_preview: Optional[str] = None,
    ):
        evt = ProtocolEvent(
            run_id=self.run_id,
            task_id=task_id,
            step_index=self._next_index(),
            phase=phase,
            direction=direction,
            timestamp=datetime.utcnow().isoformat() + "Z",
            latency_ms=latency_ms,
            model=model or self.model_name,
            server=server,
            tool=tool,
            round_num=round_num,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            tokens_total=tokens_total,
            request_preview=(request_preview[:1000] if isinstance(request_preview, str) else None),
            response_preview=(response_preview[:1000] if isinstance(response_preview, str) else None),
        )
        self.events.append(evt)

    def save(self, task_id: str):
        # JSON
        json_path = os.path.join(self.base_dir, f"{self.run_id}_{task_id}_trace.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump([asdict(e) for e in self.events], f, indent=2, ensure_ascii=False)

        # CSV
        csv_path = os.path.join(self.base_dir, f"{self.run_id}_{task_id}_trace.csv")
        if self.events:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(asdict(self.events[0]).keys()))
                writer.writeheader()
                for e in self.events:
                    writer.writerow(asdict(e))


class SessionCSVLogger:
    """Lightweight CSV logger for MCP client/server session exchanges."""

    def __init__(
        self,
        base_dir: str = "protocol_logs",
        run_id: Optional[str] = None,
        file_prefix: str = "mcp_session",
        max_payload_chars: int = 4000,
    ) -> None:
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)
        self.run_id = run_id or datetime.utcnow().strftime("%Y%m%dT%H%M%S") + "_" + uuid.uuid4().hex[:6]
        self.file_path = os.path.join(base_dir, f"{self.run_id}_{file_prefix}.csv")
        self.max_payload_chars = max_payload_chars
        self.fieldnames = [
            "timestamp",
            "run_id",
            "server",
            "transport",
            "event",
            "direction",
            "status",
            "session_id",
            "payload",
        ]
        self._ensure_header()

    def _ensure_header(self) -> None:
        if not os.path.exists(self.file_path):
            with open(self.file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.fieldnames)
                writer.writeheader()

    def _stringify_payload(self, payload: Any) -> str:
        if payload is None:
            return ""
        if isinstance(payload, str):
            return payload[: self.max_payload_chars]
        try:
            if hasattr(payload, "model_dump"):
                payload = payload.model_dump()
            elif hasattr(payload, "dict"):
                payload = payload.dict()
            elif hasattr(payload, "__dict__"):
                payload = vars(payload)
            payload_str = json.dumps(payload, ensure_ascii=False)
        except Exception:
            try:
                payload_str = str(payload)
            except Exception:
                payload_str = "<unserializable payload>"
        return payload_str[: self.max_payload_chars]

    def log_event(
        self,
        server: str,
        transport: str,
        event: str,
        direction: str,
        payload: Any = None,
        status: str = "ok",
        session_id: Optional[str] = None,
    ) -> None:
        row = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "run_id": self.run_id,
            "server": server,
            "transport": transport,
            "event": event,
            "direction": direction,
            "status": status,
            "session_id": session_id or "",
            "payload": self._stringify_payload(payload),
        }
        with open(self.file_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.fieldnames)
            writer.writerow(row)
