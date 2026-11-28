"""Trusted account provisioning shared by administrative interfaces."""

from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User


def create_trusted_account(
    db: Session,
    email: str,
    username: str,
    password: str,
    role: str,
    full_name: str | None = None,
) -> User:
    """Create an administrator or loan officer through a trusted provisioning path."""
    if role not in {"admin", "loan_officer"}:
        raise ValueError("Trusted account role must be admin or loan_officer.")
    email = email.strip().lower()
    username = username.strip()
    if "@" not in email or not 3 <= len(username) <= 50:
        raise ValueError("A valid email and a username of 3 to 50 characters are required.")
    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be 12 or more characters and at most 72 UTF-8 bytes.")
    existing = db.query(User).filter(
        (User.email == email) | (User.username == username)
    ).first()
    if existing:
        raise ValueError("That email or username is already registered.")

    admin = User(
        email=email,
        username=username,
        full_name=full_name,
        role=role,
        hashed_password=get_password_hash(password),
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def create_admin_account(
    db: Session, email: str, username: str, password: str, full_name: str | None = None
) -> User:
    """Provision an admin; email invitations can call this same service later."""
    return create_trusted_account(db, email, username, password, "admin", full_name)
