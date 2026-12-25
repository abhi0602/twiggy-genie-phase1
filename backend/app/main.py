import secrets
import uuid
import hashlib
from typing import Literal

from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_user
from app.models import User, ApiToken
from app.routers.commerce import router as commerce_router


app = FastAPI(
    title="Twiggy Genie API",
    description="Order food from any AI assistant over MCP",
    version="1.0.0",
)

app.include_router(commerce_router)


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