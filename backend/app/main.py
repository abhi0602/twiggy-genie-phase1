import secrets
import uuid
import hashlib
import hmac
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.dependencies import get_db, get_current_user
from app.models import User, ApiToken
from app.routers.commerce import router as commerce_router
from app.mcp_server import mcp
from app.agent import run_agent


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="Order food from any AI assistant over MCP",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(commerce_router)

app.mount('/mcp', mcp.streamable_http_app())


class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=80)
    budget: float = Field(gt=0)


class EvalTokenResponse(BaseModel):
    token: str


class SignupRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=160)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    city: str = Field(min_length=1, max_length=80)
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] = "veg"
    allergens: list[str] = Field(default_factory=list)
    budget: float = Field(gt=0)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = 310000
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt, iterations
    )
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        calculated = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(calculated.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def issue_user_token(db: Session, user: User) -> str:
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    db.add(ApiToken(token_hash=token_hash, user_id=user.id))
    db.commit()
    return raw_token


def auth_response(token: str, user: User) -> dict:
    return {
        "token": token,
        "user": {
            "full_name": user.full_name,
            "email": user.email,
            "city": user.city,
            "diet": user.diet,
            "allergens": user.allergens or [],
            "budget": float(user.default_budget or 500),
        },
    }


@app.post("/api/auth/signup")
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise HTTPException(status_code=422, detail="Invalid email address")

    existing = db.execute(
        select(User).where(User.email == email)
    ).scalar_one_or_none()

    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        city=payload.city.strip(),
        diet=payload.diet,
        allergens=[
            item.strip().lower()
            for item in payload.allergens
            if item.strip()
        ],
        default_budget=payload.budget,
    )

    db.add(user)
    db.flush()
    token = issue_user_token(db, user)
    return auth_response(token, user)


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.execute(
        select(User).where(User.email == email)
    ).scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = issue_user_token(db, user)
    return auth_response(token, user)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/eval/token", response_model=EvalTokenResponse)
def create_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    user = User(
        email=f"{uuid.uuid4().hex}@eval.twiggy.local",
        password_hash="EVALUATION_USER",
        full_name="Evaluation User",
        city=payload.city.strip(),
        diet=payload.diet,
        allergens=[
            item.strip().lower()
            for item in payload.allergens
            if item.strip()
        ],
        default_budget=payload.budget,
    )

    db.add(user)
    db.flush()

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    db.add(
        ApiToken(
            token_hash=token_hash,
            user_id=user.id,
        )
    )

    db.commit()

    return {"token": raw_token}

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str = Field(
        default_factory=lambda: uuid.uuid4().hex,
        min_length=1,
        max_length=80,
    )


@app.post("/api/chat")
async def chat(
    payload: ChatRequest,
    authorization: str | None = Header(None),
    current_user: User = Depends(get_current_user),
):
    scheme, separator, token = (authorization or "").partition(" ")

    if not separator or scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(status_code=401, detail="Invalid bearer token")

    try:
        reply = await run_agent(
            message=payload.message.strip(),
            token=token.strip(),
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
        )
        return {
            "reply": reply,
            "conversation_id": payload.conversation_id,
        }
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Agent temporarily unavailable. Please retry.",
        )
