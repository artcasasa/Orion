# Orion

> **My working copy.** I am taking Alex Djalali's course, Professional Software Engineering for AI and Distributed Systems, and this is my copy of Orion. I evolve it week by week as the course goes.

Orion is a small distributed AI platform. It ingests transcripts, summarizes them with a language model through a queue and a worker, and lets you query the results.

**It is deliberately imperfect.** Orion is the system students inherit in the course [Professional Software Engineering for AI and Distributed Systems](https://github.com/alexdjalali/professional-software-engineering). Start with Week 1. Use it as a GitHub template (or fork it) and evolve your copy.

## What is in it

| Piece | What it does |
|---|---|
| `orion/api` | FastAPI service: ingest, summarize requests, queries |
| `orion/worker` | Async worker that consumes summarize jobs |
| `orion/ai` | The AI integration layer (calls an OpenAI-compatible endpoint) |
| `llm_stub` | A deterministic local LLM endpoint, so nothing needs an API key |
| PostgreSQL, Redis, RabbitMQ | Storage, cache, queue |

## Run it

Requires Docker with Compose, and [uv](https://docs.astral.sh/uv/) for the tests. Five commands, in order:

```sh
docker compose up -d postgres redis rabbitmq
docker compose up -d --build llm-stub
docker compose up -d --build api
docker compose up -d --build worker
uv run pytest tests/smoke -q -m e2e
```

The API listens on <http://localhost:8000> (interactive docs at `/docs`); the LLM stub on port 9000; RabbitMQ's console on 15672. Stop everything with `docker compose down -v`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/transcripts` | Store a transcript (`title`, `speaker`, `body`) |
| GET | `/transcripts` | List, filtered by `speaker`, `q` (title substring), `limit` |
| GET | `/transcripts/{id}` | One transcript with its summaries |
| POST | `/transcripts/{id}/summarize` | Queue a summary |

To use a real model, set `LLM_URL` to any OpenAI-compatible base URL.

## Backlog

Open work is in `issues.yml`.

## License

MIT. See `LICENSE`.
