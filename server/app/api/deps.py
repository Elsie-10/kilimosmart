from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import Optional

from app.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User

# OAuth2 scheme matching standard token endpoint
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/token",
    auto_error=False
)

def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Validate the incoming bearer token and resolve the active User instance.
    Raises 401 if missing, invalid, or expired.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or session has expired.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    try:
        user_id_int = int(user_id)
    except ValueError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id_int).first()
    if user is None:
        raise credentials_exception

    return user

def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Ensure the resolved current user is active.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated."
        )
    return current_user


def require_roles(*allowed_roles: str):
    """Build a dependency that authorizes only the listed database roles."""
    normalized_roles = {role.lower() for role in allowed_roles}

    def role_dependency(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role.lower() not in normalized_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account role does not allow this action.",
            )
        return current_user

    return role_dependency


def ensure_farmer_access(db: Session, farmer_id: int, user: User) -> Farmer:
    """Load a farmer only when the caller may access that farmer's records."""
    from app.models.farmer import Farmer

    query = db.query(Farmer).filter(Farmer.id == farmer_id)
    if user.role.lower() == "farmer":
        query = query.filter(Farmer.id == user.farmer_id)
    farmer = query.first()
    if farmer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found.")
    return farmer


def ensure_plot_access(db: Session, plot_id: int, user: User) -> FarmPlot:
    """Load a plot only when the caller may access its farmer's records."""
    from app.models.plot import FarmPlot

    query = db.query(FarmPlot).filter(FarmPlot.id == plot_id)
    if user.role.lower() == "farmer":
        query = query.filter(FarmPlot.farmer_id == user.farmer_id)
    plot = query.first()
    if plot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm plot not found.")
    return plot

def get_optional_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Resolve current user if a valid bearer token is present; returns None otherwise.
    Useful for endpoints where authentication is optional.
    """
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        return None
    try:
        user_id = int(payload.get("sub"))
        return db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    except Exception:
        return None
