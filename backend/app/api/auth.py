"""Authentication Router: handles user registration, JWT logins, and auth dependencies."""

from __future__ import annotations

import logging
import uuid
from typing import Annotated
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.db import get_db
from app.core.enums import OrgRole
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.models.identity import User, Organization, OrgMembership

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# --- Schemas ---
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = None

class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str | None
    is_active: bool

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    organization_id: uuid.UUID

from app.api.deps import get_current_user

# --- Endpoints ---
@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(schema: UserRegister, db: AsyncSession = Depends(get_db)):
    # Check if user already exists
    stmt = select(User).where(User.email == schema.email)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )

    # Create user
    user = User(
        email=schema.email,
        hashed_password=hash_password(schema.password),
        full_name=schema.full_name
    )
    db.add(user)
    await db.flush()  # populate user.id

    # Auto-generate a default organization for the user
    org_name = f"{user.full_name or user.email.split('@')[0]}'s Workspace"
    org = Organization(name=org_name)
    db.add(org)
    await db.flush()  # populate org.id

    # Create OrgMembership mapping the user as Owner
    membership = OrgMembership(
        user_id=user.id,
        organization_id=org.id,
        role=OrgRole.OWNER
    )
    db.add(membership)
    await db.commit()
    await db.refresh(user)

    logger.info(f"Registered user {user.email} and created workspace '{org_name}'")
    return user

@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db)
):
    stmt = select(User).where(User.email == form_data.username, User.is_active == True)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user's primary organization (usually the first one they own or belong to)
    member_stmt = select(OrgMembership).where(OrgMembership.user_id == user.id)
    member_result = await db.execute(member_stmt)
    membership = member_result.scalars().first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User does not belong to any organization."
        )

    # Generate token
    token = create_access_token(
        subject=user.email,
        extra_claims={"org_id": str(membership.organization_id)}
    )
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "organization_id": membership.organization_id
    }

@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
