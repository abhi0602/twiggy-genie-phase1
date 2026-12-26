import secrets
import uuid
import hashlib
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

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
