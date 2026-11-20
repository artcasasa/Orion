"""The HTTP api: ingest transcripts, request summaries, query them."""

import json
from contextlib import asynccontextmanager
from uuid import UUID

import aio_pika
import asyncpg
import redis.asyncio as aioredis
from fastapi import FastAPI
from pydantic import BaseModel

from orion import config
from orion.api import handlers
from orion.db.bootstrap import apply_migrations


class TranscriptIn(BaseModel):
    """The body of ``POST /transcripts``."""

    title: str
    speaker: str
    body: str


@asynccontextmanager
async def lifespan(app):
    """Open the connections the handlers use and close them on shutdown."""
    await apply_migrations(config.DATABASE_URL)
    app.state.pool = await asyncpg.create_pool(config.DATABASE_URL)
    app.state.redis = aioredis.from_url(config.REDIS_URL)
    app.state.amqp = await aio_pika.connect_robust(config.AMQP_URL)
    channel = await app.state.amqp.channel()
    await channel.declare_queue(config.SUMMARIZE_QUEUE, durable=True)
    print("api started")
    yield
    await app.state.amqp.close()
    await app.state.redis.aclose()
    await app.state.pool.close()


app = FastAPI(title="orion", lifespan=lifespan)


def clean(value):
    """Make a row JSON-safe."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, UUID):
        return str(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


@app.post("/transcripts", status_code=201)
async def create_transcript(item: TranscriptIn):
    """Store a transcript."""
    return clean(await handlers.CreateTranscript(app.state).run(item))


@app.get("/transcripts")
async def list_transcripts(
    speaker: str | None = None, q: str | None = None, limit: int = 20
):
    """List transcripts newest first, optionally filtered."""
    result = clean(await handlers.ListTranscripts(app.state).run(speaker, q, limit))
    await app.state.redis.set(f"transcripts:{speaker}:{q}:{limit}", json.dumps(result))
    return result


@app.get("/transcripts/{transcript_id}")
async def get_transcript(transcript_id: UUID):
    """Return one transcript with its summaries."""
    return clean(await handlers.GetTranscript(app.state).run(transcript_id))


@app.post("/transcripts/{transcript_id}/summarize", status_code=202)
async def summarize_transcript(transcript_id: UUID):
    """Queue a summarization job for the worker."""
    return await handlers.SummarizeTranscript(app.state).run(transcript_id)
