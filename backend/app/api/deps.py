"""
Shared FastAPI dependencies: DB session passthrough, current-user resolution
from the JWT bearer token, and a role-requirement guard for RBAC.

Every scoped query in the app should use `current_user.org_id` — never trust
an org_id passed in the request body/query params.
"""
import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

# Roles ranked by privilege; used by require_role() to allow "at least this level".
_ROLE_RANK = {
    UserRole.VIEWER: 0,
    UserRole.TECHNICIAN: 1,
    UserRole.ENGINEER: 2,
    UserRole.ADMIN: 3,
    UserRole.OWNER: 4,
}


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    try:
        user_uuid = uuid.UUID(user_id)
    except (TypeError, ValueError):
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise credentials_exception

    return user


def require_role(minimum_role: UserRole):
    """Dependency factory: require the current user to hold at least `minimum_role`."""

    async def checker(current_user: User = Depends(get_current_user)) -> User:
        if _ROLE_RANK[current_user.role] < _ROLE_RANK[minimum_role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{minimum_role.value}' or higher",
            )
        return current_user

    return checker
