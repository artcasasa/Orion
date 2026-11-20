"""The worker: consume summarize jobs, ask the LLM, store the summary."""

import asyncio
import json

import aio_pika
import asyncpg

from orion import config
from orion.ai.client import summarize


async def handle(pool, channel, message):
    """Summarize the transcript named in the message and store the result."""
    await message.ack()
    job = json.loads(message.body)
    try:
        async with pool.acquire() as conn:
            body = await conn.fetchval(
                "SELECT body FROM transcripts WHERE id = $1", job["transcript_id"]
            )
        result = await summarize(body)
        async with pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO summaries (transcript_id, text, model, tokens_in, tokens_out) "
                "VALUES ($1::uuid, $2, $3, $4, $5)",
                job["transcript_id"],
                result["text"],
                result["model"],
                result["tokens_in"],
                result["tokens_out"],
            )
        print("summarized", job["transcript_id"])
    except Exception as exc:
        print("failed, trying again:", exc)
        await channel.default_exchange.publish(
            aio_pika.Message(message.body), routing_key="transcripts.summarize"
        )


async def main():
    """Connect and consume until cancelled."""
    pool = await asyncpg.create_pool(config.DATABASE_URL)
    connection = await aio_pika.connect_robust(config.AMQP_URL)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=1)
    queue = await channel.declare_queue("transcripts.summarize", durable=True)
    await queue.consume(lambda message: handle(pool, channel, message))
    await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
