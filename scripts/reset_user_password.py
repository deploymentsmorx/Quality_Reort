"""One-off: reset a Quality app login. Run inside ie-ctq container."""
from sqlalchemy import func, select

from app.auth import hash_password
from app.database import session_factory
from app.models import User

USERNAMES = ("sagar", "sagar-ie")
NEW_USERNAME = "sagar"
NEW_PASSWORD = "123456"

with session_factory() as session:
    user = session.scalar(select(User).where(func.lower(User.username).in_(USERNAMES)))
    if user is None:
        names = list(session.scalars(select(User.username)))
        print("NOT_FOUND", names)
        raise SystemExit(1)
    clash = session.scalar(
        select(User).where(func.lower(User.username) == NEW_USERNAME, User.id != user.id)
    )
    if clash:
        print("CONFLICT", NEW_USERNAME, "taken")
        raise SystemExit(1)
    previous = user.username
    user.username = NEW_USERNAME
    user.password_hash = hash_password(NEW_PASSWORD)
    user.active = True
    session.commit()
    print(f"OK {previous} -> {user.username} password {NEW_PASSWORD}")