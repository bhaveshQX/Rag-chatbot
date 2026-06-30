"""
Seed script to populate the database with default admin user and AI settings.

Run with:
    docker-compose exec backend python seed.py

Or locally:
    python seed.py
"""
import asyncio
import sys
import os

# Ensure the app package is importable
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
import app.models.base  # Force registration of all models (Document, Conversation, Message, etc.)
from app.models.user import User, AISettings

DEPARTMENTS = ['HR', 'TA', 'Presales', 'Sales', 'TCoE', 'Delivery-AiDP', 'Delivery-GTI', 'Delivery-EFS']

DEFAULT_USERS = [
    {
        "email": "admin@qualitrix.com",
        "username": "admin",
        "password": "Admin@2026",
        "role": "admin",
        "department": "HR"
    },
    {
        "email": "hr.editor@qualitrix.com",
        "username": "hr_editor",
        "password": "Editor@2026",
        "role": "editor",
        "department": "HR"
    },
    {
        "email": "ta.editor@qualitrix.com",
        "username": "ta_editor",
        "password": "Editor@2026",
        "role": "editor",
        "department": "TA"
    },
    {
        "email": "sales.editor@qualitrix.com",
        "username": "sales_editor",
        "password": "Editor@2026",
        "role": "editor",
        "department": "Sales"
    },
    {
        "email": "user1@qualitrix.com",
        "username": "user1",
        "password": "User@2026",
        "role": "user",
        "department": "HR"
    },
    {
        "email": "user2@qualitrix.com",
        "username": "user2",
        "password": "User@2026",
        "role": "user",
        "department": "Sales"
    },
]


async def seed():
    async with AsyncSessionLocal() as db:
        print("🌱 Starting database seed...")
        seeded_users = 0

        for user_data in DEFAULT_USERS:
            existing = await db.execute(select(User).where(User.email == user_data["email"]))
            if existing.scalar_one_or_none():
                print(f"  → User [{user_data['email']}] already exists. Skipping.")
                continue

            new_user = User(
                email=user_data["email"],
                username=user_data["username"],
                hashed_password=get_password_hash(user_data["password"]),
                role=user_data["role"],
                department=user_data["department"]
            )
            db.add(new_user)
            seeded_users += 1
            print(f"  ✅ Created user: [{user_data['email']}] | role={user_data['role']} | dept={user_data['department']}")

        # Seed default AI settings if none exist
        settings_check = await db.execute(select(AISettings).limit(1))
        if not settings_check.scalar_one_or_none():
            default_settings = AISettings(
                provider="groq",
                api_key=None,  # Set via UI later
                model="llama-3.3-70b-versatile"
            )
            db.add(default_settings)
            print(f"  ✅ Created default AI settings (Groq / llama-3.3-70b-versatile)")

        await db.commit()
        print(f"\n✅ Seed complete. {seeded_users} user(s) added.\n")
        print("Default credentials:")
        print("  Admin:  admin@qualitrix.com / Admin@2026")
        print("  Editor: hr.editor@qualitrix.com / Editor@2026")
        print("  User:   user1@qualitrix.com / User@2026")


if __name__ == "__main__":
    asyncio.run(seed())
