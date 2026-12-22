from fastapi import APIRouter

from app.schemas.auth import AuthCredentials, TokenResponse

router = APIRouter(prefix='/api/v1/auth', tags=['Auth'])

@router_post('/register', status_code=201)
def register(payload: AuthCredentials):
    return {'message': 'Użytkownik zarejestrowany (stub).',
            'email': payload}

@router_post('/login', response_model=TokenResponse)
def login(payload: AuthCredentials):
    return TokenResponse(access_token='stub-token',
                         email=payload.email)