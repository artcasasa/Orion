"""End to end: ingest a transcript, summarize it through the queue and worker, query it back."""

from __future__ import annotations

import time
import uuid

import httpx
import pytest

pytestmark = pytest.mark.e2e

BODY = (
    "The committee opened the session. Members reviewed the budget proposal. "
    "A vote on the amendment was postponed. The chair adjourned at noon."
)


def test_ingest_summarize_query(api: httpx.Client) -> None:
    """A posted transcript gets a non-empty summary with token counts and is found by speaker."""
    speaker = f"speaker-{uuid.uuid4().hex[:8]}"
    created = api.post(
        "/transcripts",
        json={"title": "Budget hearing", "speaker": speaker, "body": BODY},
    )
    assert created.status_code == 201
    transcript_id = created.json()["id"]

    assert api.post(f"/transcripts/{transcript_id}/summarize").status_code == 202

    summary = None
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and summary is None:
        summaries = api.get(f"/transcripts/{transcript_id}").json()["summaries"]
        summary = summaries[0] if summaries else None
        time.sleep(0.5)
    assert summary is not None, "no summary within 30 s"
    assert summary["text"].strip()
    assert summary["tokens_in"] > 0

    listed = api.get("/transcripts", params={"speaker": speaker}).json()
    assert [t["id"] for t in listed] == [transcript_id]
