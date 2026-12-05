"""Legal-tech support workflow: matter intake, signed delivery, and follow-up."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    base_url = "https://api.infrai.cc/v1"

    def __init__(self, key: str | None = None, opener=urlopen):
        self.key = key or os.environ.get("INFRAI_API_KEY")
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                query: str = "", idempotency_key: str | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode()
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        request = Request(f"{self.base_url}{path}{query}", data=body, headers=headers, method=method)
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode())
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode())
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError("Infrai transport error") from error
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope
        raise RuntimeError("Infrai request did not complete")

    def create_channel(self, channel: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/channel/create",
                            {"channel": channel, "type": "public", "vendor": "storefront"},
                            idempotency_key=f"channel-{channel}")

    def issue_token(self, client_id: str, channel: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/token/issue", {
            "client_id": client_id, "channels": [channel],
            "capabilities": ["publish", "presence"], "ttl_seconds": 3600,
        }, idempotency_key=f"token-{client_id}-{channel}")

    def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/publish", {
            "channel": channel, "event": event, "data": data, "account_id": account_id,
        }, idempotency_key=str(uuid.uuid4()))

    def send_transcript(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/email/send", {"to": to, "subject": subject, "body": body})


@dataclass(frozen=True)
class MatterIntake:
    visitor_email: str
    matter_type: str
    deadline: str
    signed_document_id: str


def visitor_left(client: InfraiClient, intake: MatterIntake, transcript: str) -> dict[str, Any] | None:
    """Email the transcript only when the storefront visitor actually leaves."""
    if not intake.visitor_email.strip():
        return None
    return client.send_transcript(
        intake.visitor_email,
        f"Your {intake.matter_type} support transcript",
        f"Matter deadline: {intake.deadline}\nSigned document: {intake.signed_document_id}\n\n{transcript}",
    )


def main() -> None:
    client = InfraiClient()
    channel = "matter-intake-demo"
    recipient = os.environ.get("LEGAL_SUPPORT_RECIPIENT")
    if not recipient:
        raise ValueError("LEGAL_SUPPORT_RECIPIENT is required")
    client.create_channel(channel)
    client.issue_token("checkout-visitor", channel)
    client.publish(channel, "matter.intake", {"matter_type": "lease review"}, "storefront-demo")
    result = visitor_left(client, MatterIntake(recipient, "lease review", "2026-11-12", "doc-123"),
                          "We discussed the signed lease and the next deadline.")
    print(json.dumps({"email_message_id": result["data"]["message_id"]}, indent=2))


if __name__ == "__main__":
    main()
