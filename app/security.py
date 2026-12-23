from hashlib import sha256
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from app.database import Database


password_hash = PasswordHash.recommended()
bearer_auth = HTTPBearer(auto_error=False)
SESSION_SECONDS = 3600


def invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Nieprawidłowe dane logowania lub brak ważnego tokenu.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def token_digest(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def current_user_id(
    db: Database,
    authorization: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_auth)],
) -> int:
    if authorization is None:
        raise invalid_credentials()
    session = db.execute(
        """
        SELECT user_id FROM auth_sessions
        WHERE token_hash = %s AND expires_at > CURRENT_TIMESTAMP
        """,
        (token_digest(authorization.credentials),),
    ).fetchone()
    if session is None:
        raise invalid_credentials()
    return session["user_id"]


CurrentUserId = Annotated[int, Depends(current_user_id)]


def require_owner(user_id: int, owner_id: int) -> None:
    if user_id != owner_id:
        raise HTTPException(status_code=403, detail="Możesz korzystać tylko z własnego konta.")
