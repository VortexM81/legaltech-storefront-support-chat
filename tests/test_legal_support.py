import json

from src.legal_support import InfraiClient, MatterIntake, visitor_left


class Response:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps({"ok": True, "data": {"message_id": "msg-42"}, "error": None, "metadata": {}}).encode()


def test_leaving_visitor_receives_transcript_and_preserves_matter_context():
    requests = []

    def opener(request):
        requests.append(request)
        return Response()

    client = InfraiClient("test-key", opener=opener)
    result = visitor_left(client, MatterIntake("buyer@example.com", "lease review", "2026-11-12", "doc-123"), "Transcript")

    assert result["data"]["message_id"] == "msg-42"
    sent = json.loads(requests[0].data)
    assert requests[0].method == "POST"
    assert sent == {"to": "buyer@example.com", "subject": "Your lease review support transcript",
                    "body": "Matter deadline: 2026-11-12\nSigned document: doc-123\n\nTranscript"}
