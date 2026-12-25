
import hashlib
import secrets
import uuid
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import User, ApiToken


app = FastAPI(
    title="Twiggy Genie API",
    description="Order food from any AI assistant over MCP",
    version="1.0.0",
)

security = HTTPBearer(auto_error=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=80)
    budget: float = Field(gt=0)


class EvalTokenResponse(BaseModel):
    token: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/eval/token", response_model=EvalTokenResponse)
def create_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    # Generate a fresh user for every evaluation request.
    user = User(
        email=f"{uuid.uuid4().hex}@eval.twiggy.local",
        password_hash="EVALUATION_USER",
        full_name="Evaluation User",
        city=payload.city.strip(),
        diet=payload.diet,
        allergens=[item.strip().lower() for item in payload.allergens if item.strip()],
        default_budget=payload.budget,
    )

    db.add(user)
    db.flush()

    # Return the raw token only once; store its SHA-256 hash.
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    db.add(ApiToken(
        token_hash=token_hash,
        user_id=user.id,
    ))

    db.commit()

    return {"token": raw_token}


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Missing bearer token",
        )

    token_hash = hashlib.sha256(
        credentials.credentials.encode()
    ).hexdigest()

    result = db.execute(
        select(User)
        .join(ApiToken, ApiToken.user_id == User.id)
        .where(ApiToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if result is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )

    return result
