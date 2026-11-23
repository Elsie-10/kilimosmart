from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.database import get_db
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token
)
from app.models.user import User
from app.models.farmer import Farmer
from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserOut,
    UserUpdate,
    Token,
    OAuth2TokenResponse
)
from app.api.deps import get_current_active_user

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])

@router.post("/signup", response_model=Token, status_code=status.HTTP_201_CREATED)
def signup(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user account with hashed password and return an access token.
    """
    # 1. Check if email already registered
    if db.query(User).filter(User.email == user_in.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    # 2. Check if username already registered
    if db.query(User).filter(User.username == user_in.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken. Please choose another."
        )

    # 3. Check if linked farmer_id exists if provided
    if user_in.farmer_id is not None:
        farmer = db.query(Farmer).filter(Farmer.id == user_in.farmer_id).first()
        if not farmer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Farmer profile with id {user_in.farmer_id} does not exist."
            )

    # 4. Hash password securely
    hashed_password = get_password_hash(user_in.password)

    # 5. Create user record
    user_data = user_in.model_dump(exclude={"password"})
    user = User(
        **user_data,
        hashed_password=hashed_password,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 6. Generate access token
    access_token = create_access_token(
        subject=user.id,
        extra_claims={
            "username": user.username,
            "email": user.email,
            "role": user.role
        }
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserOut.model_validate(user)
    )

@router.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate user with username or email and password, returning an access token.
    """
    # Lookup by username or email
    user = db.query(User).filter(
        or_(
            User.email == login_data.username_or_email,
            User.username == login_data.username_or_email
        )
    ).first()

    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated."
        )

    access_token = create_access_token(
        subject=user.id,
        extra_claims={
            "username": user.username,
            "email": user.email,
            "role": user.role
        }
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserOut.model_validate(user)
    )

@router.post("/token", response_model=OAuth2TokenResponse)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    OAuth2 compatible token login for FastAPI interactive documentation (/docs).
    """
    user = db.query(User).filter(
        or_(
            User.email == form_data.username,
            User.username == form_data.username
        )
    ).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated."
        )

    access_token = create_access_token(
        subject=user.id,
        extra_claims={
            "username": user.username,
            "email": user.email,
            "role": user.role
        }
    )

    return OAuth2TokenResponse(access_token=access_token, token_type="bearer")

@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_active_user)):
    """
    Retrieve profile of currently authenticated user.
    """
    return current_user

@router.put("/me", response_model=UserOut)
def update_current_user(
    update_in: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update profile or change password of currently authenticated user.
    """
    if update_in.email is not None and update_in.email != current_user.email:
        # Check if new email is taken
        existing = db.query(User).filter(User.email == update_in.email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already in use by another account."
            )
        current_user.email = update_in.email

    if update_in.full_name is not None:
        current_user.full_name = update_in.full_name

    if update_in.farmer_id is not None:
        farmer = db.query(Farmer).filter(Farmer.id == update_in.farmer_id).first()
        if not farmer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Farmer profile with id {update_in.farmer_id} does not exist."
            )
        current_user.farmer_id = update_in.farmer_id

    if update_in.password is not None:
        current_user.hashed_password = get_password_hash(update_in.password)

    db.commit()
    db.refresh(current_user)
    return current_user
