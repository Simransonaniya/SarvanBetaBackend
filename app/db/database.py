"""
Database access layer.

DESIGN DECISION (flagged per spec rule #39):
"Assumption — needs confirmation from company": the spec asks for
MongoDB via Motor/PyMongo. Rather than forcing you to install and run
MongoDB before you can even start the server, this module gives you TWO
backends behind the exact same interface:

  1. MongoDBBackend  - real MongoDB via Motor (async). Used automatically
     the moment you set MONGODB_URI in .env.
  2. InMemoryBackend - plain Python dicts, used automatically when
     MONGODB_URI is empty. Clearly a MOCK, for local development only.
     Data is lost when the server restarts.

Every repository (see app/repositories/) talks to `get_collection(name)`
and never knows or cares which backend is actually running underneath.
This means swapping in real MongoDB later requires ZERO changes to your
business logic - just set one environment variable.

IMPORTANT: for this promise to hold, InMemoryCollection.find() must
behave EXACTLY like Motor's real cursor - i.e. `.find(query)` itself is
synchronous and returns a cursor-like object, and you separately
`await cursor.to_list(length=...)` to get documents.

ATOMIC UPDATES: find_one_and_update() is used for double-booking
prevention (see availability_repository.py). The real Motor collection
does this atomically at the database level. The in-memory mock uses an
asyncio.Lock per collection to guarantee no interleaving between the
check and the write - safe for a single dev process, though not a
substitute for real MongoDB's atomicity guarantees at production scale.
"""

import asyncio
import certifi
from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_motor_client = None
_motor_db = None
_in_memory_store: Dict[str, List[Dict[str, Any]]] = {}
_in_memory_locks: Dict[str, asyncio.Lock] = {}


class InMemoryCursor:
    """
    Minimal stand-in for a Motor AsyncIOMotorCursor.
    Only implements what this project's repositories actually use.
    """

    def __init__(self, results: List[Dict[str, Any]]):
        self._results = results

    async def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        if length is None:
            return list(self._results)
        return list(self._results[:length])

    def __aiter__(self):
        self._index = 0
        return self

    async def __anext__(self):
        if self._index >= len(self._results):
            raise StopAsyncIteration
        doc = self._results[self._index]
        self._index += 1
        return doc


class InMemoryCollection:
    """A tiny subset of the MongoDB collection API, implemented with a
    plain Python list of dicts. MOCK - development only, not persistent.

    Implements: insert_one, find_one, find (cursor-like, matching Motor),
    update_one ($set only), count_documents, and find_one_and_update
    (atomic, lock-guarded - used for double-booking prevention).
    """

    def __init__(self, name: str):
        self.name = name
        _in_memory_store.setdefault(name, [])
        _in_memory_locks.setdefault(name, asyncio.Lock())

    @property
    def _data(self) -> List[Dict[str, Any]]:
        return _in_memory_store[self.name]

    async def insert_one(self, document: Dict[str, Any]) -> Dict[str, Any]:
        self._data.append(dict(document))
        return document

    async def find_one(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for doc in self._data:
            if all(doc.get(k) == v for k, v in query.items()):
                return doc
        return None

    def find(self, query: Optional[Dict[str, Any]] = None) -> InMemoryCursor:
        """
        NOTE: intentionally NOT async, matching Motor's real .find(),
        which is synchronous and returns a cursor you await/iterate
        separately. Call `.to_list(length=...)` on the result, same as
        you would with a real MongoDB cursor.
        """
        query = query or {}
        matches = [doc for doc in self._data if all(doc.get(k) == v for k, v in query.items())]
        return InMemoryCursor(matches)

    async def update_one(self, query: Dict[str, Any], update: Dict[str, Any]) -> bool:
        doc = await self.find_one(query)
        if doc is None:
            return False
        doc.update(update.get("$set", {}))
        return True

    async def find_one_and_update(
        self, filter: Dict[str, Any], update: Dict[str, Any], return_document: Any = None
    ) -> Optional[Dict[str, Any]]:
        """
        Atomically finds a document matching `filter` and applies `$set`.
        Returns the UPDATED document, or None if nothing matched (e.g.
        the slot was already booked by someone else). The lock ensures
        no other coroutine can interleave between the check and write.
        `return_document` is accepted for interface parity with Motor
        but ignored - this mock always returns the after-state.
        """
        async with _in_memory_locks[self.name]:
            for doc in self._data:
                if all(doc.get(k) == v for k, v in filter.items()):
                    doc.update(update.get("$set", {}))
                    return dict(doc)
            return None

    async def count_documents(self, query: Optional[Dict[str, Any]] = None) -> int:
        cursor = self.find(query)
        results = await cursor.to_list(length=None)
        return len(results)


_mongo_failed = False


def _get_motor_db():
    global _motor_client, _motor_db
    if _motor_db is not None:
        return _motor_db

    from motor.motor_asyncio import AsyncIOMotorClient  # imported lazily

    settings = get_settings()
    _motor_client = AsyncIOMotorClient(
        settings.MONGODB_URI,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=3000,
    )
    _motor_db = _motor_client[settings.DATABASE_NAME]
    logger.info("Connected to MongoDB database '%s'", settings.DATABASE_NAME)
    return _motor_db


def get_collection(name: str):
    """Return a collection-like object for `name`. Real Mongo collection
    if MONGODB_URI is configured and reachable, otherwise an in-memory mock."""
    global _mongo_failed
    settings = get_settings()
    if settings.is_mongo_configured and not _mongo_failed:
        try:
            db = _get_motor_db()
            return db[name]
        except Exception as e:
            logger.warning("MongoDB initialization failed: %s. Falling back to in-memory store.", e)
            _mongo_failed = True
            return InMemoryCollection(name)
    return InMemoryCollection(name)



async def close_database_connection() -> None:
    global _motor_client
    if _motor_client is not None:
        _motor_client.close()
        logger.info("MongoDB connection closed")


def database_backend_name() -> str:
    settings = get_settings()
    return "mongodb" if settings.is_mongo_configured else "in-memory (mock, dev only)"