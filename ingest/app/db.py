"""MongoDB async client setup."""

import os
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase


_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


def get_db() -> AsyncIOMotorDatabase:
    global _client, _db
    if _db is None:
        uri = os.environ["MONGO_URI"]
        db_name = os.environ.get("MONGO_DB_NAME", "wsn")
        _client = AsyncIOMotorClient(uri)
        _db = _client[db_name]
    return _db


async def ensure_indexes() -> None:
    """Create indexes the first time we connect. Idempotent."""
    db = get_db()
    # Most queries will be 'give me node X readings since time T' — compound index.
    await db.readings.create_index([("node_id", 1), ("timestamp", -1)])
    # Time-range queries across all nodes (dashboard "last hour")
    await db.readings.create_index([("timestamp", -1)])
