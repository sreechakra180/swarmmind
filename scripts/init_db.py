"""Initialize the PostgreSQL database — create tables and seed defaults."""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from backend.config import settings
from backend.storage.database import get_database
from backend.storage.models import ModelVersion


async def main():
    db = get_database()
    await db.connect()
    try:
        await db.create_tables()
        print("✅ Database tables created successfully.")

        # Seed default model version
        async with db.session() as session:
            existing = await session.execute(select(ModelVersion).where(ModelVersion.name == "1.0.0-base"))
            if not existing.scalar_one_or_none():
                session.add(ModelVersion(
                    name="1.0.0-base",
                    path="models/base",
                    base_model=settings.training_base_model,
                    status="active",
                    promoted=True,
                ))
                await session.commit()
                print("✅ Default model version seeded.")
    finally:
        await db.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
