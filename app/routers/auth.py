from secrets import token_urlsafe

from fastapi import APIRouter, HTTPException

from app.database import Database
from app.schemas.auth import AuthCredentials, TokenResponse, UserResponse
from app.security import SESSION_SECONDS, invalid_credentials, password_hash, token_digest


router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])
DUMMY_HASH = password_hash.hash(token_urlsafe(32))


@router.post("/register", status_code=201, response_model=UserResponse)
def register(payload: AuthCredentials, db: Database):
    user = db.execute(
        """
        INSERT INTO users (email, password_hash) VALUES (%s, %s)
        ON CONFLICT (email) DO NOTHING RETURNING id, email
        """,
        (payload.email.lower(), password_hash.hash(payload.password.get_secret_value())),
    ).fetchone()
    if user is None:
        raise HTTPException(status_code=409, detail="Konto z tym adresem e-mail już istnieje.")
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: AuthCredentials, db: Database):
    user = db.execute(
        "SELECT id, email, password_hash FROM users WHERE email = %s",
        (payload.email.lower(),),
    ).fetchone()
    stored_hash = user["password_hash"] if user else DUMMY_HASH
    valid = password_hash.verify(payload.password.get_secret_value(), stored_hash)
    if user is None or not valid:
        raise invalid_credentials()

    token = token_urlsafe(32)
    db.execute(
        """
        INSERT INTO auth_sessions (token_hash, user_id, expires_at)
        VALUES (%s, %s, CURRENT_TIMESTAMP + make_interval(secs => %s))
        """,
        (token_digest(token), user["id"], SESSION_SECONDS),
    )
    return TokenResponse(
        access_token=token, expires_in=SESSION_SECONDS, user_id=user["id"], email=user["email"]
    )
