from pydantic import BaseModel, Field


class RestaurantSearchRequest(BaseModel):
    city: str | None = Field(default=None, max_length=80)
    cuisine: str | None = Field(default=None, max_length=80)
    query: str | None = Field(default=None, max_length=160)
    limit: int = Field(default=10, ge=1, le=50)


class MenuRequest(BaseModel):
    restaurant_id: str = Field(min_length=1, max_length=8)

class AddToCartRequest(BaseModel):
 dish_id: str = Field(min_length=1, max_length=8)
 quantity: int = Field(default=1, ge=1, le=20)

class ProfileLocationRequest(BaseModel):
    address: str = Field(min_length=5, max_length=500)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20, max_length=40)
    second_confirmation: bool = False
