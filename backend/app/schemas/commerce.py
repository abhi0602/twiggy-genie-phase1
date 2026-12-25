from pydantic import BaseModel, Field


class RestaurantSearchRequest(BaseModel):
    city: str | None = Field(default=None, max_length=80)
    cuisine: str | None = Field(default=None, max_length=80)
    query: str | None = Field(default=None, max_length=160)
    limit: int = Field(default=10, ge=1, le=50)