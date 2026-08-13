"""
Seeds mock provider data and mock availability slots on startup, so
/api/v1/providers/nearby and /api/v1/providers/{id}/availability have
something real to filter/rank/book against, without needing the
company's actual marketplace API yet.

Clearly MOCKS for development. Replace with real sync jobs or calls into
the company's provider/scheduling API once available.
"""

import json
import os
from datetime import datetime, timedelta

from app.core.logging import get_logger
from app.db.database import get_collection

logger = get_logger(__name__)

_MOCK_PROVIDERS_PATH = os.path.join("data", "providers", "mock_providers.json")


async def seed_mock_providers() -> None:
    collection = get_collection("providers")
    existing = await collection.count_documents({})
    if existing > 0:
        logger.info("Providers collection already has %d record(s); skipping seed", existing)
        return

    if not os.path.exists(_MOCK_PROVIDERS_PATH):
        logger.warning("Mock provider file not found at %s; skipping seed", _MOCK_PROVIDERS_PATH)
        return

    with open(_MOCK_PROVIDERS_PATH, "r", encoding="utf-8") as f:
        providers = json.load(f)

    for provider in providers:
        await collection.insert_one(provider)

    logger.info("Seeded %d mock provider record(s)", len(providers))


async def seed_mock_availability() -> None:
    """
    Seeds mock availability slots for every provider currently in the
    providers collection, per spec section 12. Clearly a MOCK for
    development - replace with real provider schedule sync once the
    company's marketplace API is available.

    IMPORTANT: this must run AFTER seed_mock_providers(), since it reads
    provider_ids from whatever's already in the providers collection.
    """
    availability_collection = get_collection("provider_availability")
    existing = await availability_collection.count_documents({})
    if existing > 0:
        logger.info(
            "provider_availability collection already has %d record(s); skipping seed",
            existing,
        )
        return

    providers_collection = get_collection("providers")
    cursor = providers_collection.find({})
    providers = await cursor.to_list(length=None)

    if not providers:
        logger.warning("No providers found; skipping availability seed. Seed providers first.")
        return

    times = ["10:00", "11:00", "14:00", "15:00", "16:00"]
    today = datetime.now()
    slots = []

    for provider in providers:
        provider_id = provider.get("provider_id")
        if not provider_id:
            continue
        for day_offset in range(1, 6):  # next 5 days
            date_str = (today + timedelta(days=day_offset)).strftime("%Y-%m-%d")
            for time_slot in times:
                slots.append({
                    "provider_id": provider_id,
                    "date": date_str,
                    "time_slot": time_slot,
                    "is_booked": False,
                    "booking_id": None,
                })

    for slot in slots:
        await availability_collection.insert_one(slot)

    logger.info(
        "Seeded %d mock availability slot(s) across %d provider(s)",
        len(slots), len(providers),
    )