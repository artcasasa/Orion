"""Request handlers."""

import json

import aio_pika
import asyncpg
from fastapi import HTTPException

from orion import config


class BaseHandler:
    """Shared plumbing for every handler."""

    def __init__(self, state):
        self.state = state

    async def run(self, *args, **kwargs):
        raise NotImplementedError


class CreateTranscript(BaseHandler):
    """Store a transcript."""

    async def run(self, item):
        async with self.state.pool.acquire() as conn:
            record = await conn.fetchrow(
                "INSERT INTO transcripts (title, speaker, body) VALUES ($1, $2, $3) RETURNING *",
                item.title,
                item.speaker,
                item.body,
            )
        return dict(record)


class ListTranscripts(CreateTranscript):
    """List transcripts newest first, each with its latest summary."""

    async def run(self, speaker, q, limit):
        cache_key = f"transcripts:{speaker}:{q}:{limit}"
        cached = await self.state.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        async with self.state.pool.acquire() as conn:
            clauses = ["1 = 1"]
            if speaker:
                clauses.append(f"speaker = '{speaker}'")
            if q:
                clauses.append(f"title ILIKE '%{q}%'")
            sql = f"SELECT * FROM transcripts WHERE {' AND '.join(clauses)} ORDER BY created_at DESC LIMIT {limit}"
            records = await conn.fetch(sql)
            result = []
            for record in records:
                latest = await conn.fetchrow(
                    "SELECT text FROM summaries WHERE transcript_id = $1 ORDER BY created_at DESC LIMIT 1",
                    record["id"],
                )
                row = dict(record)
                row["latest_summary"] = latest["text"] if latest else None
                result.append(row)
        return result


class GetTranscript(BaseHandler):
    """One transcript with its summaries."""

    async def run(self, transcript_id):
        async with self.state.pool.acquire() as conn:
            record = await conn.fetchrow(
                "SELECT * FROM transcripts WHERE id = $1", transcript_id
            )
            if record is None:
                raise HTTPException(status_code=404, detail="transcript not found")
            summaries = await conn.fetch(
                "SELECT * FROM summaries WHERE transcript_id = $1 ORDER BY created_at DESC",
                transcript_id,
            )
        return {**dict(record), "summaries": [dict(s) for s in summaries]}


class SummarizeTranscript(BaseHandler):
    """Queue a summarization job."""

    async def run(self, transcript_id):
        async with self.state.pool.acquire() as conn:
            exists = await conn.fetchval(
                "SELECT 1 FROM transcripts WHERE id = $1", transcript_id
            )
        if not exists:
            raise HTTPException(status_code=404, detail="transcript not found")
        channel = await self.state.amqp.channel()
        await channel.default_exchange.publish(
            aio_pika.Message(
                json.dumps({"transcript_id": str(transcript_id)}).encode()
            ),
            routing_key=config.SUMMARIZE_QUEUE,
        )
        print("queued", transcript_id)
        return {"status": "queued"}


POOL_TYPE = asyncpg.Pool
