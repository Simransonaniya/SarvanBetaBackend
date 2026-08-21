import os
import pytest
from httpx import ASGITransport, AsyncClient

# Force in-memory DB for test suite
os.environ["MONGODB_URI"] = ""
from app.core.config import get_settings
get_settings.cache_clear()

from app.main import app
from app.db.seed import seed_mock_providers, seed_mock_availability


@pytest.fixture
async def client():
    await seed_mock_providers()
    await seed_mock_availability()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


