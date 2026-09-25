"""Create (or promote) an admin account.

Run from the backend folder:  python -m scripts.create_admin
"""

import asyncio
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.core.database import AsyncSessionLocal, engine
from app.core.security import hash_password
from app.models.user import User, UserRole

_email_adapter = TypeAdapter(EmailStr)


def _ask_email() -> str:
    raw = input("Admin email: ").strip().lower()
    try:
        return str(_email_adapter.validate_python(raw))
    except ValidationError:
        sys.exit("That is not a valid email address.")


async def _run() -> None:
    email = _ask_email()

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is not None:
            if user.role == UserRole.ADMIN:
                print(f"{email} is already an admin.")
                return
            answer = input(
                f"{email} already exists as {user.role.value}. Promote to admin? [y/N]: "
            )
            if answer.strip().lower() == "y":
                user.role = UserRole.ADMIN
                await db.commit()
                print(f"{email} is now an admin.")
            else:
                print("No changes made.")
            return

        full_name = " ".join(input("Full name: ").split())
        if len(full_name) < 2:
            sys.exit("Name is too short.")

        password = getpass.getpass("Password (min 8 chars, hidden while typing): ")
        if len(password) < 8:
            sys.exit("Password must be at least 8 characters.")
        if password != getpass.getpass("Repeat password: "):
            sys.exit("Passwords do not match.")

        db.add(
            User(
                email=email,
                hashed_password=hash_password(password),
                full_name=full_name,
                role=UserRole.ADMIN,
            )
        )
        await db.commit()
        print(f"Admin created: {email}")


async def main() -> None:
    try:
        await _run()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())