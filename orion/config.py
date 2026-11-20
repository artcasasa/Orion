"""Settings, read from the environment."""

import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://orion:orion@localhost:5432/orion"
)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
AMQP_URL = os.environ.get("AMQP_URL", "amqp://guest:guest@localhost:5672/")
LLM_URL = os.environ.get("LLM_URL", "http://localhost:9000")
SUMMARIZE_QUEUE = "transcripts.summarize"
ORION_DEV_KEY = "orion-dev-key-not-real"
