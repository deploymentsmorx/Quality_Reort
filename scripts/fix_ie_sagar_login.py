"""Reset IE / Sagar tablet login inside ie-ctq. Run: docker exec ie-ctq python /tmp/fix_ie_sagar_login.py"""
from sqlalchemy import func, select

from app.auth import hash_password, verify_password
from app.database import make_engine, session_factory
from app.models import Client, User

Session = session_factory(make_engine())

CLIENT_NAME = "ie"
NEW_USERNAME = "sagar"
NEW_PASSWORD = "123456"

with Session() as session:
    client = session.scalar(select(Client).where(func.lower(Client.name) == CLIENT_NAME))
    if not client:
        print("ERROR: No client named IE. Clients in database:")
        for row in session.scalars(select(Client.name)):
            print(" ", repr(row))
        raise SystemExit(1)

    users = list(session.scalars(select(User).where(User.client_id == client.id)))
    if not users:
        print("ERROR: Client IE has no users.")
        raise SystemExit(1)

    user = next((u for u in users if u.role == "client_admin"), users[0])
    print("Before:", "username=", repr(user.username), "display=", repr(user.display_name), "active=", user.active)

    clash = session.scalar(
        select(User).where(func.lower(User.username) == NEW_USERNAME.lower(), User.id != user.id)
    )
    if clash:
        print("ERROR: Username", NEW_USERNAME, "already used by user id", clash.id)
        raise SystemExit(1)

    user.username = NEW_USERNAME
    user.display_name = user.display_name or "Sagar"
    user.password_hash = hash_password(NEW_PASSWORD)
    user.active = True
    session.commit()
    session.refresh(user)

    if not verify_password(NEW_PASSWORD, user.password_hash):
        print("ERROR: Password verify failed after save.")
        raise SystemExit(1)

    print("")
    print("SUCCESS — sign in on the APK (and website) with:")
    print("  Username:", NEW_USERNAME)
    print("  Password:", NEW_PASSWORD)
    print("  (Client:", client.name + ", role:", user.role + ")")